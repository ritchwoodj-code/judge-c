"""labels.csv must label exactly the failures that sample.py lists, each with one RULES.md category."""

import csv
import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
LABELS = REPO / "taxonomy" / "labels.csv"
RULES = REPO / "taxonomy" / "RULES.md"
STATUS = "rule-set judge, pending Joseph spot-check"


def categories() -> set[str]:
    heads = re.findall(r"^## ([1-7]\. .+)$", RULES.read_text(encoding="utf-8"), re.MULTILINE)
    assert len(heads) == 7
    return set(heads) | {"no match"}


def labels() -> list[dict]:
    with LABELS.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


# survey() reads each rollout's audit.txt, a private run artifact the public tree never ships (.gitignore).
NEEDS_AUDITS = pytest.mark.skipif(
    not any((Path(__file__).resolve().parents[2] / "evals" / "runs" / "full").rglob("audit.txt")),
    reason="the rollout audit.txt files are private; labels.csv was drawn where they exist")


def survey() -> tuple[list[str], list[str]]:
    """The failure keys and the drawn keys, from sample.py's own survey() and draw()."""
    spec = importlib.util.spec_from_file_location("taxonomy_sample", REPO / "taxonomy" / "sample.py")
    sample = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sample)
    failures, *_counts = sample.survey(REPO / "evals" / "runs" / "full", sample.public_tasks(sample.MANIFEST))
    return [k for k, _s in failures], [k for k, _s in sample.draw(failures)]


@NEEDS_AUDITS
def test_labels_cover_exactly_the_failures():
    failures, _drawn = survey()
    ids = [row["failure_id"] for row in labels()]
    assert len(failures) == 31
    assert sorted(ids) == sorted(failures)
    assert len(set(ids)) == len(ids)


def test_every_label_is_one_valid_category():
    valid = categories()
    for row in labels():
        assert row["category"] in valid, row["failure_id"]
        model, task, _rollout = row["failure_id"].split("/")
        assert row["model"] == model and row["template"] == task[:3]
        assert row["evidence_ref"].strip()
        assert row["label_status"] == STATUS


def test_evidence_refs_point_at_public_files():
    for row in labels():
        for ref in row["evidence_ref"].split("; "):
            path = ref.split(":")[0]
            assert (REPO / path).is_file(), ref


@NEEDS_AUDITS
def test_spot_check_lists_the_seeded_draw():
    _failures, drawn = survey()
    sheet = (REPO / "taxonomy" / "spot-check.md").read_text(encoding="utf-8")
    assert len(drawn) == 7
    for key in drawn:
        assert f"| {key} |" in sheet
