"""Compute Cohen's kappa per criterion for the 3 rater pairs: Joseph, Judge A and Judge B.

    python irr/kappa.py --joseph <csv> --judge-a <csv> --judge-b <csv>

Each grade file has a note column plus c1 to c5, each 0 or 1. The script ignores other columns. Kappa prints as
undefined when a rater used one label only, since a rater who never varies gives kappa nothing to measure. The
script lists every note and criterion where the raters split. It writes no file.

Exit 0 on a scored run. Exit 2 on bad input, with one line on stderr.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from criteria import CRITERIA

SYNTHETIC = "SYNTHETIC-"
csv.field_size_limit(10_000_000)


class GradeError(ValueError):
    pass


def read_grades(path: Path) -> dict[str, dict[int, int]]:
    out: dict[str, dict[int, int]] = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        head = list(reader.fieldnames or [])
        for column in ["note"] + [f"c{k}" for k in CRITERIA]:
            if head.count(column) != 1:
                raise GradeError(f"{path.name}: needs the column {column} exactly once")
        for row in reader:
            note = (row["note"] or "").strip()
            if not note or None in row:
                raise GradeError(f"{path.name}: line {reader.line_num} has no note id or too many cells")
            if note in out:
                raise GradeError(f"{path.name}: {note} appears twice")
            grades = {k: (row[f"c{k}"] or "").strip() for k in CRITERIA}
            for k, value in grades.items():
                if value not in ("0", "1"):
                    raise GradeError(f"{path.name}: {note} c{k} is {value!r}, not 0 or 1")
            out[note] = {k: int(v) for k, v in grades.items()}
    if not out:
        raise GradeError(f"{path.name}: holds no grades")
    return out


def load(files: dict[str, Path]) -> dict[str, dict[str, dict[int, int]]]:
    if len({p.resolve() for p in files.values()}) < len(files):
        raise GradeError("two raters name the same file")
    grades = {rater: read_grades(path) for rater, path in files.items()}
    first = next(iter(grades.values()))
    for rater, notes in grades.items():
        if set(notes) != set(first):
            raise GradeError(f"note sets differ: {rater} and {next(iter(grades))} differ on {sorted(set(notes) ^ set(first))}")
    if len({note.startswith(SYNTHETIC) for note in first}) > 1:
        raise GradeError("the files mix SYNTHETIC and real note ids")
    return grades


def kappa(a: list[int], b: list[int], score) -> str:
    # sklearn returns 0.0 when one rater used one label, so this check comes first.
    if len(set(a)) < 2 or len(set(b)) < 2:
        return "undefined"
    # Adding 0.0 after rounding turns -0.0 into 0.0.
    return f"{round(float(score(a, b)), 3) + 0.0:.3f}"


def report(grades, score) -> list[str]:
    notes = sorted(next(iter(grades.values())))
    n = len(notes)
    lines = ["SYNTHETIC grades: no rater gave them."] if notes[0].startswith(SYNTHETIC) else []
    for k, text in CRITERIA.items():
        for x, y in itertools.combinations(grades, 2):
            a = [grades[x][note][k] for note in notes]
            b = [grades[y][note][k] for note in notes]
            agree = sum(i == j for i, j in zip(a, b))
            lines.append(f"c{k} {text} | {x} vs {y}: kappa {kappa(a, b, score)}, n {n}, agree {agree}/{n} ({agree / n:.3f})")
    splits = [(note, k) for note in notes for k in CRITERIA if len({g[note][k] for g in grades.values()}) > 1]
    lines.append(f"DISAGREEMENTS {len(splits) or 'none'}")
    for note, k in splits:
        lines.append(f"DISAGREEMENT {note} c{k} " + ", ".join(f"{rater} {g[note][k]}" for rater, g in grades.items()))
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("--joseph", "--judge-a", "--judge-b"):
        ap.add_argument(flag, required=True, type=Path)
    args = ap.parse_args(argv)
    try:
        from sklearn.metrics import cohen_kappa_score
    except ImportError as exc:
        print(f"error: sklearn can't import, so no kappa was computed: {exc}", file=sys.stderr)
        return 2
    try:
        grades = load({"Joseph": args.joseph, "Judge A": args.judge_a, "Judge B": args.judge_b})
    except (GradeError, OSError, UnicodeDecodeError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("\n".join(report(grades, cohen_kappa_score)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
