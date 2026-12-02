"""Summarize the Judge-C v1 eval runs into evals/full/summary.json and evals/full/summary.md.

Usage:
  python3 -I evals/summarize.py [--runs-root DIR ...] [--manifest CSV] [--models JSON] [--out-dir DIR]
                                [--sync-docs DOC ...] [--check]
  python3 -I evals/summarize.py --holdout-root ABS [--holdout-root ABS ...] [--models JSON] [--out-dir DIR] [--check]
  python3 -I evals/summarize.py --pilot-root DIR [--rpd N] [--out-dir DIR] [--check]

Public mode reads <runs-root>/<model>/<task>/<rollout>/score.json, status.json, every
status.before-*.json and every attempts/*/usage.json, then writes summary.json and summary.md.
--runs-root repeats, one root per run, such as evals/runs/full and evals/runs/full-gemini, and no
model may sit in two roots. --sync-docs copies every results block of summary.md into each named
doc, such as README.md and REPORT.md. Holdout mode reads the same layout under each --holdout-root
and writes only holdout-summary.json, which holds per-model aggregates and no task id, seed or
path. The holdout roots are inputs only. Pilot mode reads the Gemini pilot root and writes
gemini-pilot.json: requests and tokens per rollout, proxy retry rates, VOIDs, wall time, the quota
ids seen, and the projected days for the full run at --rpd requests per day, FITS or DOES_NOT_FIT.

Rules: a rollout passes when score == 1.0, and its fraction must agree with its score. Each
(model, task) of a claude-harness model needs exactly 5 rollouts and a fraction. A model of another
harness in --models may have fewer, at most 5, and may omit the fraction, which vf-run traces lack.
Such a model is partial: it reports n and complete false, and its pass_at_5 is null (n/a). Its rollout
folders without done.json, such as one the daily quota stopped, are skipped with their status entries.
pass_at_1 is the mean of c/n over tasks, and pass_at_5 uses the unbiased estimator
1 - C(n-c, k) / C(n, k). inputs_sha256 is sha256 over the sorted lines `path\\0sha256(bytes)\\n`
for every score.json, status*.json and attempts/*/usage.json file, with each path behind its
root's folder name when there are several roots.

When the models come from more than one harness, every model header reads `<model> (<harness_short>)`,
the models table gains a Harness column, and summary.json and holdout-summary.json carry the labels.
A summary of one harness, such as the Claude-only v1 run, renders exactly as before.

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
REPO = EVALS.parent
# The pilot projection: 40 public and 10 holdout tasks at 5 rollouts each, 5% spare requests, a 7-day window.
FULL_ROLLOUTS = 250
REQUEST_MARGIN = 1.05
WINDOW_DAYS = 7
# The plan switches to the fallback model when more than this share of requests needed a 5xx retry.
FALLBACK_5XX_SHARE = 0.10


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


def inputs_lines(root):
    picked = [f for f in files_under(root) if any(rx.fullmatch(f) for rx in INPUT_RX)]
    return [f"{f}\0{hashlib.sha256((root / f).read_bytes()).hexdigest()}\n" for f in picked]


def inputs_hash(root):
    lines = inputs_lines(root)
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest(), len(lines)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_labels(path):
    """{key: {harness, harness_short, harness_label}} from evals/models.json."""
    return {m["key"]: {"harness": m.get("harness"), "harness_short": m.get("harness_short"), "harness_label": m.get("harness_label")}
            for m in read_json(Path(path))["models"]}


def strict(model, labels):
    """A claude-harness model, or one with no label, needs exactly 5 rollouts and a fraction."""
    return (labels or {}).get(model, {}).get("harness", "claude") == "claude"


def load_rollouts(root, labels=None):
    """{(model, task): [score, ...]} after the pass-rule, rollout-count and status checks."""
    status = read_json(root / "status.json")
    runs = {}
    seen = set()
    for model_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        for task_dir in sorted(p for p in model_dir.iterdir() if p.is_dir()):
            scores = []
            for r_dir in sorted((p for p in task_dir.iterdir() if p.is_dir() and p.name.isdigit()), key=lambda p: int(p.name)):
                key = f"{model_dir.name}/{task_dir.name}/{r_dir.name}"
                # A partial run can stop on the quota mid-rollout; only the driver's done.json marks a scored rollout.
                if not strict(model_dir.name, labels) and not (r_dir / "done.json").is_file():
                    continue
                sp = r_dir / "score.json"
                if not sp.is_file():
                    raise SummaryError(f"{key} has no score.json")
                doc = read_json(sp)
                score = float(doc["score"])
                if (strict(model_dir.name, labels) or "fraction" in doc) and abs(float(Fraction(str(doc["fraction"]))) - score) > 1e-9:
                    raise SummaryError(f"{key} fraction {doc['fraction']} disagrees with score {score}")
                st = status.get(key)
                if not st or st.get("state") != "done" or st.get("score") is None or abs(float(st["score"]) - score) > 1e-9:
                    raise SummaryError(f"{key} status entry {st} disagrees with score.json {score}")
                seen.add(key)
                scores.append(score)
            if not scores and not strict(model_dir.name, labels):
                continue
            if strict(model_dir.name, labels) and len(scores) != ROLLOUTS:
                raise SummaryError(f"{model_dir.name}/{task_dir.name} has {len(scores)} scored rollouts, needs exactly {ROLLOUTS} rollouts")
            if not 1 <= len(scores) <= ROLLOUTS:
                raise SummaryError(f"{model_dir.name}/{task_dir.name} has {len(scores)} scored rollouts, needs at most {ROLLOUTS} rollouts and at least 1")
            runs[(model_dir.name, task_dir.name)] = scores
    extra = sorted(k for k in set(status) - seen
                   if strict(k.split("/")[0], labels) or (status[k] or {}).get("state") == "done")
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


def stats(groups, partial=False):
    """Aggregate a list of per-task score lists into n, passes, pass_at_1, pass_at_5, mean_reward.

    A partial model's pass_at_5 is None, since fewer than 5 rollouts can't estimate it. A partial model
    with no rollouts in a view gets n 0 and None rates.
    """
    n = sum(len(g) for g in groups)
    if not n:
        return {"n": 0, "passes": 0, "pass_at_1": None, "pass_at_5": None, "mean_reward": None}
    passes = sum(1 for g in groups for s in g if s == 1.0)
    return {
        "n": n,
        "passes": passes,
        "pass_at_1": round(sum(pass_at_k(len(g), sum(s == 1.0 for s in g), 1) for g in groups) / len(groups), 3),
        "pass_at_5": None if partial else round(sum(pass_at_k(len(g), sum(s == 1.0 for s in g), 5) for g in groups) / len(groups), 3),
        "mean_reward": round(sum(s for g in groups for s in g) / n, 3),
    }


def load_tiers(manifest):
    with open(manifest, newline="", encoding="utf-8") as f:
        return {row["task_id"]: row["tier"] for row in csv.DictReader(f)}


def view(runs, models, key_of, partial=frozenset()):
    out = {}
    for name in sorted({key_of(t) for (_, t) in runs if key_of(t) is not None}):
        out[name] = {m: stats([s for (mm, t), s in runs.items() if mm == m and key_of(t) == name], m in partial) for m in models}
    return out


def as_roots(roots):
    return [Path(r) for r in (roots if isinstance(roots, (list, tuple)) else [roots])]


def merged_rollouts(roots, labels):
    """The rollouts of every root in one dict. A model found in two roots is an error."""
    runs, owner = {}, {}
    for root in roots:
        for (m, t), scores in load_rollouts(root, labels).items():
            if owner.setdefault(m, root) != root:
                raise SummaryError(f"{m} appears in two run roots, {owner[m]} and {root}")
            runs[(m, t)] = scores
    return runs


def harness_of(models, labels):
    """{model: harness_short} when the models come from more than one harness, else None."""
    shorts = {m: (labels or {}).get(m, {}).get("harness_short") for m in models}
    if len(set(shorts.values())) <= 1:
        return None
    unlabeled = sorted(m for m, s in shorts.items() if not s)
    if unlabeled:
        raise SummaryError(f"models of several harnesses need a harness_short in --models, and {unlabeled[0]} has none")
    return shorts


def partial_models(runs, models):
    """Models short of 5 rollouts on some task, or missing a task another model ran."""
    tasks = {t for (_, t) in runs}
    return frozenset(m for m in models if {t for (mm, t) in runs if mm == m} != tasks
                     or any(len(s) < ROLLOUTS for (mm, _), s in runs.items() if mm == m))


def display(root):
    root = Path(root).resolve()
    return root.relative_to(REPO).as_posix() if root.is_relative_to(REPO) else root.name


def build_summary(roots, manifest, labels=None):
    roots = as_roots(roots)
    runs = merged_rollouts(roots, labels)
    tiers = load_tiers(manifest)
    missing = sorted({t for (_, t) in runs if t not in tiers})
    if missing:
        raise SummaryError(f"tasks missing from the manifest: {', '.join(missing)}")
    models = sorted({m for (m, _) in runs}, key=model_rank)
    tasks = sorted({t for (_, t) in runs})
    harness = harness_of(models, labels)
    partial = partial_models(runs, models)
    if len(roots) == 1:
        sha, count = inputs_hash(roots[0])
    else:
        parts = [(r.name, inputs_lines(r)) for r in roots]
        lines = "".join(f"{name}/{line}" for name, ls in parts for line in ls)
        sha, count = hashlib.sha256(lines.encode("utf-8")).hexdigest(), sum(len(ls) for _, ls in parts)
    n_reruns, by_state = 0, {}
    archived = {"archived_attempts": 0, "archived_attempts_null_tokens": 0, "rollouts_with_archived_attempts": 0, "archived_attempts_max_wall_s": None}
    for r in roots:
        n, states = reruns(r)
        n_reruns += n
        for state, k in states.items():
            by_state[state] = by_state.get(state, 0) + k
        a = archived_attempts(r)
        for key in ("archived_attempts", "archived_attempts_null_tokens", "rollouts_with_archived_attempts"):
            archived[key] += a[key]
        walls = [w for w in (archived["archived_attempts_max_wall_s"], a["archived_attempts_max_wall_s"]) if w is not None]
        archived["archived_attempts_max_wall_s"] = max(walls) if walls else None
    tier_view = view(runs, models, lambda t: tiers[t], partial)
    no_t08 = view(runs, models, lambda t: None if t.startswith("T08-") else tiers[t], partial)
    model_stats = {m: stats([s for (mm, _), s in sorted(runs.items()) if mm == m], m in partial) for m in models}
    if harness:
        for m in models:
            model_stats[m].update({"harness": harness[m], "harness_label": labels[m]["harness_label"], "complete": m not in partial})
    out = {
        "pass_rule": "score == 1.0",
        "rollouts_per_task": ROLLOUTS,
        "tasks": len(tasks),
        "inputs_sha256": sha,
        "inputs_files": count,
        "models": model_stats,
        "templates": view(runs, models, lambda t: t.split("-")[0], partial),
        "tiers": dict(sorted(tier_view.items(), key=lambda kv: tier_rank(kv[0]))),
        "tiers_excluding_T08": dict(sorted(no_t08.items(), key=lambda kv: tier_rank(kv[0]))),
        "infra": {"rollouts": sum(len(s) for s in runs.values()), "reruns_after_fault": n_reruns, "reruns_by_prior_state": dict(sorted(by_state.items())), **archived},
    }
    if len(roots) > 1:
        out["runs_roots"] = [display(r) for r in roots]
    return out


def build_holdout(roots, labels=None):
    roots = as_roots(roots)
    runs = merged_rollouts(roots, labels)
    models = sorted({m for (m, _) in runs}, key=model_rank)
    harness = harness_of(models, labels)
    partial = partial_models(runs, models)
    agg = {}
    for m in models:
        s = stats([s for (mm, _), s in sorted(runs.items()) if mm == m], m in partial)
        agg[m] = {"n": s["n"], "passes": s["passes"], "pass_at_1": s["pass_at_1"], "mean_reward": s["mean_reward"]}
        if harness:
            agg[m].update({"harness": harness[m], "complete": m not in partial})
    return {"tasks": len({t for (_, t) in runs}), "rollouts_per_task": ROLLOUTS, "reruns_after_fault": sum(reruns(r)[0] for r in roots), "models": agg}


def link():
    return f"[summary.json]({SUMMARY_URL})"


def rate(v, key):
    return "n/a" if v[key] is None else v[key]


def tier_table(views, models, heads=None, mixed=False):
    """One row per tier. Uneven rollout counts are an error for one harness, and read "p of n" for several."""
    heads = heads or models
    rows = ["| Tier | Rollouts per model | " + " | ".join(heads) + " | Source |", "|---" * (len(models) + 3) + "|"]
    for tier, cells in views.items():
        ns = {cells[m]["n"] for m in models}
        if len(ns) == 1:
            rows.append(f"| {tier} | {ns.pop()} | " + " | ".join(str(cells[m]["passes"]) for m in models) + f" | {link()} |")
        elif mixed:
            rows.append(f"| {tier} | mixed | " + " | ".join(f"{cells[m]['passes']} of {cells[m]['n']}" for m in models) + f" | {link()} |")
        else:
            raise SummaryError(f"tier {tier} has uneven rollout counts {sorted(ns)}")
    return rows


def render_markdown(s):
    models = list(s["models"])
    # Several harnesses label every model header and add a Harness column; one harness renders as before.
    mixed = any("harness" in v for v in s["models"].values())
    heads = [f"{m} ({s['models'][m]['harness']})" for m in models] if mixed else models
    out = {}
    if mixed:
        rows = ["| Model | Harness | Rollouts | Passes | `pass_at_1` | `pass_at_5` | `mean_reward` | Source |", "|---|---|---|---|---|---|---|---|"]
        for m, v in s["models"].items():
            rows.append(f"| {m} | {v['harness_label']} | {v['n']} | {v['passes']} | {rate(v, 'pass_at_1')} | {rate(v, 'pass_at_5')} | {rate(v, 'mean_reward')} | {link()} |")
        partial = [m for m, v in s["models"].items() if not v["complete"]]
        if partial:
            rows += ["", f"A partial run, short of {s['rollouts_per_task']} rollouts on some task, leaves `pass_at_5` at n/a: {', '.join(partial)} ({link()})."]
    else:
        rows = ["| Model | Rollouts | Passes | `pass_at_1` | `pass_at_5` | `mean_reward` | Source |", "|---|---|---|---|---|---|---|"]
        for m, v in s["models"].items():
            rows.append(f"| {m} | {v['n']} | {v['passes']} | {rate(v, 'pass_at_1')} | {rate(v, 'pass_at_5')} | {rate(v, 'mean_reward')} | {link()} |")
    out["models"] = rows

    ns = {cell["n"] for t in s["templates"].values() for cell in t.values()}
    uniform = len(ns) == 1
    rows = [f"Each cell counts passes out of {next(iter(ns))} rollouts for one model and template ({link()})." if uniform else f"Each cell counts passes of rollouts for one model and template ({link()}).", ""]
    rows += ["| Template | " + " | ".join(heads) + " | Source |", "|---" * (len(models) + 2) + "|"]
    for t, cells in s["templates"].items():
        vals = [str(cells[m]["passes"]) if uniform else f"{cells[m]['passes']} of {cells[m]['n']}" for m in models]
        rows.append(f"| {t} | " + " | ".join(vals) + f" | {link()} |")
    out["templates"] = rows

    rows = [f"Each cell counts passes for one model across every public task with that tier label ({link()}).", ""]
    rows += tier_table(s["tiers"], models, heads, mixed)
    rows += ["", f"The same view with the T08 tasks left out ({link()}).", ""]
    rows += tier_table(s["tiers_excluding_T08"], models, heads, mixed)
    out["tiers"] = rows

    inf = s["infra"]
    if mixed:
        rows = [f"- The public runs scored {inf['rollouts']} rollouts across {len(models)} models ({link()})."]
    else:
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

    sources = " and ".join(f"`{r}`" for r in s.get("runs_roots", ["evals/runs/full"]))
    text = ["# Judge-C v1 results", "", f"`evals/summarize.py` writes this file and `summary.json` from {sources}. Edit the script, not this file.", ""]
    for name in BLOCKS:
        text += [f"## {name.capitalize()}", "", f"<!-- results:{name} -->", *out[name], f"<!-- /results:{name} -->", ""]
    return "\n".join(text)


def block_rx(name):
    return re.compile(rf"(<!-- results:{name} -->\n)(.*?)(<!-- /results:{name} -->)", re.S)


def block(text, name):
    """The body of one results block, or None when the text has no such block."""
    m = block_rx(name).search(text)
    return m.group(2) if m else None


def synced_doc(doc_text, summary_md, doc_name):
    """doc_text with every results block replaced by the same block of summary.md."""
    for name in BLOCKS:
        if block(doc_text, name) is None:
            raise SummaryError(f"{doc_name} has no <!-- results:{name} --> block")
        body = block(summary_md, name)
        doc_text = block_rx(name).sub(lambda m: m.group(1) + body + m.group(3), doc_text, count=1)
    return doc_text


def nearest_rank(values, q):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


def build_pilot(root, rpd=None):
    """The P1 pilot report: requests, tokens, proxy retries, VOIDs, wall time, quotas and the full-run projection."""
    root = Path(root)
    status = read_json(root / "status.json")
    usage_files = [f for f in files_under(root) if f.endswith("usage.json")]
    final, done = [], []
    for key, st in sorted(status.items()):
        d = root / key
        if st.get("state") == "done" and (d / "score.json").is_file() and (d / "usage.json").is_file():
            done.append(d)
            final.append(read_json(d / "usage.json"))
    if not final:
        raise SummaryError("the pilot root has no done rollout with a usage.json")
    req = [int(u.get("requests") or 0) for u in final]
    mean_req = sum(req) / len(req)
    logged = [json.loads(line) for d in done if (d / "requests.jsonl").is_file()
              for line in (d / "requests.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    statuses = {}
    for line in logged:
        statuses[str(line.get("status"))] = statuses.get(str(line.get("status")), 0) + 1
    share = lambda n: round(n / len(logged), 4) if logged else None  # noqa: E731
    with_5xx = sum(1 for line in logged if (line.get("retries_5xx") or 0) > 0)
    audits = [root / f for f in files_under(root) if f.endswith("audit.txt")]
    void_audits = [a.read_text(encoding="utf-8") for a in audits if re.search(r"^VOID", a.read_text(encoding="utf-8"), re.M)]
    after_retries = sum(1 for text in void_audits if re.search(r"^VOID.*(\b5\d\d\b|provider waits)", text, re.M))
    walls = [float(u["wall_s"]) for u in final if u.get("wall_s") is not None]
    needed = round(FULL_ROLLOUTS * mean_req * REQUEST_MARGIN)
    days = round(needed / rpd, 1) if rpd else None
    return {
        "models": sorted({key.split("/")[0] for key in status}),
        "rollouts_done": len(final),
        "requests_total": sum(int(read_json(root / f).get("requests") or 0) for f in usage_files),
        "requests_per_rollout": {"mean": round(mean_req, 2), "p50": nearest_rank(req, 0.5), "p90": nearest_rank(req, 0.9)},
        "tokens_per_rollout": {k + "_mean": round(sum(float(u.get(f"{k}_tokens") or 0) for u in final) / len(final), 1)
                               for k in ("input", "output", "cache_read_input")},
        "retries": {"requests_logged": len(logged),
                    "share_429_retry": share(sum(1 for line in logged if (line.get("retries_429") or 0) > 0)),
                    "share_5xx_retry": share(with_5xx),
                    "passed_through_5xx": sum(n for s, n in statuses.items() if s.startswith("5")),
                    "statuses": dict(sorted(statuses.items()))},
        "voids": len(void_audits),
        "voids_after_proxy_retries": after_retries,
        "wall_s": {"total": round(sum(walls), 3), "mean": round(sum(walls) / len(walls), 3) if walls else None,
                   "max": round(max(walls), 3) if walls else None},
        "proxy_wait_ms_total": sum(int(u.get("proxy_wait_ms") or 0) for u in final),
        "quotas": {"quota_ids": sorted({line["quota_id"] for line in logged if line.get("quota_id")}),
                   "per_day_hits": sum(1 for line in logged if line.get("quota_per_day")),
                   "daily_exhausted": (root / "resume_after.json").is_file()},
        "projection": {"full_rollouts": FULL_ROLLOUTS, "request_margin": REQUEST_MARGIN, "window_days": WINDOW_DAYS, "rpd": rpd,
                       "requests_needed": needed, "projected_days": days,
                       "verdict": "UNKNOWN" if days is None else "FITS" if days <= WINDOW_DAYS else "DOES_NOT_FIT"},
        "fallback": {"share_5xx_over_limit": bool(logged) and with_5xx / len(logged) > FALLBACK_5XX_SHARE,
                     "switch_to_fallback": (bool(logged) and with_5xx / len(logged) > FALLBACK_5XX_SHARE) or after_retries > 0},
    }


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
    ap.add_argument("--runs-root", type=Path, action="append")
    ap.add_argument("--manifest", type=Path, default=EVALS / "task-manifest.csv")
    ap.add_argument("--models", type=Path, default=EVALS / "models.json")
    ap.add_argument("--out-dir", type=Path, default=EVALS / "full")
    ap.add_argument("--holdout-root", type=Path, action="append")
    ap.add_argument("--pilot-root", type=Path)
    ap.add_argument("--rpd", type=int)
    ap.add_argument("--sync-docs", type=Path, nargs="+", default=[])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.pilot_root:
            outputs = {args.out_dir / "gemini-pilot.json": dump(build_pilot(args.pilot_root, args.rpd))}
        elif args.holdout_root:
            outputs = {args.out_dir / "holdout-summary.json": dump(build_holdout(args.holdout_root, load_labels(args.models)))}
        else:
            s = build_summary(args.runs_root or [EVALS / "runs" / "full"], args.manifest, load_labels(args.models))
            md = render_markdown(s)
            outputs = {args.out_dir / "summary.json": dump(s), args.out_dir / "summary.md": md}
            for doc in args.sync_docs:
                outputs[doc] = synced_doc(doc.read_text(encoding="utf-8"), md, doc.name)
    except (SummaryError, KeyError, ValueError, TypeError, ZeroDivisionError, OSError) as e:
        print(f"ERROR {type(e).__name__}: {e}")
        return 2
    return emit(outputs, args.check)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
