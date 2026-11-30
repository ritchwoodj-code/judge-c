"""Summarize the Judge-C v1 eval runs into evals/full/summary.json and evals/full/summary.md.

Usage:
  python3 -I evals/summarize.py [--runs-root DIR] [--manifest CSV] [--out-dir DIR] [--check]
  python3 -I evals/summarize.py --holdout-root ABS [--out-dir DIR] [--check]

Public mode reads <runs-root>/<model>/<task>/<rollout>/score.json, status.json, every
status.before-*.json and every attempts/*/usage.json, then writes summary.json and summary.md.
Holdout mode reads the same layout under --holdout-root and writes only holdout-summary.json,
which holds per-model aggregates and no task id, seed or path. The holdout root is an input only.

Rules: a rollout passes when score == 1.0, and its fraction must agree with its score. Each
(model, task) needs exactly 5 rollouts. pass_at_1 is the mean of c/n over tasks, and pass_at_5
uses the unbiased estimator 1 - C(n-c, k) / C(n, k). inputs_sha256 is sha256 over the sorted
lines `path\\0sha256(bytes)\\n` for every score.json, status*.json and attempts/*/usage.json file.

--check recomputes the outputs and exits 1 when a file on disk differs (drift). Errors exit 2.
Standard library only.
"""

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path

ROLLOUTS = 5
EVALS = Path(__file__).resolve().parent
SUMMARY_URL = "https://github.com/ritchwoodj-code/judge-c/blob/main/evals/full/summary.json"
INPUT_RX = [re.compile(r"(?:.*/)?score\.json"), re.compile(r"(?:.*/)?status[^/]*\.json"), re.compile(r"(?:.*/)?attempts/[^/]*/usage\.json")]
SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache"}
TIER_ORDER = ["easy", "medium", "hard"]
BLOCKS = ["models", "templates", "tiers", "infra"]


class SummaryError(Exception):
    """The run tree breaks a summary rule."""


def model_rank(key):
    for i, word in enumerate(("haiku", "sonnet", "opus")):
        if word in key:
            return (i, key)
    return (3, key)


def tier_rank(tier):
    return (TIER_ORDER.index(tier), tier) if tier in TIER_ORDER else (len(TIER_ORDER), tier)


def pass_at_k(n, c, k):
    """Unbiased pass@k for one task with c passes in n rollouts."""
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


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


def load_rollouts(root):
    """{(model, task): [score, ...]} after the pass-rule, rollout-count and status checks."""
    status = read_json(root / "status.json")
    runs = {}
    seen = set()
    for model_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        for task_dir in sorted(p for p in model_dir.iterdir() if p.is_dir()):
            scores = []
            for r_dir in sorted((p for p in task_dir.iterdir() if p.is_dir() and p.name.isdigit()), key=lambda p: int(p.name)):
                key = f"{model_dir.name}/{task_dir.name}/{r_dir.name}"
                sp = r_dir / "score.json"
                if not sp.is_file():
                    raise SummaryError(f"{key} has no score.json")
                doc = read_json(sp)
                score = float(doc["score"])
                if abs(float(Fraction(str(doc["fraction"]))) - score) > 1e-9:
                    raise SummaryError(f"{key} fraction {doc['fraction']} disagrees with score {score}")
                st = status.get(key)
                if not st or st.get("state") != "done" or st.get("score") is None or abs(float(st["score"]) - score) > 1e-9:
                    raise SummaryError(f"{key} status entry {st} disagrees with score.json {score}")
                seen.add(key)
                scores.append(score)
            if len(scores) != ROLLOUTS:
                raise SummaryError(f"{model_dir.name}/{task_dir.name} has {len(scores)} scored rollouts, needs exactly {ROLLOUTS} rollouts")
            runs[(model_dir.name, task_dir.name)] = scores
    extra = sorted(set(status) - seen)
    if extra:
        raise SummaryError(f"status.json lists {len(extra)} rollouts with no score.json, first {extra[0]}")
    if not runs:
        raise SummaryError("no scored rollouts")
    return runs


def reruns(root):
    """Rollouts whose status entry changed between a status.before-*.json file and status.json."""
    current = read_json(root / "status.json")
    prior = {}
    for before in sorted(root.glob("status.before-*.json")):
        old = read_json(before)
        for key, entry in current.items():
            if key in old and old[key] != entry and key not in prior:
                prior[key] = old[key].get("state") or "unknown"
    by_state = {}
    for state in prior.values():
        by_state[state] = by_state.get(state, 0) + 1
    return len(prior), dict(sorted(by_state.items()))


def archived_attempts(root):
    paths = [f for f in files_under(root) if INPUT_RX[2].fullmatch(f)]
    null_tokens = 0
    walls = []
    for f in paths:
        doc = read_json(root / f)
        tokens = [v for k, v in doc.items() if k.endswith("_tokens")]
        if tokens and all(v is None for v in tokens):
            null_tokens += 1
        if doc.get("wall_s") is not None:
            walls.append(float(doc["wall_s"]))
    rollouts = {f.split("/attempts/")[0] for f in paths}
    return {
        "archived_attempts": len(paths),
        "archived_attempts_null_tokens": null_tokens,
        "rollouts_with_archived_attempts": len(rollouts),
        "archived_attempts_max_wall_s": round(max(walls), 3) if walls else None,
    }


def stats(groups):
    """Aggregate a list of per-task score lists into n, passes, pass_at_1, pass_at_5, mean_reward."""
    n = sum(len(g) for g in groups)
    passes = sum(1 for g in groups for s in g if s == 1.0)
    return {
        "n": n,
        "passes": passes,
        "pass_at_1": round(sum(pass_at_k(len(g), sum(s == 1.0 for s in g), 1) for g in groups) / len(groups), 3),
        "pass_at_5": round(sum(pass_at_k(len(g), sum(s == 1.0 for s in g), 5) for g in groups) / len(groups), 3),
        "mean_reward": round(sum(s for g in groups for s in g) / n, 3),
    }


def load_tiers(manifest):
    with open(manifest, newline="", encoding="utf-8") as f:
        return {row["task_id"]: row["tier"] for row in csv.DictReader(f)}


def view(runs, models, key_of):
    out = {}
    for name in sorted({key_of(t) for (_, t) in runs if key_of(t) is not None}):
        out[name] = {m: stats([s for (mm, t), s in runs.items() if mm == m and key_of(t) == name]) for m in models}
    return out


def build_summary(root, manifest):
    root = Path(root)
    runs = load_rollouts(root)
    tiers = load_tiers(manifest)
    missing = sorted({t for (_, t) in runs if t not in tiers})
    if missing:
        raise SummaryError(f"tasks missing from the manifest: {', '.join(missing)}")
    models = sorted({m for (m, _) in runs}, key=model_rank)
    tasks = sorted({t for (_, t) in runs})
    sha, count = inputs_hash(root)
    n_reruns, by_state = reruns(root)
    tier_view = view(runs, models, lambda t: tiers[t])
    no_t08 = view(runs, models, lambda t: None if t.startswith("T08-") else tiers[t])
    return {
        "pass_rule": "score == 1.0",
        "rollouts_per_task": ROLLOUTS,
        "tasks": len(tasks),
        "inputs_sha256": sha,
        "inputs_files": count,
        "models": {m: stats([s for (mm, _), s in sorted(runs.items()) if mm == m]) for m in models},
        "templates": view(runs, models, lambda t: t.split("-")[0]),
        "tiers": dict(sorted(tier_view.items(), key=lambda kv: tier_rank(kv[0]))),
        "tiers_excluding_T08": dict(sorted(no_t08.items(), key=lambda kv: tier_rank(kv[0]))),
        "infra": {"rollouts": sum(len(s) for s in runs.values()), "reruns_after_fault": n_reruns, "reruns_by_prior_state": by_state, **archived_attempts(root)},
    }


def build_holdout(root):
    root = Path(root)
    runs = load_rollouts(root)
    models = sorted({m for (m, _) in runs}, key=model_rank)
    agg = {}
    for m in models:
        s = stats([s for (mm, _), s in sorted(runs.items()) if mm == m])
        agg[m] = {"n": s["n"], "passes": s["passes"], "pass_at_1": s["pass_at_1"], "mean_reward": s["mean_reward"]}
    return {"tasks": len({t for (_, t) in runs}), "rollouts_per_task": ROLLOUTS, "reruns_after_fault": reruns(root)[0], "models": agg}


def link():
    return f"[summary.json]({SUMMARY_URL})"


def tier_table(views, models):
    rows = ["| Tier | Rollouts per model | " + " | ".join(models) + " | Source |", "|---" * (len(models) + 3) + "|"]
    for tier, cells in views.items():
        ns = {cells[m]["n"] for m in models}
        if len(ns) != 1:
            raise SummaryError(f"tier {tier} has uneven rollout counts {sorted(ns)}")
        rows.append(f"| {tier} | {ns.pop()} | " + " | ".join(str(cells[m]["passes"]) for m in models) + f" | {link()} |")
    return rows


def render_markdown(s):
    models = list(s["models"])
    out = {}
    rows = ["| Model | Rollouts | Passes | `pass_at_1` | `pass_at_5` | `mean_reward` | Source |", "|---|---|---|---|---|---|---|"]
    for m, v in s["models"].items():
        rows.append(f"| {m} | {v['n']} | {v['passes']} | {v['pass_at_1']} | {v['pass_at_5']} | {v['mean_reward']} | {link()} |")
    out["models"] = rows

    ns = {cell["n"] for t in s["templates"].values() for cell in t.values()}
    uniform = len(ns) == 1
    rows = [f"Each cell counts passes out of {next(iter(ns))} rollouts for one model and template ({link()})." if uniform else f"Each cell counts passes of rollouts for one model and template ({link()}).", ""]
    rows += ["| Template | " + " | ".join(models) + " | Source |", "|---" * (len(models) + 2) + "|"]
    for t, cells in s["templates"].items():
        vals = [str(cells[m]["passes"]) if uniform else f"{cells[m]['passes']} of {cells[m]['n']}" for m in models]
        rows.append(f"| {t} | " + " | ".join(vals) + f" | {link()} |")
    out["templates"] = rows

    rows = [f"Each cell counts passes for one model across every public task with that tier label ({link()}).", ""]
    rows += tier_table(s["tiers"], models)
    rows += ["", f"The same view with the T08 tasks left out ({link()}).", ""]
    rows += tier_table(s["tiers_excluding_T08"], models)
    out["tiers"] = rows

    inf = s["infra"]
    rows = [f"- The public run scored {inf['rollouts']} rollouts, {s['rollouts_per_task']} for each task and model ({link()})."]
    if inf["reruns_after_fault"]:
        parts = " and ".join(f"{n} after a {state} fault" for state, n in inf["reruns_by_prior_state"].items())
        rows.append(f"- The status files record {inf['reruns_after_fault']} reruns after a fault: {parts} ({link()}).")
    else:
        rows.append(f"- The status files record no reruns after a fault ({link()}).")
    if inf["archived_attempts"]:
        nulls = inf["archived_attempts_null_tokens"]
        lead = f"{nulls}" if nulls == inf["archived_attempts"] else f"{nulls} of {inf['archived_attempts']}"
        rows.append(f"- {inf['rollouts_with_archived_attempts']} rollouts keep {inf['archived_attempts']} archived launches, and {lead} of them have null token counts ({link()}).")
        rows.append(f"- The longest archived launch ran {inf['archived_attempts_max_wall_s']} seconds ({link()}).")
    out["infra"] = rows

    text = ["# Judge-C v1 results", "", "`evals/summarize.py` writes this file and `summary.json` from `evals/runs/full`. Edit the script, not this file.", ""]
    for name in BLOCKS:
        text += [f"## {name.capitalize()}", "", f"<!-- results:{name} -->", *out[name], f"<!-- /results:{name} -->", ""]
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
    ap = argparse.ArgumentParser(description="Summarize the Judge-C v1 eval runs.")
    ap.add_argument("--runs-root", type=Path, default=EVALS / "runs" / "full")
    ap.add_argument("--manifest", type=Path, default=EVALS / "task-manifest.csv")
    ap.add_argument("--out-dir", type=Path, default=EVALS / "full")
    ap.add_argument("--holdout-root", type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.holdout_root:
            outputs = {args.out_dir / "holdout-summary.json": dump(build_holdout(args.holdout_root))}
        else:
            s = build_summary(args.runs_root, args.manifest)
            outputs = {args.out_dir / "summary.json": dump(s), args.out_dir / "summary.md": render_markdown(s)}
    except (SummaryError, KeyError, ValueError, TypeError, ZeroDivisionError, OSError) as e:
        print(f"ERROR {type(e).__name__}: {e}")
        return 2
    return emit(outputs, args.check)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
