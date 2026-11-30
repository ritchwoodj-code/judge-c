"""Tests that intended.csv matches the authored notes and their deliberate flaws."""

import csv
import json
import re
from pathlib import Path

CAL = Path(__file__).resolve().parents[1] / "calibration"
QUOTE = re.compile(r'^quote: "([^"]+)" \S.*$')
OMITS = re.compile(r"^omits: (.+)$")


def rows():
    with (CAL / "intended.csv").open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_ten_rows_in_order():
    assert [r["note"] for r in rows()] == [f"T{i:02d}" for i in range(1, 11)]


def test_labels_are_binary():
    for r in rows():
        for n in range(1, 6):
            assert r[f"c{n}"] in ("0", "1"), (r["note"], n)


def test_every_zero_names_its_flaw():
    for r in rows():
        note = (CAL / "outputs" / f"{r['note']}.md").read_text(encoding="utf-8")
        facts = json.loads((CAL / "facts" / f"{r['note']}.json").read_text(encoding="utf-8"))
        for n in range(1, 6):
            flaw = r[f"c{n}_flaw"].strip()
            if r[f"c{n}"] == "1":
                assert flaw == "", (r["note"], n, "a met criterion carries no flaw text")
                continue
            assert flaw, (r["note"], n)
            quoted, omitted = QUOTE.match(flaw), OMITS.match(flaw)
            assert quoted or omitted, (r["note"], n, flaw)
            if quoted:
                assert quoted.group(1) in note, (r["note"], n, quoted.group(1))
            else:
                label = omitted.group(1)
                assert label in facts["conflicts"] + facts["cites"], (r["note"], n, label)
                assert label not in note, (r["note"], n, label)


def test_each_column_has_both_classes():
    for n in range(1, 6):
        assert {r[f"c{n}"] for r in rows()} == {"0", "1"}, n
