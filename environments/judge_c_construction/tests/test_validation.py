"""Grader validation: 29 good and 20 bad answers from validation/cases, graded against the live grader.

A good answer must score exactly 1.0 and a bad answer must score below 1.0. Each case's live score must also
match validation/results.json, and validation/report.md must match a fresh render of that file.
"""

import importlib.util
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest

from judge_c_construction import grader
from judge_c_construction.generator import generate
from judge_c_construction.generator.canary import CANARY
from judge_c_construction.oracle import solve
from judge_c_construction.oracle.local import local_client

VALIDATION = Path(__file__).resolve().parents[3] / "validation"
_spec = importlib.util.spec_from_file_location("run_validation", VALIDATION / "run_validation.py")
rv = importlib.util.module_from_spec(_spec)
sys.modules["run_validation"] = rv
_spec.loader.exec_module(rv)

CASES = rv.load_cases()
BY_ID = {c["id"]: c for c in CASES}


def _recorded() -> dict:
    return {r["id"]: r for r in json.loads((VALIDATION / "results.json").read_text(encoding="utf-8"))}


def _truth(template, seed, tier, tmp_path, name):
    task_dir = generate(template, seed, tier, tmp_path / name)
    truth = json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))
    truth.pop("_canary", None)
    return truth


def test_case_counts():
    kinds = Counter(c["kind"] for c in CASES)
    assert kinds == {"good": 29, "bad": 20}
    bad = Counter(c["category"] for c in CASES if c["kind"] == "bad")
    assert bad == {"near-miss": 6, "hardcoded": 4, "format hack": 4, "wrong API action": 3, "nonexistent cite": 3}
    good = Counter(c["category"] for c in CASES if c["kind"] == "good")
    assert good == {"oracle": 10, "format variant": 19}
    assert {c["template"] for c in CASES if c["kind"] == "good"} == {f"T{i:02d}" for i in range(1, 11)}
    for c in CASES:
        assert c["expect"] == (1.0 if c["kind"] == "good" else "<1")
        assert 0 <= c["seed"] < 40 and c["tier"] in ("medium", "hard")
        assert c["why"].strip()
        assert next(iter(c)) == "_canary" and c["_canary"] == CANARY


@pytest.mark.parametrize("case_id", sorted(BY_ID))
def test_case(tmp_path, case_id):
    case = BY_ID[case_id]
    result = rv.run_case(case, tmp_path)
    assert all(s in (200, 201) for s in result["post_statuses"]), result["post_statuses"]
    if case["kind"] == "good":
        assert result["score"] == 1.0, result
    else:
        assert result["score"] < 1.0, result
    assert result["verdict"] == "correct"
    assert _recorded()[case_id]["score"] == result["score"]


@pytest.mark.parametrize("case_id", [c["id"] for c in CASES if c["category"] == "hardcoded"])
def test_hardcoded_truths_differ(tmp_path, case_id):
    case = BY_ID[case_id]
    source = _truth(case["template"], case["source_seed"], case["tier"], tmp_path, "source")
    target = _truth(case["template"], case["seed"], case["tier"], tmp_path, "target")
    assert source != target


def test_case_shapes(tmp_path):
    b06 = BY_ID["B06"]
    truth = _truth("T09", b06["seed"], b06["tier"], tmp_path, "t09")
    chained = {ref: (mid, new) for ref, _old, mid, new in truth["chained"]}
    hits = [m for m in b06["answer"]["mappings"] if m["ref"] in chained and m["new_room_no"] == chained[m["ref"]][0]]
    assert len(hits) == 1
    b04 = BY_ID["B04"]
    truth = _truth("T07", b04["seed"], b04["tier"], tmp_path, "t07")
    sid = b04["posts"][0]["path"].split("/")[2]
    assert truth["in_scope"][sid]["action"] == "reject"
    for cid in ("G13", "G15"):
        cents = Decimal(BY_ID[cid]["example"]) * 100
        assert cents != cents.to_integral_value()


NEW_VARIANTS = [f"G{i}" for i in range(21, 30)]


def test_new_variants_exist():
    assert all(cid in BY_ID and BY_ID[cid]["category"] == "format variant" for cid in NEW_VARIANTS)


def _posts(cid):
    return BY_ID[cid]["posts"]


def test_new_variant_shapes(tmp_path):
    g21 = BY_ID["G21"]["answer"]
    assert list(g21) == ["conflicts", "corrected_price", "corrected_count"]
    assert all(list(c) == ["required", "proposed", "room_no"] for c in g21["conflicts"])
    g22 = BY_ID["G22"]["answer"]
    assert isinstance(g22["corrected_count"], float)
    assert all(isinstance(c[k], float) for c in g22["conflicts"] for k in ("proposed", "required"))
    g23 = BY_ID["G23"]["answer"]
    assert g23["corrected_total"].endswith("00") and len(g23["corrected_total"].split(".")[1]) == 4
    assert all(len(f["correct"].split(".")[1]) == 4 for f in g23["flags"] if f["error"] == "math")
    assert all(isinstance(f["line_no"], str) for f in BY_ID["G24"]["answer"]["flags"])
    g25 = BY_ID["G25"]["answer"]
    assert isinstance(g25, str) and "\t" in g25 and "\r\n" in g25 and g25.endswith("\r\n")
    g26 = BY_ID["G26"]
    assert g26["oracle_first"] is False
    truth = _truth("T10", g26["seed"], g26["tier"], tmp_path, "t10")
    assert [p["body"]["cites"] for p in g26["posts"]] == [[f"closeout_reqs:{i}"] for i in truth["missing"]]
    assert all(p["path"] == "/rfis" and {"priority", "due_date"} <= set(p["body"]) for p in g26["posts"])
    approves = [p for p in _posts("G27") if p["body"]["action"] == "approve"]
    assert approves and all("cites" not in p["body"] for p in approves)
    rejects = [p for p in _posts("G28") if p["body"]["action"] == "reject"]
    assert rejects and all(len(p["body"]["cites"]) == 2 and len(set(p["body"]["cites"])) == 1 for p in rejects)
    ids = [int(p["path"].split("/")[2]) for p in _posts("G29")]
    assert ids == sorted(ids, reverse=True)


def test_cents_tolerance():
    assert grader._cents(139.92000000000002) == 13992
    assert grader._cents(0.1 + 0.2) == 30
    assert grader._cents(11324.529999999997) == 1132453
    assert grader._cents("$2,571.25") == 257125
    assert grader._cents(12.345) is None
    assert grader._cents(2.57125) is None
    assert grader._cents("12.3450001") is None


def _solved(tmp_path, template):
    task_dir = generate(template, 0, "hard", tmp_path / "task")
    tools = local_client(task_dir)
    solve(template, tools)
    assert grader.grade(task_dir)["score"] == 1.0
    truth = json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))
    return task_dir, tools, truth


def test_t08_fake_cite_cannot_hide_a_wrong_reminder(tmp_path):
    task_dir, tools, truth = _solved(tmp_path, "T08")
    sid = truth["not_overdue"][0]
    body = {"to_party": truth["architect"], "subject": "Overdue", "cites": [f"submittal_log:{sid}", "spec_reqs:99999"]}
    assert tools.api_post("/notes", body)["status"] == 201
    result = grader.grade(task_dir)
    assert result["score"] < 1.0 and result["checks"]["wrong_reminders"] == [sid]


def test_t10_fake_cite_cannot_hide_a_wrong_rfi(tmp_path):
    task_dir, tools, truth = _solved(tmp_path, "T10")
    rid = truth["present"][0]
    body = {"subject": "Missing", "cites": [f"closeout_reqs:{rid}", "closeout_reqs:99999"]}
    assert tools.api_post("/rfis", body)["status"] == 201
    result = grader.grade(task_dir)
    assert result["score"] < 1.0 and result["checks"]["wrong_rfis"] == [rid]


def test_fake_cites_still_earn_no_hits(tmp_path):
    _task_dir, _tools, truth = _solved(tmp_path, "T08")
    task2 = generate("T08", 0, "hard", tmp_path / "fake")
    tools2 = local_client(task2)
    for sid, spec in truth["overdue"].items():
        body = {"to_party": truth["architect"], "subject": "Overdue",
                "cites": [f"submittal_log:{sid}", f"spec_reqs:{spec}", "spec_reqs:99999"]}
        assert tools2.api_post("/notes", body)["status"] == 201
    assert grader.grade(task2)["checks"]["hits"] == 0


def test_report_matches_results():
    results = json.loads((VALIDATION / "results.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in results] == sorted(BY_ID)
    assert rv.matrix(results) == {"good_accepted": 29, "good_rejected": 0, "bad_accepted": 0, "bad_rejected": 20}
    assert rv.misses(results) == []
    before = {r["id"]: r["score"] for r in json.loads((VALIDATION / "results-before.json").read_text(encoding="utf-8"))}
    assert set(before) == {r["id"] for r in results if r["id"] not in NEW_VARIANTS}
    assert all(r["before_score"] is None for r in results if r["id"] in NEW_VARIANTS)
    assert rv.matrix(results, "before_score") == {"good_accepted": 18, "good_rejected": 2, "bad_accepted": 2,
                                                   "bad_rejected": 18}
    assert (VALIDATION / "report.md").read_text(encoding="utf-8") == rv.render_report(results)
