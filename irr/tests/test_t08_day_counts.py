"""Tests that t08-day-counts.csv backs the gold T08 c4 call with arithmetic a reader can redo.

The CSV holds the packet rows the T08 note was written from (the generator as of 18 Nov 2026). Each test
recomputes a column from the others, so a hand edit to any one value fails here.
"""

import csv
import datetime as dt
from pathlib import Path

from conftest import load

CAL = Path(__file__).resolve().parents[1] / "calibration"
day_counts = load("irr/calibration/t08_day_counts.py", "t08_day_counts")


def rows():
    with (CAL / "t08-day-counts.csv").open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_csv_lists_every_submittal_in_the_note_with_the_notes_claim():
    claims = day_counts.note_claims((CAL / "outputs" / "T08.md").read_text(encoding="utf-8"))
    assert len(claims) == 14
    assert {int(r["submittal_log_id"]): int(r["note_days_overdue"]) for r in rows()} == claims


def test_due_date_and_day_count_follow_from_the_rows():
    for r in rows():
        due = dt.date.fromisoformat(r["submitted_date"]) + dt.timedelta(days=int(r["review_days"]))
        assert r["due_date"] == due.isoformat(), r["submittal_log_id"]
        days = (dt.date.fromisoformat(r["as_of"]) - due).days
        assert int(r["true_days_overdue"]) == days, r["submittal_log_id"]
        assert days > 0, r["submittal_log_id"]
        assert r["number"] == f"{r['spec_section']}-{int(r['submittal_log_id']):03d}", r["submittal_log_id"]


def test_submittal_8_is_4_days_overdue_and_the_note_says_18():
    row = next(r for r in rows() if r["submittal_log_id"] == "8")
    assert (row["due_date"], row["as_of"]) == ("2026-05-01", "2026-05-05")
    assert (row["true_days_overdue"], row["note_days_overdue"]) == ("4", "18")


def test_gold_t08_c4_is_0_because_the_note_states_wrong_day_counts():
    wrong = [r["submittal_log_id"] for r in rows() if r["true_days_overdue"] != r["note_days_overdue"]]
    assert len(wrong) == 13
    with (CAL / "gold.csv").open(encoding="utf-8", newline="") as fh:
        t08 = next(r for r in csv.DictReader(fh) if r["note"] == "T08")
    assert t08["c4"] == "0"


def test_each_wrong_count_equals_its_governing_spec_reqs_id_except_line_8():
    # gold-basis.md: the author wrote truth.json's spec_reqs ids as day counts. Line 8 says 18, not 8.
    for r in rows():
        if r["submittal_log_id"] != "8":
            assert r["note_days_overdue"] == r["spec_reqs_id"], r["submittal_log_id"]
    sections = {}
    for r in rows():
        assert sections.setdefault(r["spec_section"], (r["spec_reqs_id"], r["review_days"])) ==             (r["spec_reqs_id"], r["review_days"]), r["spec_section"]
