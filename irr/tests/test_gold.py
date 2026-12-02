"""Tests that gold.csv labels all 10 calibration notes and that score_trainee scores the trainee against it."""

import csv
from pathlib import Path

import score_trainee

CAL = Path(__file__).resolve().parents[1] / "calibration"
SOURCE = "rule-set gold, pending Joseph spot-check"


def gold_rows():
    with (CAL / "gold.csv").open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_gold_covers_every_output():
    notes = [row["note"] for row in gold_rows()]
    outputs = sorted(p.stem for p in (CAL / "outputs").glob("T*.md"))
    assert len(outputs) == 10
    assert sorted(notes) == outputs
    assert len(notes) == len(set(notes))


def test_gold_labels_are_binary_and_labeled_honestly():
    rows = gold_rows()
    assert len(rows) == 10
    for row in rows:
        for n in range(1, 6):
            assert row[f"c{n}"] in ("0", "1"), (row["note"], n)
        assert row["source"] == SOURCE


def test_gold_holds_both_classes_on_some_criterion():
    rows = gold_rows()
    zeros = sum(row[f"c{n}"] == "0" for row in rows for n in range(1, 6))
    assert 0 < zeros < 50


def test_score_trainee_runs_on_gold(capsys):
    code = score_trainee.main(["--gold", str(CAL / "gold.csv"), "--trainee", str(CAL / "trainee.csv")])
    lines = capsys.readouterr().out.splitlines()
    assert code == 0
    assert lines[0] == score_trainee.reference_line(CAL / "gold.csv")
    assert SOURCE in lines[0]
    assert sum(line.startswith(("c1 ", "c2 ", "c3 ", "c4 ", "c5 ")) for line in lines) == 5


def test_demo_log_matches_a_fresh_score(capsys):
    score_trainee.main(["--gold", str(CAL / "gold.csv"), "--trainee", str(CAL / "trainee.csv")])
    fresh = capsys.readouterr().out.splitlines()
    log = (CAL / "demo.log").read_text(encoding="utf-8").splitlines()
    start = log.index("exit 0") + 1
    assert log[start:] == fresh
