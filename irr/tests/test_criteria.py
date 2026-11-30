"""irr/criteria.py holds the 5 criteria strings, so the irr tools run without judgec_preflight."""

import importlib.util
import re
from pathlib import Path

import pytest

IRR = Path(__file__).resolve().parents[1]


def load_criteria():
    spec = importlib.util.spec_from_file_location("irr_criteria", IRR / "criteria.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CRITERIA


def test_criteria_holds_five_numbered_strings():
    criteria = load_criteria()
    assert sorted(criteria) == [1, 2, 3, 4, 5]
    assert all(isinstance(text, str) and text for text in criteria.values())


@pytest.mark.parametrize("script", ["kappa.py", "sample.py"])
def test_tools_import_the_local_criteria_not_judgec_preflight(script):
    source = (IRR / script).read_text(encoding="utf-8")
    assert "judgec_preflight" not in source
    assert re.search(r"^from criteria import CRITERIA$", source, re.M)


def test_criteria_equal_the_preflight_rubric():
    rubric = pytest.importorskip("judgec_preflight.rubric")
    assert load_criteria() == rubric.CRITERIA
