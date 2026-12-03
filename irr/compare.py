"""Compare the kappa tables of two or more grade sets, such as rubric v1 and rubric v2, as one Markdown table.

    python irr/compare.py --set v1 irr/grades/rater-j.json irr/grades/rater-a.json irr/grades/rater-b.json \
        --set v2 irr/grades/rater-j-v2.json irr/grades/rater-a-v2.json irr/grades/rater-b-v2.json

Each --set takes a label and 3 grade files in the order rater J, Judge A, Judge B, in any shape irr/kappa.py
reads. The table has one row per criterion and rater pair, one column per set with the kappa and the agreement
count, and a change column with the last set's kappa minus the first set's. The change reads n/a when either
kappa is undefined. Below the table, the script lists the closed splits, where the raters split in the first set
and agreed in the last, and the new splits, where they agreed in the first set and split in the last. Every set
must grade the same notes. The script writes no file.

Exit 0 on a compared run. Exit 2 on bad input, with one line on stderr.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from criteria import CRITERIA
from kappa import SYNTHETIC, GradeError, load, pair_stats

RATERS = ("Rater J", "Judge A", "Judge B")


def change(first: str, last: str) -> str:
    if "undefined" in (first, last):
        return "n/a"
    # Adding 0.0 after rounding turns -0.000 into +0.000.
    return f"{round(float(last) - float(first), 3) + 0.0:+.3f}"


def split_line(note: str, k: int, labels: list[str], sets: dict) -> str:
    parts = [f"{label} " + ", ".join(f"{r} {sets[label][r][note][k]}" for r in RATERS) for label in labels]
    return f"- {note} c{k}: " + "; ".join(parts)


def compare(sets: dict, score) -> list[str]:
    labels = list(sets)
    first_notes = set(next(iter(sets[labels[0]].values())))
    for label in labels[1:]:
        notes = set(next(iter(sets[label].values())))
        if notes != first_notes:
            raise GradeError(f"note sets differ: {labels[0]} and {label} differ on {sorted(notes ^ first_notes)}")
    notes = sorted(first_notes)
    stats = {label: pair_stats(grades, score) for label, grades in sets.items()}
    lines = ["SYNTHETIC grades: no rater gave them.", ""] if notes[0].startswith(SYNTHETIC) else []
    lines += ["| Criterion | Pair | " + " | ".join(labels) + " | Change |", "|---|---|" + "---|" * len(labels) + "---|"]
    for key in stats[labels[0]]:
        k, x, y = key
        cells = [f"{stats[label][key][0]} ({stats[label][key][1]}/{stats[label][key][2]})" for label in labels]
        delta = change(stats[labels[0]][key][0], stats[labels[-1]][key][0])
        lines.append(f"| c{k} {CRITERIA[k]} | {x} vs {y} | " + " | ".join(cells) + f" | {delta} |")

    def split(label, note, k):
        return len({sets[label][r][note][k] for r in RATERS}) > 1

    first, last = labels[0], labels[-1]
    closed = [(n, k) for n in notes for k in CRITERIA if split(first, n, k) and not split(last, n, k)]
    new = [(n, k) for n in notes for k in CRITERIA if not split(first, n, k) and split(last, n, k)]
    for head, found in (("## Closed splits", closed), ("## New splits", new)):
        lines += ["", head, ""]
        lines += [split_line(n, k, labels, sets) for n, k in found] or ["none"]
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", action="append", nargs=4, metavar=("LABEL", "J", "A", "B"), default=[], dest="sets")
    args = ap.parse_args(argv)
    try:
        from sklearn.metrics import cohen_kappa_score
    except ImportError as exc:
        print(f"error: sklearn can't import, so no kappa was computed: {exc}", file=sys.stderr)
        return 2
    try:
        if len(args.sets) < 2:
            raise GradeError("compare needs at least 2 --set groups")
        labels = [s[0] for s in args.sets]
        if len(set(labels)) < len(labels):
            raise GradeError("two --set groups share a label")
        sets = {s[0]: load(dict(zip(RATERS, map(Path, s[1:])))) for s in args.sets}
        lines = compare(sets, cohen_kappa_score)
    except (GradeError, OSError, UnicodeDecodeError, csv.Error, json.JSONDecodeError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
