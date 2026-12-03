"""Checks on rater J's 40 grades: shape, rule ids and the honest label."""

import csv
import json
import re
from pathlib import Path

IRR = Path(__file__).resolve().parents[1]
GRADES = IRR / "grades" / "rater-j.json"
RULES = IRR / "rules" / "joseph-rule-set.md"


def grades():
    return json.loads(GRADES.read_text(encoding="utf-8"))


def sheet_ids():
    with (IRR / "sample" / "sheet.csv").open(encoding="utf-8-sig", newline="") as fh:
        return [r["note"] for r in csv.DictReader(fh)]


def test_one_entry_per_sampled_note():
    assert [g["note"] for g in grades()["grades"]] == sheet_ids()


def test_every_call_is_binary_with_a_rule_and_a_reason():
    for g in grades()["grades"]:
        for k in range(1, 6):
            call = g[f"c{k}"]
            assert call["value"] in (0, 1), (g["note"], k)
            assert call["reason"].strip() and "\n" not in call["reason"], (g["note"], k)
            assert call["rule"], (g["note"], k)


def test_every_rule_id_exists_in_the_rule_set():
    defined = set(re.findall(r"^(G\d+(?=\. )|C\d\.\d+(?= ))", RULES.read_text(encoding="utf-8"), flags=re.M))
    used = {r for g in grades()["grades"] for k in range(1, 6) for r in g[f"c{k}"]["rule"].split("+")}
    assert used and used <= defined, sorted(used - defined)


def test_each_criterion_cites_its_own_rules():
    for g in grades()["grades"]:
        for k in range(1, 6):
            own = [r for r in g[f"c{k}"]["rule"].split("+") if r.startswith("C")]
            assert own and all(r.startswith(f"C{k}.") for r in own), (g["note"], k)


def test_every_zero_quotes_or_points_at_its_evidence():
    for g in grades()["grades"]:
        for k in range(1, 6):
            call = g[f"c{k}"]
            if call["value"] == 0:
                assert "G5" in call["rule"].split("+") or k == 5, (g["note"], k)


def test_label_is_the_rule_set_not_joseph():
    label = grades()["label"]
    # Joseph agreed with all 50 calls on irr/grades/joseph-spotcheck.md on 2 Dec 2026, so the label says spot-checked.
    assert label == "graded with Joseph's rule set, spot-checked by Joseph"
    for doc in ("irr/README.md", "irr/rules/joseph-rule-set.md"):
        body = (GRADES.parents[2] / doc).read_text(encoding="utf-8")
        assert "spot check pending" not in body, doc
        assert label in body, doc
    sheet = (GRADES.parent / "joseph-spotcheck.md").read_text(encoding="utf-8")
    assert "agree / change to:" not in sheet
    assert sheet.count("| agree (Joseph, 2 Dec 2026 14:45 PST) |") == 50
    text = GRADES.read_text(encoding="utf-8").lower()
    assert "joseph graded" not in text
    assert grades()["rater"] == "J"
