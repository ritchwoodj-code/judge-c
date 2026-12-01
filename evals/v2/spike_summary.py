"""Summarize the Judge-C v2 Stage A spike into evals/v2/spike-summary.json and spike-summary.md.

Usage:
  python3 -I evals/v2/spike_summary.py [--runs-root DIR] [--plan JSON] [--manifest CSV] [--out-dir DIR] [--check]

Inputs: the spike plan (models, tasks, rollouts per task), the v2 task manifest (tier and seed per
task), <runs-root>/status.json, <runs-root>/costs.csv and each rollout's score.json and usage.json
under <runs-root>/<model>/<task>/<rollout>/.

Rules: a rollout passes when score == 1.0, and its fraction must agree with its score. Each
(model, task) in the plan needs exactly the plan's rollouts per task, and the run tree may hold no
other model or task. Turns come from usage.json num_turns. A void is a status state other than done;
a void rollout never passes and adds no turns. A retry is a status entry with attempts > 1. List
price sums costs.csv list_price_usd_equiv and rounds half up to cents, per model and for the total.
inputs_sha256 is sha256 over the sorted lines `path\\0sha256(bytes)\\n` for every score.json and
usage.json file plus status.json and costs.csv, the same algorithm as evals/summarize.py.

The kill gate passes only when Opus's mean score on the hard task is at most 0.5 and Haiku's mean
score sits below Opus's.

--check recomputes the outputs and exits 1 when a file on disk differs (drift). Errors exit 2.
Standard library only.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

V2 = Path(__file__).resolve().parent
EVALS = V2.parent
SUMMARY_URL = "https://github.com/ritchwoodj-code/judge-c/blob/main/evals/v2/spike-summary.json"
INPUT_RX = [re.compile(r"(?:.*/)?score\.json"), re.compile(r"(?:.*/)?usage\.json"), re.compile(r"status\.json"), re.compile(r"costs\.csv")]
SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache"}
OPUS_HARD_MAX = 0.5
BLOCKS = ["table", "cost"]


class SummaryError(Exception):
    """The spike run tree breaks a summary rule."""


def files_under(root):
    out = []
    for p in root.rglob("*"):
        if p.is_file() and not SKIP_DIRS.intersection(p.relative_to(root).parts):
            out.append(p.relative_to(root).as_posix())
    return sorted(out)


def inputs_hash(root):
    picked = [f for f in files_under(root) if any(rx.fullmatch(f) for rx in INPUT_RX)]
    lines = "".join(f"{f}\0{hashlib.sha256((root / f).read_bytes()).hexdigest()}\n" for f in picked)
    return hashlib.sha256(lines.encode("utf-8")).hexdigest(), len(picked)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def cents(value):
    return float(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def load_rollouts(root, plan):
    """{(model, task): [{"score", "pass", "void", "turns"}, ...]} after the plan and status checks."""
    status = read_json(root / "status.json")
    models = [m["key"] for m in plan["models"]]
    tasks = list(plan["tasks"])
    want = int(plan["rollouts"])
    found = {(m.name, t.name) for m in root.iterdir() if m.is_dir() for t in m.iterdir() if t.is_dir()}
    extra = sorted(f"{m}/{t}" for (m, t) in found if m not in models or t not in tasks)
    if extra:
        raise SummaryError(f"run tree holds {', '.join(extra)}, which the plan does not list")
    runs = {}
    seen = set()
    for m in models:
        for t in tasks:
            keys = sorted((k for k in status if k.rsplit("/", 1)[0] == f"{m}/{t}"), key=lambda k: int(k.rsplit("/", 1)[1]))
            if len(keys) != want:
                raise SummaryError(f"{m}/{t} has {len(keys)} rollouts, needs exactly {want}")
            cell = []
            for key in keys:
                st = status[key]
                seen.add(key)
                if st.get("state") != "done":
                    cell.append({"score": 0.0, "pass": False, "void": True, "turns": None, "attempts": int(st.get("attempts") or 0)})
                    continue
                d = root / key
                sp, up = d / "score.json", d / "usage.json"
                if not sp.is_file() or not up.is_file():
                    raise SummaryError(f"{key} is done but lacks score.json or usage.json")
                doc = read_json(sp)
                score = float(doc["score"])
                if abs(float(Fraction(str(doc["fraction"]))) - score) > 1e-9:
                    raise SummaryError(f"{key} fraction {doc['fraction']} disagrees with score {score}")
                if st.get("score") is None or abs(float(st["score"]) - score) > 1e-9:
                    raise SummaryError(f"{key} status score {st.get('score')} disagrees with score.json {score}")
                cell.append({"score": score, "pass": score == 1.0, "void": False, "turns": int(read_json(up)["num_turns"]), "attempts": int(st.get("attempts") or 0)})
            runs[(m, t)] = cell
    stray = sorted(set(status) - seen)
    if stray:
        raise SummaryError(f"status.json lists {len(stray)} rollouts outside the plan, first {stray[0]}")
    return runs


def load_costs(root, runs):
    """{model: Decimal list price}, checking each model's costs.csv rollouts against the run tree."""
    totals = {}
    counts = {}
    with open(root / "costs.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            m = row["model"]
            totals[m] = totals.get(m, Decimal(0)) + Decimal(row["list_price_usd_equiv"])
            counts[m] = counts.get(m, 0) + int(row["rollouts"])
    for m in sorted({m for (m, _) in runs}):
        n = sum(len(c) for (mm, _), c in runs.items() if mm == m)
        if counts.get(m) != n:
            raise SummaryError(f"costs.csv lists {counts.get(m)} rollouts for {m}, the run tree holds {n}")
    extra = sorted(set(totals) - {m for (m, _) in runs})
    if extra:
        raise SummaryError(f"costs.csv lists models outside the plan: {', '.join(extra)}")
    return totals


def load_tasks(manifest, tasks):
    with open(manifest, newline="", encoding="utf-8") as f:
        rows = {row["task_id"]: row for row in csv.DictReader(f)}
    missing = [t for t in tasks if t not in rows]
    if missing:
        raise SummaryError(f"tasks missing from the manifest: {', '.join(missing)}")
    return {t: {"tier": rows[t]["tier"], "seed": int(rows[t]["seed"])} for t in tasks}


def mean(xs):
    return round(sum(xs) / len(xs), 3)


def cell_stats(cell):
    turns = [r["turns"] for r in cell if r["turns"] is not None]
    return {
        "n": len(cell),
        "passes": sum(r["pass"] for r in cell),
        "mean_score": mean([r["score"] for r in cell]),
        "turns_min": min(turns) if turns else None,
        "turns_max": max(turns) if turns else None,
    }


def kill_gate(runs, tasks):
    hard = [t for t, v in tasks.items() if v["tier"] == "hard"]
    opus = {m for (m, _) in runs if "opus" in m}
    haiku = {m for (m, _) in runs if "haiku" in m}
    if not hard or not opus or not haiku:
        raise SummaryError("the kill gate needs a hard task, an Opus model and a Haiku model")
    scores = lambda pick: [r["score"] for (m, t), c in runs.items() if pick(m, t) for r in c]
    opus_hard = mean(scores(lambda m, t: m in opus and t in hard))
    opus_mean = mean(scores(lambda m, t: m in opus))
    haiku_mean = mean(scores(lambda m, t: m in haiku))
    hard_ok = opus_hard <= OPUS_HARD_MAX
    below = haiku_mean < opus_mean
    return {"opus_hard_max": OPUS_HARD_MAX, "opus_hard_mean": opus_hard, "haiku_mean": haiku_mean, "opus_mean": opus_mean, "opus_hard_ok": hard_ok, "haiku_below_opus": below, "pass": hard_ok and below}


def build_summary(root, plan_path, manifest):
    root = Path(root)
    plan = read_json(Path(plan_path))
    runs = load_rollouts(root, plan)
    tasks = load_tasks(manifest, plan["tasks"])
    prices = load_costs(root, runs)
    sha, count = inputs_hash(root)
    models = {}
    for m in (p["key"] for p in plan["models"]):
        flat = [r for t in plan["tasks"] for r in runs[(m, t)]]
        models[m] = {
            "n": len(flat),
            "passes": sum(r["pass"] for r in flat),
            "mean_score": mean([r["score"] for r in flat]),
            "list_price_usd": cents(prices.get(m, Decimal(0))),
            "tasks": {t: cell_stats(runs[(m, t)]) for t in plan["tasks"]},
        }
    every = [r for c in runs.values() for r in c]
    return {
        "plan": plan["id"],
        "pass_rule": "score == 1.0",
        "rollouts_per_task": int(plan["rollouts"]),
        "inputs_sha256": sha,
        "inputs_files": count,
        "tasks": tasks,
        "rollouts": len(every),
        "passes": sum(r["pass"] for r in every),
        "voids": sum(r["void"] for r in every),
        "retries": sum(r["attempts"] > 1 for r in every),
        "list_price_usd_total": cents(sum(prices.values(), Decimal(0))),
        "models": models,
        "kill_gate": kill_gate(runs, tasks),
    }


def link():
    return f"[spike-summary.json]({SUMMARY_URL})"


def turns(cell):
    if cell["turns_min"] is None:
        return "none"
    return str(cell["turns_min"]) if cell["turns_min"] == cell["turns_max"] else f"{cell['turns_min']}-{cell['turns_max']}"


def render_markdown(s):
    out = {}
    rows = ["| Model | Task | Tier | Rollouts | Passes | Mean score | Turns | Source |", "|---|---|---|---|---|---|---|---|"]
    for m, v in s["models"].items():
        for t, c in v["tasks"].items():
            rows.append(f"| {m} | {t} | {s['tasks'][t]['tier']} | {c['n']} | {c['passes']} | {c['mean_score']} | {turns(c)} | {link()} |")
    out["table"] = rows

    rows = ["| Model | List price (USD) | Source |", "|---|---|---|"]
    for m, v in s["models"].items():
        rows.append(f"| {m} | {v['list_price_usd']:.2f} | {link()} |")
    rows.append(f"| Total | {s['list_price_usd_total']:.2f} | {link()} |")
    rows += ["", f"- The spike scored {s['rollouts']} rollouts, {s['rollouts_per_task']} for each task and model ({link()}).",
             f"- The status file records {s['voids']} voids and {s['retries']} retries ({link()})."]
    out["cost"] = rows

    text = ["# Judge-C v2 Stage A spike", "", "`evals/v2/spike_summary.py` writes this file and `spike-summary.json` from `evals/runs/v2-spike`. Edit the script, not this file.", ""]
    for name in BLOCKS:
        text += [f"## {name.capitalize()}", "", f"<!-- spike:{name} -->", *out[name], f"<!-- /spike:{name} -->", ""]
    return "\n".join(text)


def dump(obj):
    return json.dumps(obj, indent=2) + "\n"


def emit(outputs, check):
    """Write {path: text}, or with check compare and report drift. Returns the exit code."""
    drift = []
    for path, text in outputs.items():
        if check:
            have = path.read_text(encoding="utf-8") if path.is_file() else None
            if have != text:
                drift.append(path.name)
                print(f"DRIFT {path.name}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"WROTE {path.name}")
    if check:
        print(f"CHECK {'FAIL' if drift else 'PASS'} files={len(outputs)} drift={len(drift)}")
    return 1 if drift else 0


def main(argv):
    ap = argparse.ArgumentParser(description="Summarize the Judge-C v2 Stage A spike.")
    ap.add_argument("--runs-root", type=Path, default=EVALS / "runs" / "v2-spike")
    ap.add_argument("--plan", type=Path, default=V2 / "spike-plan.json")
    ap.add_argument("--manifest", type=Path, default=V2 / "task-manifest.csv")
    ap.add_argument("--out-dir", type=Path, default=V2)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    try:
        s = build_summary(args.runs_root, args.plan, args.manifest)
        outputs = {args.out_dir / "spike-summary.json": dump(s), args.out_dir / "spike-summary.md": render_markdown(s)}
    except (SummaryError, KeyError, ValueError, TypeError, ZeroDivisionError, OSError, ArithmeticError) as e:
        print(f"ERROR {type(e).__name__}: {e}")
        return 2
    return emit(outputs, args.check)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
