"""T04 to T10: determinism, oracle = 1.0, noop < 0.2 and hand-built grader checks.

The file also checks the canary and marker in every generated data file, the difficulty formula for all
10 templates, and the 50-row task manifest.
"""

import csv
import hashlib
import io
import json
import sqlite3
from pathlib import Path

import pytest

from judge_c_construction import grader
from judge_c_construction.generator import BUILDERS, generate
from judge_c_construction.generator.canary import CANARY, MARKER
from judge_c_construction.generator.difficulty import score as difficulty_score
from judge_c_construction.generator.difficulty import tier_of
from judge_c_construction.generator.knobs import TIER_KNOBS, TIERS
from judge_c_construction.generator.knobs_v2 import TIER_KNOBS_V2, V2_TEMPLATES
from judge_c_construction.generator.seeds import load_seeds
from judge_c_construction.oracle import solve
from judge_c_construction.oracle import manifest
from judge_c_construction.oracle.local import local_client

TEMPLATES = ("T04", "T05", "T06", "T07", "T08", "T09", "T10")
ALL_TEMPLATES = ("T01", "T02", "T03") + TEMPLATES
LONG_HORIZON = ("T05", "T08", "T09", "T10")
SEEDS = load_seeds()
CASES = [(t, tier, s) for t in TEMPLATES for tier in TIERS for s in SEEDS]
HEAD_BYTES = 4 * 1024  # nda-scan reads this many bytes for the generated-file marker
MANIFEST_PATH = Path(__file__).resolve().parents[3] / "evals" / "task-manifest.csv"


def _ids(case):
    return f"{case[0]}-{case[1]}-{case[2]}"


def _digest(task_dir: Path) -> dict:
    out = {}
    for path in sorted(task_dir.rglob("*")):
        if path.is_file():
            out[path.relative_to(task_dir).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def _truth(task_dir):
    return json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))


def _answer(task_dir):
    return json.loads((task_dir / "workspace" / "answer.json").read_text(encoding="utf-8"))


def _write_answer(task_dir, data):
    text = data if isinstance(data, str) else json.dumps(data)
    (task_dir / "workspace" / "answer.json").write_text(text, encoding="utf-8")


def _solved(tmp_path, template, tier="hard", seed=0):
    task_dir = generate(template, seed, tier, tmp_path / "task")
    tools = local_client(task_dir)
    solve(template, tools)
    assert grader.grade(task_dir)["score"] == 1.0
    return task_dir, tools


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_determinism(tmp_path, case):
    template, tier, seed = case
    a = generate(template, seed, tier, tmp_path / "a")
    b = generate(template, seed, tier, tmp_path / "b")
    da, db_ = _digest(a), _digest(b)
    for name in ("judge_c.db", "truth.json", "task.json", "faults.json"):
        assert name in da
    assert da == db_


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_oracle_scores_one(tmp_path, case):
    template, tier, seed = case
    task_dir = generate(template, seed, tier, tmp_path / "task")
    tools = local_client(task_dir)
    trace = solve(template, tools)
    result = grader.grade(task_dir)
    assert result["score"] == 1.0, result["checks"]
    if template in LONG_HORIZON and tier in ("medium", "hard"):
        assert trace.count >= 15


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_noop_below_0_2(tmp_path, case):
    template, tier, seed = case
    task_dir = generate(template, seed, tier, tmp_path / "task")
    assert grader.grade(task_dir)["score"] < 0.2


# Hand-built grader checks. Each starts from the oracle's perfect state and breaks one thing.


def test_t04_wrong_total(tmp_path):
    task_dir, _ = _solved(tmp_path, "T04")
    ans = _answer(task_dir)
    ans["corrected_total"] = round(float(ans["corrected_total"]) + 1.0, 2)
    _write_answer(task_dir, ans)
    assert grader.grade(task_dir)["score"] == 0.75


def test_t04_wrong_correct_value_and_malformed(tmp_path):
    task_dir, _ = _solved(tmp_path, "T04")
    ans = _answer(task_dir)
    flag = next(f for f in ans["flags"] if f["error"] == "quantity")
    flag["correct"] = int(flag["correct"]) + 1
    _write_answer(task_dir, ans)
    assert 0.25 < grader.grade(task_dir)["score"] < 1.0
    _write_answer(task_dir, "{not json")
    assert grader.grade(task_dir)["score"] == 0.0
    _write_answer(task_dir, {"flags": [3, {"line_no": "x"}], "corrected_total": "lots"})
    assert grader.grade(task_dir)["score"] == 0.0


def _first(truth, reason):
    for sid, row in sorted(truth["in_scope"].items(), key=lambda kv: int(kv[0])):
        if row["reason"] == reason:
            return int(sid), row
    raise AssertionError(f"no {reason} submittal in this seed")


@pytest.mark.parametrize("template,reason", [("T05", "missing_item"), ("T06", "param_mismatch"),
                                             ("T07", "param_mismatch")])
def test_action_templates_wrong_reason(tmp_path, template, reason):
    task_dir, tools = _solved(tmp_path, template)
    sid, row = _first(_truth(task_dir), reason)
    r = tools.api_post(f"/submittals/{sid}/action",
                       {"action": "reject", "reason_code": "incomplete_submittal", "cites": row["cites"]})
    assert r["status"] == 200
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


@pytest.mark.parametrize("template", ["T05", "T06", "T07"])
def test_action_templates_out_of_scope(tmp_path, template):
    task_dir, tools = _solved(tmp_path, template)
    sid = _truth(task_dir)["out_of_scope"][0]
    r = tools.api_post(f"/submittals/{sid}/action", {"action": "approve", "reason_code": "complies", "cites": []})
    assert r["status"] == 200
    assert grader.grade(task_dir)["score"] == 0.5


def test_t05_qty_mismatch_missing_cite(tmp_path):
    task_dir, tools = _solved(tmp_path, "T05")
    sid, _ = _first(_truth(task_dir), "qty_mismatch")
    r = tools.api_post(f"/submittals/{sid}/action", {"action": "reject", "reason_code": "qty_mismatch", "cites": []})
    assert r["status"] == 200
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t06_superseded_cite_to_older_row(tmp_path):
    task_dir, tools = _solved(tmp_path, "T06")
    truth = _truth(task_dir)
    sid, _ = _first(truth, "superseded_by_addendum")
    older = truth["older_cites"][str(sid)]
    r = tools.api_post(f"/submittals/{sid}/action",
                       {"action": "reject", "reason_code": "superseded_by_addendum", "cites": [older]})
    assert r["status"] == 200
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t07_approve_a_mismatch(tmp_path):
    task_dir, tools = _solved(tmp_path, "T07")
    sid, _ = _first(_truth(task_dir), "param_mismatch")
    r = tools.api_post(f"/submittals/{sid}/action", {"action": "approve", "reason_code": "complies", "cites": []})
    assert r["status"] == 200
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t08_reminder_for_a_submittal_not_overdue(tmp_path):
    task_dir, tools = _solved(tmp_path, "T08")
    truth = _truth(task_dir)
    sid = truth["not_overdue"][0]
    r = tools.api_post("/notes", {"to_party": truth["architect"], "subject": "Overdue submittal",
                                  "cites": [f"submittal_log:{sid}"]})
    assert r["status"] == 201
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t08_wrong_recipient_or_missing_spec_cite(tmp_path):
    task_dir = generate("T08", 0, "hard", tmp_path / "task")
    truth = _truth(task_dir)
    tools = local_client(task_dir)
    sid, spec = next(iter(truth["overdue"].items()))
    tools.api_post("/notes", {"to_party": "Somebody Else", "subject": "Overdue",
                              "cites": [f"submittal_log:{sid}", f"spec_reqs:{spec}"]})
    tools.api_post("/notes", {"to_party": truth["architect"], "subject": "Overdue", "cites": [f"submittal_log:{sid}"]})
    assert grader.grade(task_dir)["checks"]["hits"] == 0


def test_t09_intermediate_room_number_misses(tmp_path):
    task_dir, _ = _solved(tmp_path, "T09")
    truth = _truth(task_dir)
    assert truth["chained"]
    ref, old, middle, _final = truth["chained"][0]
    ans = _answer(task_dir)
    for m in ans["mappings"]:
        if m["ref"] == ref:
            m["new_room_no"] = middle
    _write_answer(task_dir, ans)
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t09_withdrawn_addendum_mapping_and_malformed(tmp_path):
    task_dir, _ = _solved(tmp_path, "T09")
    truth = _truth(task_dir)
    assert truth["withdrawn"]
    ref, old, new = truth["withdrawn"][0]
    ans = _answer(task_dir)
    ans["mappings"].append({"ref": ref, "old_room_no": old, "new_room_no": new})
    _write_answer(task_dir, ans)
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0
    _write_answer(task_dir, {"mappings": "all of them"})
    assert grader.grade(task_dir)["score"] == 0.0


def test_t10_rfi_for_a_received_document(tmp_path):
    task_dir, tools = _solved(tmp_path, "T10")
    req = _truth(task_dir)["present"][0]
    r = tools.api_post("/rfis", {"subject": "Missing closeout document", "cites": [f"closeout_reqs:{req}"]})
    assert r["status"] == 201
    assert 0.5 < grader.grade(task_dir)["score"] < 1.0


def test_t10_answer_list_and_seeded_rfis(tmp_path):
    task_dir, _ = _solved(tmp_path, "T10")
    ans = _answer(task_dir)
    ans["missing"] = ans["missing"][1:]
    _write_answer(task_dir, ans)
    assert 0.5 < grader.grade(task_dir)["score"] < 1.0
    fresh = generate("T10", 0, "hard", tmp_path / "fresh")
    truth = _truth(fresh)
    con = sqlite3.connect(fresh / "judge_c.db")
    for rid in truth["missing"]:
        con.execute("INSERT INTO rfis (project_id, number, subject, status, cites_json, created_by)"
                    " VALUES (1, 'RFI-900', 'x', 'open', ?, 'Blue Ridge Builders')", (json.dumps([f"closeout_reqs:{rid}"]),))
    con.commit()
    con.close()
    assert grader.grade(fresh)["score"] == 0.0


# Structural checks.


@pytest.mark.parametrize("template", TEMPLATES)
def test_truth_stays_out_of_workspace_and_db(tmp_path, template):
    task_dir = generate(template, 3, "hard", tmp_path / "task")
    ws = task_dir / "workspace"
    assert not any("truth" in p.name for p in ws.rglob("*"))
    con = sqlite3.connect(task_dir / "judge_c.db")
    try:
        for (table,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            cols = [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
            assert not any("truth" in c or "expected" in c for c in cols), table
        for table in ("submittal_actions", "rfi_closures", "notes"):
            assert con.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert con.execute("SELECT count(*) FROM rfis WHERE created_by = 'agent'").fetchone()[0] == 0
    finally:
        con.close()


@pytest.mark.parametrize("template", ALL_TEMPLATES)
def test_canary_and_marker_in_every_data_file(tmp_path, template):
    task_dir = generate(template, 2, "hard", tmp_path / "task")
    files = [p for p in task_dir.rglob("*") if p.is_file() and p.name != "judge_c.db"]
    assert len(files) >= 2
    for path in files:
        head = path.read_bytes()[:HEAD_BYTES].decode("utf-8", errors="replace")
        assert CANARY in head and MARKER in head, path
    con = sqlite3.connect(task_dir / "judge_c.db")
    try:
        meta = dict(con.execute("SELECT key, value FROM meta"))
    finally:
        con.close()
    assert meta["canary"] == CANARY
    assert meta["generated_by"] == MARKER


def test_knobs_cover_every_template_and_tier():
    assert set(ALL_TEMPLATES).isdisjoint(V2_TEMPLATES)
    assert set(BUILDERS) == set(ALL_TEMPLATES) | set(V2_TEMPLATES)
    assert set(TIER_KNOBS) == set(ALL_TEMPLATES)
    assert set(TIER_KNOBS_V2) == set(V2_TEMPLATES)
    assert all(TIER_KNOBS_V2[t] and set(TIER_KNOBS_V2[t]) <= set(TIERS) for t in V2_TEMPLATES)
    for template in ALL_TEMPLATES:
        tiers = TIER_KNOBS[template]
        assert set(tiers) == set(TIERS)
        assert [tiers[t].page_size for t in TIERS] == [50, 20, 10]
        assert [tiers[t].fault_rate for t in TIERS] == [0.0, 0.1, 0.2]
        assert all(tiers[t].conflicts >= 1 for t in TIERS)
    assert TIER_KNOBS["T09"]["medium"].sheets >= 12 and TIER_KNOBS["T09"]["hard"].sheets >= 12


@pytest.mark.parametrize("template", ALL_TEMPLATES)
def test_difficulty_formula_matches_tier(template):
    scores = []
    for tier in TIERS:
        knobs = TIER_KNOBS[template][tier]
        assert tier_of(knobs) == tier
        scores.append(difficulty_score(knobs))
    assert scores == sorted(scores) and len(set(scores)) == 3


def test_manifest_matches_rebuild_and_split():
    text = MANIFEST_PATH.read_text(encoding="utf-8")
    assert text == manifest.render(manifest.public_rows())
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows) == 50
    assert "difficulty" in rows[0]
    splits = [r["split"] for r in rows]
    assert splits.count("public") == 40 and splits.count("holdout") == 10
    tiers = [r["difficulty"] for r in rows]
    assert (tiers.count("easy"), tiers.count("medium"), tiers.count("hard")) == (15, 20, 15)
    public = [r for r in rows if r["split"] == "public"]
    assert sorted(int(r["seed"]) for r in public) == sorted(set(range(40)) - {9} | {40})
    assert next(r for r in public if r["task_id"] == "T03-2")["seed"] == "40"
    for r in rows:
        assert r["canary"] == CANARY
        assert r["tier"] == r["difficulty"]
        if r["split"] == "holdout":
            assert not any(ch.isdigit() for ch in r["seed"] + r["oracle_calls"])
    for template in ALL_TEMPLATES:
        assert sum(1 for r in rows if r["template"] == template) == 5
        assert sum(1 for r in rows if r["template"] == template and r["split"] == "holdout") == 1
    long_horizon = [r for r in public if r["long_horizon"] == "yes"]
    assert len(long_horizon) >= 10
    assert all(int(r["oracle_calls"]) >= 15 for r in long_horizon)
