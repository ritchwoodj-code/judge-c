"""Tests that gold.csv labels all 10 calibration notes and that score_trainee scores the trainee against it."""

import csv
from pathlib import Path

import score_trainee

CAL = Path(__file__).resolve().parents[1] / "calibration"
SOURCE = "rule-set gold, spot-checked by Joseph"
# The blind second check on 2 Dec 2026 corrected T08 c4 after Joseph's spot-check (gold-basis.md).
C2 = "; c2 corrected by review against C2.2; Joseph agreed with the correction"
# A review on 2 Dec 2026 found 4 c2 calls that C2.2 and rater J's practice both give a 0 (gold-basis.md).
# Joseph agreed with all 5 corrections on 2 Dec 2026 at 16:23 PST.
CORRECTED = {"T02": SOURCE + C2, "T05": SOURCE + C2, "T06": SOURCE + C2,
             "T08": SOURCE + "; c4 and c2 corrected by the blind second check and review; Joseph agreed with the correction"}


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
        assert row["source"] == CORRECTED.get(row["note"], SOURCE), row["note"]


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


def test_judge_a_demo_log_matches_a_fresh_score(capsys):
    score_trainee.main(["--gold", str(CAL / "gold.csv"), "--trainee", str(CAL / "judge-a.csv")])
    fresh = capsys.readouterr().out.splitlines()
    log = (CAL / "demo-judge-a.log").read_text(encoding="utf-8").splitlines()
    start = log.index("exit 0") + 1
    assert log[start:] == fresh


def test_judge_a_csv_matches_its_grade_file():
    import json
    grades = json.loads((CAL / "judge-a.json").read_text(encoding="utf-8"))["grades"]
    with (CAL / "judge-a.csv").open(encoding="utf-8", newline="") as fh:
        rows = {r["note"]: r for r in csv.DictReader(fh)}
    assert len(grades) == len(rows) == 10
    for g in grades:
        for n in range(1, 6):
            assert rows[g["note"]][f"c{n}"] == str(g[f"c{n}"]["value"]), (g["note"], n)
