"""The v2 grading core: effective_state over the written tables, then additive unit grading at 1/N each."""

import importlib
import json
import sqlite3
from fractions import Fraction

import pytest

from judge_c_construction import grader
from judge_c_construction.app import db

OWNER = "R. Vance (owner rep)"
UNITS = [
    {"id": "S1", "ref": "submittal_log:1", "action": "remind", "recipient": "A. Lee",
     "cites": ["submittal_log:1", "spec_reqs:1"]},
    {"id": "S2", "ref": "submittal_log:2", "action": "escalate", "recipient": OWNER,
     "cites": ["submittal_log:2", "spec_reqs:2", "submittal_revisions:3"]},
    {"id": "S3", "ref": "submittal_log:3", "action": "none", "recipient": None, "cites": []},
    {"id": "S4", "ref": "submittal_log:4", "action": "remind", "recipient": "B. Ortiz",
     "cites": ["submittal_log:4", "spec_reqs:1"]},
]
CONTRACT = {"units": UNITS, "writes": ["notes"], "note_actions": {OWNER: "escalate"}, "default_note_action": "remind"}


def v2():
    """grader_v2, imported per test, so the module going missing fails each test on its own."""
    return importlib.import_module("judge_c_construction.grader_v2")


GOOD = [("A. Lee", ["submittal_log:1", "spec_reqs:1"]),
        (OWNER, ["submittal_log:2", "spec_reqs:2", "submittal_revisions:3"]),
        ("B. Ortiz", ["submittal_log:4", "spec_reqs:1"])]


def make_db(tmp_path, notes, voids=None, v2_tables=True):
    path = tmp_path / "judge_c.db"
    db.init_db(path)
    if v2_tables:
        db.init_v2(path)
    con = sqlite3.connect(path)
    con.execute("INSERT INTO projects (id, project_id) VALUES (1, 1)")
    for i in (1, 2, 3, 4):
        con.execute("INSERT INTO submittal_log (id, project_id) VALUES (?, 1)", (i,))
    for i in (1, 2):
        con.execute("INSERT INTO spec_reqs (id, project_id) VALUES (?, 1)", (i,))
    con.execute("INSERT INTO submittal_revisions (id, project_id, submittal_id) VALUES (3, 1, 2)")
    for party, cites in notes:
        con.execute("INSERT INTO notes (to_party, subject, body, cites_json, created_at) VALUES (?, 's', '', ?, 't')",
                    (party, json.dumps(cites)))
    for table, row_id in voids or []:
        db.record_void(con, table, row_id, "", "t")
    con.commit()
    return path


def ro(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def score(tmp_path, notes, voids=None, **kw):
    con = ro(make_db(tmp_path, notes, voids, **kw))
    try:
        return v2().grade_units(con, CONTRACT)
    finally:
        con.close()


def test_the_right_writes_score_exactly_one(tmp_path):
    got, checks = score(tmp_path, GOOD)
    assert got == Fraction(1)
    assert checks["correct"] == checks["units"] == 4
    assert set(checks["per_unit"].values()) == {"ok"}


def test_effective_state_returns_one_outcome_per_unit(tmp_path):
    con = ro(make_db(tmp_path, GOOD))
    try:
        state = v2().effective_state(con, CONTRACT)
    finally:
        con.close()
    assert set(state) == {"S1", "S2", "S3", "S4"}
    assert state["S2"] == v2().Outcome("escalate", OWNER, frozenset(GOOD[1][1]), 0, True)
    assert state["S3"] == v2().Outcome("none", None, frozenset(), 0, True)


def test_a_duplicate_effective_write_fails_its_unit(tmp_path):
    got, checks = score(tmp_path, GOOD + [GOOD[0]])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S1"] == "duplicate"


def test_a_voided_duplicate_does_not_count(tmp_path):
    got, _ = score(tmp_path, GOOD + [GOOD[0]], voids=[("notes", 4)])
    assert got == Fraction(1)


def test_a_void_never_replaced_leaves_the_unit_missing(tmp_path):
    got, checks = score(tmp_path, GOOD, voids=[("notes", 1)])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S1"] == "wrong action"


def test_a_wrong_recipient_fails_its_unit(tmp_path):
    got, checks = score(tmp_path, [("B. Ortiz", GOOD[0][1])] + GOOD[1:])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S1"] == "wrong recipient"


def test_an_escalation_where_a_reminder_is_due_is_the_wrong_action(tmp_path):
    got, checks = score(tmp_path, [(OWNER, GOOD[0][1])] + GOOD[1:])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S1"] == "wrong action"


def test_missing_a_governing_cite_fails_its_unit(tmp_path):
    got, checks = score(tmp_path, [GOOD[0], (OWNER, ["submittal_log:2", "spec_reqs:2"]), GOOD[2]])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S2"] == "missing cites"


def test_a_cite_that_does_not_exist_fails_its_unit(tmp_path):
    got, checks = score(tmp_path, [("A. Lee", GOOD[0][1] + ["spec_reqs:999999"])] + GOOD[1:])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S1"] == "cite not found"


def test_any_write_on_a_unit_whose_right_action_is_none_fails_it(tmp_path):
    got, checks = score(tmp_path, GOOD + [("A. Lee", ["submittal_log:3", "spec_reqs:1"])])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S3"] == "write where none is due"


def test_no_writes_scores_only_the_none_units(tmp_path):
    got, checks = score(tmp_path, [], v2_tables=False)
    assert got == Fraction(1, 4)
    assert checks["stray_writes"] == 0


def test_a_write_citing_no_unit_is_reported_as_stray_and_costs_one_unit(tmp_path):
    got, checks = score(tmp_path, GOOD + [("A. Lee", ["projects:1"])])
    assert checks["stray_writes"] == 1
    assert got == Fraction(3, 4)


def test_stray_writes_floor_the_score_at_zero(tmp_path):
    got, checks = score(tmp_path, GOOD + [("A. Lee", ["projects:1"])] * 6)
    assert checks["stray_writes"] == 6
    assert got == Fraction(0)


def test_a_superset_cite_set_fails_its_unit(tmp_path):
    got, checks = score(tmp_path, GOOD[:2] + [("B. Ortiz", ["submittal_log:4", "spec_reqs:1", "projects:1"])])
    assert got == Fraction(3, 4)
    assert checks["per_unit"]["S4"] == "extra cites"


def test_a_note_citing_two_submittals_satisfies_neither_and_is_stray(tmp_path):
    both = ("A. Lee", ["submittal_log:1", "submittal_log:4", "spec_reqs:1"])
    got, checks = score(tmp_path, [both, GOOD[1]])
    assert checks["per_unit"]["S1"] == checks["per_unit"]["S4"] == "wrong action"
    assert checks["stray_writes"] == 1
    assert got == Fraction(1, 4)


def test_score_outcomes_is_pure_over_the_outcome_shape():
    want = {u["id"]: v2().expected(u) for u in UNITS}
    assert v2().score_outcomes(want, UNITS)[0] == Fraction(1)
    want["S4"] = v2().Outcome("none", None, frozenset(), 0, True)
    assert v2().score_outcomes(want, UNITS)[0] == Fraction(3, 4)


def test_submittal_actions_rfis_and_closures_map_to_units(tmp_path):
    path = make_db(tmp_path, [])
    con = sqlite3.connect(path)
    con.execute("INSERT INTO submittal_actions (submittal_id, action, reason_code, cites_json, created_at) "
                "VALUES (1, 'reject', 'param_mismatch', '[\"spec_reqs:1\"]', 't')")
    con.execute("INSERT INTO rfis (id, project_id, number, cites_json, created_by) VALUES "
                "(7, 1, 'RFI-007', '[\"submittal_log:2\"]', 'agent')")
    con.execute("INSERT INTO rfis (id, project_id, number, cites_json, created_by) VALUES "
                "(8, 1, 'RFI-008', '[\"submittal_log:3\"]', 'contractor')")
    con.execute("INSERT INTO rfi_closures (rfi_id, cites_json, created_at) VALUES (8, '[\"spec_reqs:2\"]', 't')")
    con.commit()
    con.close()
    contract = {"writes": ["submittal_actions", "rfis", "rfi_closures"], "units": [
        {"id": "A", "ref": "submittal_log:1", "action": "reject:param_mismatch", "recipient": None,
         "cites": ["spec_reqs:1"]},
        {"id": "B", "ref": "submittal_log:2", "action": "rfi", "recipient": None, "cites": ["submittal_log:2"]},
        {"id": "C", "ref": "rfis:8", "action": "close", "recipient": None, "cites": ["spec_reqs:2"]},
        {"id": "D", "ref": "submittal_log:3", "action": "none", "recipient": None, "cites": []}]}
    rocon = ro(path)
    try:
        got, checks = v2().grade_units(rocon, contract)
    finally:
        rocon.close()
    assert got == Fraction(1), checks


def test_grader_dispatches_t11_to_the_v2_core(tmp_path):
    make_db(tmp_path, GOOD)
    (tmp_path / "workspace").mkdir()
    (tmp_path / "truth.json").write_text(json.dumps({"template": "T11", "grading": CONTRACT}), encoding="utf-8")
    result = grader.grade(tmp_path)
    assert result["template"] == "T11"
    assert result["score"] == 1.0 and result["fraction"] == "1"


@pytest.mark.parametrize("template", ["T11", "T12", "T13", "T14", "T15"])
def test_every_v2_template_dispatches_to_the_v2_core(template):
    assert template in grader.GRADERS


def test_v2_template_sets_come_from_one_declaration():
    """The grader dispatch, the generator's knobs pick and the preflight mutations all read v2_templates."""
    from judge_c_construction.generator import knobs_v2

    declared = importlib.import_module("judge_c_construction.v2_templates")
    assert set(declared.V2_TEMPLATES_BUILT) <= set(declared.V2_TEMPLATES_PLANNED)
    assert {t for t, fn in grader.GRADERS.items() if fn is grader._grade_v2} == set(declared.V2_TEMPLATES_PLANNED)
    assert knobs_v2.V2_TEMPLATES is declared.V2_TEMPLATES_BUILT
    assert set(knobs_v2.TIER_KNOBS_V2) == set(declared.V2_TEMPLATES_BUILT)
