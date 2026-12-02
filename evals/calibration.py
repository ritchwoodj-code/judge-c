"""Predict frontier pass@1 per task from the Haiku panel plus task features, then score it on the real evals.

Usage:
  python3 -I evals/calibration.py --holdout-panel ABS --holdout-actual ABS
                                  [--manifest CSV] [--panel DIR] [--actual DIR] [--out DIR] [--check]

Inputs. The panel is the G3 run (claude-haiku-5-5, 3 rollouts per task). The actual is the full eval run,
where claude-opus-5-5 is the frontier model. Each run folder holds status.json and
<model>/<task>/<rollout>/score.json plus done.json. A rollout passes when its score is 1.0, and pass@1 for a
task is passes / rollouts. Every rollout of the model must have the done state and a score.json for its task.

Predictor (plan section 23, G3). The task features are the generator's difficulty score, which
generator/difficulty.py builds from chain depth, cross-table hops and xrefs, near-miss distractors and the
API fault rate. The feature prior maps a task's score linearly onto its tier band from plan section 6:
the lowest score in the tier's range gets the band's top, and the highest score gets the band's bottom.
The ranges are easy 0 to MEDIUM_AT - 1, medium MEDIUM_AT to HARD_AT - 1, and hard HARD_AT to the highest
hard score in the manifest. predicted = (panel pass@1 + feature prior) / 2. No weight is fit to the actuals.

Outputs. calibration.md and calibration.svg in --out. The public split shows one row and one point per task.
The holdout split shows only its scored count, Spearman, MAE and out-of-band count, with no task id or score.
Spearman is Pearson correlation on 1-based average ranks, and it is undefined for fewer than 2 tasks or
constant ranks. Band edges count as inside.

--check recomputes both outputs and exits 1 when a file on disk differs or is missing. Errors exit 2.
Standard library only.
"""

import argparse
import csv
import importlib.util
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("judge_c_chart", Path(__file__).with_name("chart.py"))
chart = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chart)

PANEL_MODEL = "claude-haiku-5-5"
FRONTIER_MODEL = "claude-opus-5-5"
# Tier cuts from environments/judge_c_construction/generator/difficulty.py; a test keeps them in step.
MEDIUM_AT = 10
HARD_AT = 25
BANDS = {
    "easy": (Fraction("0.60"), Fraction("0.90")),
    "medium": (Fraction("0.30"), Fraction("0.60")),
    "hard": (Fraction("0.05"), Fraction("0.30")),
}
SPLITS = ("public", "holdout")


class RunError(Exception):
    pass


def score_range(tier, hard_max):
    return {"easy": (0, MEDIUM_AT - 1), "medium": (MEDIUM_AT, HARD_AT - 1), "hard": (HARD_AT, hard_max)}[tier]


def feature_prior(tier, score, hard_max):
    low, high = BANDS[tier]
    lo_s, hi_s = score_range(tier, hard_max)
    if not lo_s <= score <= hi_s:
        raise ValueError(f"difficulty score {score} is outside the {tier} range {lo_s} to {hi_s}")
    if hi_s == lo_s:
        return (low + high) / 2
    return high - Fraction(score - lo_s, hi_s - lo_s) * (high - low)


def predict(panel, prior):
    return (panel + prior) / 2


def in_band(tier, value):
    low, high = BANDS[tier]
    return low <= value <= high


def average_ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start
        while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
            end += 1
        for k in range(start, end + 1):
            ranks[order[k]] = (start + end) / 2 + 1
        start = end + 1
    return ranks


def spearman(x, y):
    if len(x) < 2:
        return None
    rx, ry = average_ranks(list(x)), average_ranks(list(y))
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / math.sqrt(sxx * syy)


def mae(x, y):
    return sum(abs(a - b) for a, b in zip(x, y)) / len(x) if x else None


def read_manifest(path):
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        if row["split"] not in SPLITS or row["tier"] not in BANDS:
            raise ValueError(f"{row['task_id']}: bad split {row['split']!r} or tier {row['tier']!r}")
        row["difficulty_score"] = int(row["difficulty_score"])
    return rows


def pass_rates(run_dir, model):
    """{task: Fraction(passes, rollouts)} for one model in a run folder."""
    run_dir = Path(run_dir)
    status = json.loads((run_dir / "status.json").read_text(encoding="utf-8"))
    counts = {}
    for key in sorted(status):
        m, task, rollout = key.split("/")
        if m != model:
            continue
        if status[key].get("state") != "done":
            raise RunError(f"{key}: state {status[key].get('state')!r} instead of done")
        d = run_dir / m / task / rollout
        if not (d / "done.json").is_file():
            raise RunError(f"{key}: no done.json")
        score = json.loads((d / "score.json").read_text(encoding="utf-8"))
        if score.get("task_id") != task:
            raise RunError(f"{key}: score.json names task {score.get('task_id')!r}")
        value = Fraction(score["fraction"]) if "fraction" in score else Fraction(str(score["score"]))
        passes, total = counts.get(task, (0, 0))
        counts[task] = (passes + (value == 1), total + 1)
    if not counts:
        raise RunError(f"{run_dir}: no rollout for {model}")
    return {task: Fraction(p, n) for task, (p, n) in counts.items()}


def build_rows(manifest, panel, actual, split):
    hard_max = max(r["difficulty_score"] for r in manifest if r["tier"] == "hard")
    out = []
    for row in manifest:
        if row["split"] != split:
            continue
        task = row["task_id"]
        if task not in panel or task not in actual:
            raise RunError(f"{task}: missing from the {'panel' if task not in panel else 'actual'} run")
        prior = feature_prior(row["tier"], row["difficulty_score"], hard_max)
        predicted = predict(panel[task], prior)
        out.append({"task_id": task, "tier": row["tier"], "score": row["difficulty_score"], "panel": panel[task],
                    "prior": prior, "predicted": predicted, "actual": actual[task],
                    "in_band": in_band(row["tier"], predicted)})
    return out


def split_stats(rows):
    pred = [float(r["predicted"]) for r in rows]
    act = [float(r["actual"]) for r in rows]
    return {"n": len(rows), "spearman": spearman(pred, act), "mae": mae(pred, act),
            "out": sum(not r["in_band"] for r in rows)}


def num(value):
    return "undefined" if value is None else f"{value:.3f}"


def edge(value):
    return f"{float(value):.2f}"


def render_md(public, stats, source):
    top = max(high for _, high in BANDS.values())
    above = sum(r["actual"] > top for r in public)
    lines = [
        "# Difficulty predictor calibration", "",
        f"`python3 -I evals/calibration.py` wrote this file and calibration.svg from {source}.",
        f"The predictor reads the {PANEL_MODEL} panel and the generator's difficulty score for each task.",
        f"It predicts {FRONTIER_MODEL} pass@1, and the full eval run supplies the actual value.", "",
        "## Method", "",
        "The feature prior maps each difficulty score linearly onto its tier band from plan section 6.",
        "The lowest score in a tier's range gets the band's top, and the highest score gets the band's bottom.",
        "The predicted value is the mean of the panel pass@1 and the feature prior, at equal weights.",
        "The script fits no weight to the actual results.",
        "The method was chosen after the full evals had run, so it isn't a blind forecast.", "",
        "![Predicted against actual pass@1 per public task](calibration.svg)", "",
        "## Per-task predictions, public split", "",
        f"| Task | Tier | Difficulty score | {PANEL_MODEL} panel pass@1 | Feature prior | Predicted | Band | "
        f"In band | {FRONTIER_MODEL} pass@1 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in public:
        low, high = BANDS[r["tier"]]
        lines.append(f"| {r['task_id']} | {r['tier']} | {r['score']} | {num(float(r['panel']))} | "
                     f"{num(float(r['prior']))} | {num(float(r['predicted']))} | {edge(low)} to {edge(high)} | "
                     f"{'yes' if r['in_band'] else 'no'} | {num(float(r['actual']))} |")
    lines += [
        "", "## Spearman and MAE per split", "",
        "The holdout row shows aggregates only, and the holdout task ids and scores stay private.",
        "The script prints undefined when a split has fewer than 2 tasks or constant ranks.", "",
        "| Split | Scored tasks | Spearman | MAE | Out of band |", "|---|---|---|---|---|",
    ]
    for split in SPLITS:
        s = stats[split]
        lines.append(f"| {split} | {s['n']} | {num(s['spearman'])} | {num(s['mae'])} | {s['out']} of {s['n']} |")
    lines += [
        "", "## Preflight check 6", "",
        f"{stats['public']['out']} of {stats['public']['n']} public predictions fall outside their tier band.",
        f"{FRONTIER_MODEL} scored pass@1 above {edge(top)} on {above} of {len(public)} public tasks.",
        f"No tier band reaches above {edge(top)}, so an exact predictor would put those tasks out of band.", "",
    ]
    return "\n".join(lines)


def render_svg(public):
    width, height = 560, 520
    left, right, top, bottom = 72, 24, 80, 64
    size = min(width - left - right, height - top - bottom)
    base = top + size
    out = chart.svg_open(width, height, "Predicted against actual pass@1 per public task")
    out.append(chart.text(left, 34, "Predicted against actual pass@1", size=20, font=chart.TITLE_FONT, weight=700))
    out.append(chart.text(left, 56, "One point per public task. The dashed line marks predicted = actual.", size=12))
    for k in range(5):
        v = k / 4
        x, y = left + v * size, base - v * size
        out.append(f'<line x1="{left}" y1="{y:g}" x2="{left + size}" y2="{y:g}" stroke="{chart.RULE}" stroke-width="1"/>')
        out.append(f'<line x1="{x:g}" y1="{top}" x2="{x:g}" y2="{base}" stroke="{chart.RULE}" stroke-width="1"/>')
        out.append(chart.text(left - 8, y + 4, f"{v:.2f}", size=11, anchor="end"))
        out.append(chart.text(x, base + 18, f"{v:.2f}", size=11, anchor="middle"))
    out.append(f'<line x1="{left}" y1="{base}" x2="{left + size}" y2="{top}" stroke="{chart.INK}" '
               f'stroke-width="1" stroke-dasharray="4 4"/>')
    for r in public:
        x = left + float(r["predicted"]) * size
        y = base - float(r["actual"]) * size
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6" fill="{chart.AMBER}" fill-opacity="0.45" '
                   f'stroke="{chart.AMBER}" stroke-width="1"><title>{r["task_id"]} {r["tier"]}: predicted '
                   f'{num(float(r["predicted"]))}, actual {num(float(r["actual"]))}</title></circle>')
    out.append(chart.text(left + size / 2, base + 40, "predicted pass@1", size=13, anchor="middle", weight=500))
    out.append(f'<text x="{left - 48}" y="{top + size / 2:g}" font-family="{chart.BODY_FONT}" font-size="13" '
               f'font-weight="500" fill="{chart.INK}" text-anchor="middle" '
               f'transform="rotate(-90 {left - 48} {top + size / 2:g})">{FRONTIER_MODEL} pass@1</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def rel(path):
    p = Path(path).resolve()
    return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.name


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, default=ROOT / "evals" / "task-manifest.csv")
    ap.add_argument("--panel", type=Path, default=ROOT / "evals" / "runs" / "g3-panel")
    ap.add_argument("--actual", type=Path, default=ROOT / "evals" / "runs" / "full")
    ap.add_argument("--holdout-panel", type=Path, required=True)
    ap.add_argument("--holdout-actual", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "evals" / "preflight")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    try:
        manifest = read_manifest(args.manifest)
        public = build_rows(manifest, pass_rates(args.panel, PANEL_MODEL),
                            pass_rates(args.actual, FRONTIER_MODEL), "public")
        holdout = build_rows(manifest, pass_rates(args.holdout_panel, PANEL_MODEL),
                             pass_rates(args.holdout_actual, FRONTIER_MODEL), "holdout")
        stats = {"public": split_stats(public), "holdout": split_stats(holdout)}
        source = f"{rel(args.manifest)}, {rel(args.panel)}, {rel(args.actual)} and the private holdout runs"
        files = {"calibration.md": render_md(public, stats, source), "calibration.svg": render_svg(public)}
    except (OSError, KeyError, ValueError, RunError) as exc:
        print(f"calibration: {exc}", file=sys.stderr)
        return 2
    if args.check:
        drift = [n for n, t in files.items()
                 if not (args.out / n).is_file() or (args.out / n).read_bytes() != t.encode("utf-8")]
        print(f"CHECK {'FAIL drift=' + ','.join(drift) if drift else 'PASS'} files={len(files)}")
        return 1 if drift else 0
    args.out.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (args.out / name).write_bytes(body.encode("utf-8"))
    for split in SPLITS:
        s = stats[split]
        print(f"{split}: n {s['n']}, spearman {num(s['spearman'])}, mae {num(s['mae'])}, out of band {s['out']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
