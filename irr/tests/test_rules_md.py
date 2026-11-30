"""Tests that taxonomy/RULES.md holds the 7 categories of plan section 9 and one precedence order."""

import re
from pathlib import Path

RULES = Path(__file__).resolve().parents[2] / "taxonomy" / "RULES.md"
NAMES = ["misread instruction", "wrong tool or bad tool call", "hallucinated data", "quit early or out of steps",
         "skipped cross-table reconciliation", "no error recovery", "wrong API action"]


def sections():
    parts = re.split(r"^## (.+)$", RULES.read_text(encoding="utf-8"), flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


def test_7_names_in_order():
    heads = [h for h in sections() if re.match(r"\d", h)]
    assert heads == [f"{i}. {n}" for i, n in enumerate(NAMES, 1)]


def test_one_rule_include_and_exclude_each():
    for i, name in enumerate(NAMES, 1):
        body = sections()[f"{i}. {name}"]
        parts = re.split(r"^### (.+)$", body, flags=re.M)
        assert parts[1::2] == ["Decision rule", "Include case", "Exclude case"], name
        assert all(p.strip() for p in parts[2::2]), name
        assert all(p.strip().startswith("SYNTHETIC. ") for p in parts[4::2]), name


def test_precedence_names_each_category_once():
    listed = re.findall(r"^\d+\. Category (\d), (.+)\.$", sections()["Precedence order"], flags=re.M)
    assert [int(n) for n, _ in listed] == [6, 2, 4, 3, 1, 5, 7]
    assert all(NAMES[int(n) - 1] == name for n, name in listed)


def test_no_eighth_category():
    text = RULES.read_text(encoding="utf-8")
    assert "`no match`" in text
    assert "isn't an eighth category" in text
