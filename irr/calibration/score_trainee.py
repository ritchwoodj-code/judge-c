"""Score a trainee's label CSV against a reference CSV with Cohen's kappa per criterion.

Both files have a note column plus c1 to c5, each 0 or 1. 1 means the note meets the criterion. Extra
columns, such as the cN_flaw text in intended.csv, are ignored. Kappa prints as undefined when either
column holds a single class, since kappa then has a zero or undefined denominator.

    python irr/calibration/score_trainee.py --gold irr/calibration/intended.csv --trainee irr/calibration/trainee.csv

Exit 0 on a scored run. Exit 2 on a bad file: a value other than 0 or 1, or different note sets.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

CRITERIA = {
    1: "names each conflict by ID",
    2: "cites the table or row evidence",
    3: "states the required action",
    4: "makes no claim the data doesn't support",
    5: "is addressed to the correct party",
}


class LabelError(ValueError):
    pass


def read_labels(path: Path) -> dict[str, dict[int, int]]:
    out: dict[str, dict[int, int]] = {}
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            note = (row.get("note") or "").strip()
            labels = {}
            for n in CRITERIA:
                value = (row.get(f"c{n}") or "").strip()
                if value not in ("0", "1"):
                    raise LabelError(f"{path.name}: {note} c{n} is {value!r}, not 0 or 1")
                labels[n] = int(value)
            out[note] = labels
    return out


def reference_line(gold: Path) -> str:
    if gold.name == "intended.csv":
        return "REFERENCE intended.csv: authored labels stand in as gold until Joseph's gold.csv exists."
    if gold.name == "gold.csv":
        return "REFERENCE gold.csv: rule-set gold, pending Joseph spot-check. Joseph's rule set applied note by note."
    return f"REFERENCE gold {gold.name}: human labels."


def kappa(gold: list[int], trainee: list[int]) -> str:
    if len(set(gold)) < 2 or len(set(trainee)) < 2:
        return "undefined"
    from sklearn.metrics import cohen_kappa_score

    return f"{cohen_kappa_score(gold, trainee):.3f}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gold", required=True, type=Path)
    ap.add_argument("--trainee", required=True, type=Path)
    args = ap.parse_args(argv)
    try:
        gold = read_labels(args.gold)
        trainee = read_labels(args.trainee)
    except LabelError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if set(gold) != set(trainee):
        only_gold = sorted(set(gold) - set(trainee))
        only_trainee = sorted(set(trainee) - set(gold))
        print(f"error: note sets differ: only in gold {only_gold}, only in trainee {only_trainee}", file=sys.stderr)
        return 2
    notes = sorted(gold)
    print(reference_line(args.gold))
    missed = []
    for n, label in CRITERIA.items():
        g = [gold[note][n] for note in notes]
        t = [trainee[note][n] for note in notes]
        agree = sum(a == b for a, b in zip(g, t))
        print(f"c{n} {label}: kappa {kappa(g, t)}, agree {agree}/{len(notes)}")
        missed += [(note, n) for note in notes if gold[note][n] != trainee[note][n]]
    if not missed:
        print("MISSED none")
        return 0
    print("MISSED")
    for note, n in sorted(missed):
        print(f"{note} c{n} gold {gold[note][n]} trainee {trainee[note][n]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
