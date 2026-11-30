"""Tests that each trainer-guide example breaks exactly its lint.py rule and that its fix is clean."""

import json
from pathlib import Path

import pytest

pytest.importorskip("judgec_preflight.lint")

from judgec_preflight.lint import RULES, lint  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = json.loads((ROOT / "irr" / "calibration" / "guide_examples.json").read_text(encoding="utf-8"))
GUIDE = (ROOT / "docs" / "trainer-guide.md").read_text(encoding="utf-8")


def test_every_rule_has_an_example():
    assert sorted(e["rule"] for e in EXAMPLES) == sorted(RULES)


def test_bad_sets_raise_exactly_their_rule():
    for e in EXAMPLES:
        assert {v["rule"] for v in lint(e["bad"])} == {e["rule"]}, e["rule"]


def test_fixed_sets_are_clean():
    for e in EXAMPLES:
        assert lint(e["fixed"]) == [], e["rule"]


def test_examples_appear_in_guide():
    for e in EXAMPLES:
        for row in e["bad"] + e["fixed"]:
            assert json.dumps(row) in GUIDE, (e["rule"], row["id"])
