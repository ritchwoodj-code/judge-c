"""Tests for irr/compare.py on SYNTHETIC grade sets with hand-computed kappas.

Kappa = (po - pe) / (1 - pe). po is the share of notes where two raters agree. pe is the chance share:
P(x=1) * P(y=1) + P(x=0) * P(y=0). Each set has 4 notes. Columns c2 to c5 read 1-1-0-0 for every rater.
"""

import csv

import pytest

from conftest import load

compare = load("irr/compare.py", "irr_compare_under_test")
IDS = [f"SYNTHETIC-N{i:02d}" for i in range(1, 5)]


def write(path, c1, ids=IDS):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["note", "c1", "c2", "c3", "c4", "c5"])
        for note, v, rest in zip(ids, c1.split("-"), "1100"):
            w.writerow([note, v] + [rest] * 4)
    return path


def grade_set(tmp, label, j, a, b, ids=IDS):
    return ["--set", label] + [str(write(tmp / f"{label}-{r}.csv", v, ids)) for r, v in (("j", j), ("a", a), ("b", b))]


def run(capsys, argv):
    code = compare.main(argv)
    out = capsys.readouterr()
    return code, out.out.splitlines(), out.err


def two_sets(tmp):
    # v1: J 1-1-0-0, A 1-0-1-0, B 1-1-0-0. v2: J 1-1-0-0, A 1-1-0-0, B 1-1-0-1.
    return grade_set(tmp, "v1", "1-1-0-0", "1-0-1-0", "1-1-0-0") + grade_set(tmp, "v2", "1-1-0-0", "1-1-0-0", "1-1-0-1")


def test_rows_carry_each_set_and_the_change(tmp_path, capsys):
    code, lines, err = run(capsys, two_sets(tmp_path))
    assert (code, err) == (0, "")
    assert lines[0] == "SYNTHETIC grades: no rater gave them."
    assert "| Criterion | Pair | v1 | v2 | Change |" in lines
    # J vs A. v1: po = 2/4 = 0.5, pe = 0.5*0.5 + 0.5*0.5 = 0.5, kappa 0.0. v2: po = 1, pe = 0.5, kappa 1.0.
    # The change is 1.000 - 0.000 = +1.000.
    assert "| c1 names each conflict by ID | Rater J vs Judge A | 0.000 (2/4) | 1.000 (4/4) | +1.000 |" in lines
    # J vs B. v1 agrees on all 4, kappa 1.0. v2: po = 3/4 = 0.75, pe = 0.5*0.75 + 0.5*0.25 = 0.5.
    # kappa = 0.25 / 0.5 = 0.5. The change is 0.500 - 1.000 = -0.500.
    assert "| c1 names each conflict by ID | Rater J vs Judge B | 1.000 (4/4) | 0.500 (3/4) | -0.500 |" in lines
    # A vs B. v1: po = 0.5, pe = 0.5, kappa 0.0. v2 matches J vs B, kappa 0.5. The change is +0.500.
    assert "| c1 names each conflict by ID | Judge A vs Judge B | 0.000 (2/4) | 0.500 (3/4) | +0.500 |" in lines
    assert "| c2 cites the table or row evidence | Rater J vs Judge A | 1.000 (4/4) | 1.000 (4/4) | +0.000 |" in lines
    assert sum(x.startswith("| c") for x in lines) == 15


def test_closed_and_new_splits_by_note_and_criterion(tmp_path, capsys):
    _code, lines, _err = run(capsys, two_sets(tmp_path))
    closed = lines[lines.index("## Closed splits") + 1:lines.index("## New splits")]
    new = lines[lines.index("## New splits") + 1:]
    assert [x for x in closed if x] == [
        "- SYNTHETIC-N02 c1: v1 Rater J 1, Judge A 0, Judge B 1; v2 Rater J 1, Judge A 1, Judge B 1",
        "- SYNTHETIC-N03 c1: v1 Rater J 0, Judge A 1, Judge B 0; v2 Rater J 0, Judge A 0, Judge B 0"]
    assert [x for x in new if x] == [
        "- SYNTHETIC-N04 c1: v1 Rater J 0, Judge A 0, Judge B 0; v2 Rater J 0, Judge A 0, Judge B 1"]


def test_undefined_kappa_has_no_change(tmp_path, capsys):
    # v2's Judge A gives 1 on every note, so its kappa is undefined and the change has no value.
    argv = grade_set(tmp_path, "v1", "1-1-0-0", "1-1-0-0", "1-1-0-0") + grade_set(tmp_path, "v2", "1-1-0-0",
                                                                                  "1-1-1-1", "1-1-0-0")
    _code, lines, _err = run(capsys, argv)
    assert "| c1 names each conflict by ID | Rater J vs Judge A | 1.000 (4/4) | undefined (2/4) | n/a |" in lines
    closed = lines[lines.index("## Closed splits") + 1:lines.index("## New splits")]
    assert [x for x in closed if x] == ["none"]


def test_differing_note_sets_are_refused(tmp_path, capsys):
    other = IDS[:3] + ["SYNTHETIC-N09"]
    argv = grade_set(tmp_path, "v1", "1-1-0-0", "1-0-1-0", "1-1-0-0") + grade_set(
        tmp_path, "v2", "1-1-0-0", "1-1-0-0", "1-1-0-1", ids=other)
    code, lines, err = run(capsys, argv)
    assert (code, lines) == (2, [])
    assert "note sets differ" in err and len(err.splitlines()) == 1


@pytest.mark.parametrize("which", ["one set", "same label"])
def test_needs_two_sets_with_distinct_labels(tmp_path, capsys, which):
    first = grade_set(tmp_path, "v1", "1-1-0-0", "1-0-1-0", "1-1-0-0")
    argv = first if which == "one set" else first + ["--set", "v1"] + first[2:]
    code, lines, err = run(capsys, argv)
    assert (code, lines) == (2, []) and err.startswith("error: ")
