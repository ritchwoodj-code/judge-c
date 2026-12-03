"""Measure how often a judge changes its own call when the same input is graded twice.

    python irr/retest.py --pair "Judge A" irr/grades/rater-a.json irr/grades/rater-a-retest.json \
        --pair "Judge B" irr/grades/rater-b.json irr/grades/rater-b-retest.json

Each --pair names a judge and two grade files from identical runs. The script prints Cohen's kappa and the agreed
note count per criterion, so a before/after change can be read against the judge's own run-to-run noise.
It writes no file. Exit 0 on a scored run. Exit 2 on bad input, with one line on stderr.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kappa import GradeError, load, pair_stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pair", nargs=3, action="append", required=True, metavar=("LABEL", "RUN1", "RUN2"))
    args = ap.parse_args(argv)
    from sklearn.metrics import cohen_kappa_score
    lines = []
    try:
        for label, first, second in args.pair:
            grades = load({"run 1": Path(first), "run 2": Path(second)})
            for (k, _, _), (kap, agree, n) in pair_stats(grades, cohen_kappa_score).items():
                lines.append(f"c{k} {label} test-retest: kappa {kap}, n {n}, agree {agree}/{n}")
    except (GradeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
