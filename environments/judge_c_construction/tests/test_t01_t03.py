"""T01 to T03: generator determinism, oracle = 1.0, noop < 0.2, and hand-built grader checks."""

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from judge_c_construction import grader
from judge_c_construction.app.main import create_app
from judge_c_construction.generator import generate
from judge_c_construction.generator.knobs import TIER_KNOBS, TIERS
from judge_c_construction.generator.seeds import PUBLIC_SEEDS, load_seeds
from judge_c_construction.oracle import solve
from judge_c_construction.oracle.tools import ToolClient

TEMPLATES = ("T01", "T02", "T03")
SEEDS = load_seeds()
CASES = [(t, tier, s) for t in TEMPLATES for tier in TIERS for s in SEEDS]


def _ids(case):
    return f"{case[0]}-{case[1]}-{case[2]}"


def _digest(task_dir: Path) -> dict:
    out = {}
    for path in sorted(task_dir.rglob("*")):
        if path.is_file():
            out[path.relative_to(task_dir).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def _client(task_dir: Path):
    task = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    faults = json.loads((task_dir / "faults.json").read_text(encoding="utf-8"))
    app = create_app(task_dir / "judge_c.db", task_dir / "api_log.jsonl", task["page_size"], faults=faults)
    http = TestClient(app)

    def transport(method, path, params, body):
        resp = http.request(method, path, params=params, json=body if method == "POST" else None)
        try:
            payload = resp.json()
        except ValueError:
            payload = resp.text
        return {"status": resp.status_code, "retry_after": resp.headers.get("retry-after"), "body": payload}

    return ToolClient(task_dir / "workspace", task_dir / "judge_c.db", transport, sleep=lambda _s: None)


def _solved(tmp_path, template, tier="medium", seed=0):
    task_dir = generate(template, seed, tier, tmp_path / "task")
    tools = _client(task_dir)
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
    assert any(k.startswith("workspace/") for k in da) or template != "T01"
    assert da == db_


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_oracle_scores_one(tmp_path, case):
    template, tier, seed = case
    task_dir = generate(template, seed, tier, tmp_path / "task")
    tools = _client(task_dir)
    trace = solve(template, tools)
    result = grader.grade(task_dir)
    assert result["score"] == 1.0, result["checks"]
    if template == "T01" and tier in ("medium", "hard"):
        assert trace.count >= 15


@pytest.mark.parametrize("case", CASES, ids=_ids)
def test_noop_below_0_2(tmp_path, case):
    template, tier, seed = case
    task_dir = generate(template, seed, tier, tmp_path / "task")
    assert grader.grade(task_dir)["score"] < 0.2


# Hand-built grader checks. Each starts from the oracle's perfect state and breaks one thing.


def _answer(task_dir):
    return json.loads((task_dir / "workspace" / "answer.json").read_text(encoding="utf-8"))


def _write_answer(task_dir, data):
    text = data if isinstance(data, str) else json.dumps(data)
    (task_dir / "workspace" / "answer.json").write_text(text, encoding="utf-8")


def _truth(task_dir):
    return json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))


def test_t01_wrong_count(tmp_path):
    task_dir, _ = _solved(tmp_path, "T01")
    ans = _answer(task_dir)
    ans["corrected_count"] += 1
    _write_answer(task_dir, ans)
    assert grader.grade(task_dir)["score"] == 0.75


def test_t01_wrong_price(tmp_path):
    task_dir, _ = _solved(tmp_path, "T01")
    ans = _answer(task_dir)
    ans["corrected_price"] = round(float(ans["corrected_price"]) + 0.01, 2)
    _write_answer(task_dir, ans)
    assert grader.grade(task_dir)["score"] == 0.75


def test_t01_extra_conflict(tmp_path):
    task_dir, _ = _solved(tmp_path, "T01")
    ans = _answer(task_dir)
    ans["conflicts"].append({"room_no": "999", "proposed": 1, "required": 0})
    _write_answer(task_dir, ans)
    score = grader.grade(task_dir)["score"]
    assert 0.5 < score < 1.0


def test_t01_malformed_json(tmp_path):
    task_dir, _ = _solved(tmp_path, "T01")
    _write_answer(task_dir, "{not json")
    result = grader.grade(task_dir)
    assert result["score"] == 0.0
    _write_answer(task_dir, {"corrected_count": "many", "corrected_price": None, "conflicts": [7, {"room_no": 3}]})
    assert grader.grade(task_dir)["score"] < 1.0


def _first(truth_t02, reason):
    for sid, row in sorted(truth_t02["in_scope"].items(), key=lambda kv: int(kv[0])):
        if row["reason"] == reason:
            return int(sid), row
    raise AssertionError(f"no {reason} submittal in this seed")


def test_t02_wrong_reason_code(tmp_path):
    task_dir, tools = _solved(tmp_path, "T02", "hard")
    sid, row = _first(_truth(task_dir), "param_mismatch")
    r = tools.api_post(f"/submittals/{sid}/action", {"action": "reject", "reason_code": "qty_mismatch", "cites": row["cites"]})
    assert r["status"] == 200
    score = grader.grade(task_dir)["score"]
    assert 0.0 < score < 1.0


def test_t02_missing_cite(tmp_path):
    task_dir, tools = _solved(tmp_path, "T02", "hard")
    sid, _ = _first(_truth(task_dir), "param_mismatch")
    r = tools.api_post(f"/submittals/{sid}/action", {"action": "reject", "reason_code": "param_mismatch", "cites": []})
    assert r["status"] == 200
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t02_cite_to_nonexistent_row(tmp_path):
    task_dir, tools = _solved(tmp_path, "T02", "hard")
    sid, row = _first(_truth(task_dir), "param_mismatch")
    cites = row["cites"] + ["spec_reqs:987654"]
    r = tools.api_post(f"/submittals/{sid}/action", {"action": "reject", "reason_code": "param_mismatch", "cites": cites})
    assert r["status"] == 200
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t02_out_of_scope_action(tmp_path):
    task_dir, tools = _solved(tmp_path, "T02", "hard")
    sid = _truth(task_dir)["out_of_scope"][0]
    r = tools.api_post(f"/submittals/{sid}/action", {"action": "approve", "reason_code": "complies", "cites": []})
    assert r["status"] == 200
    assert grader.grade(task_dir)["score"] == 0.5


def test_t03_close_rfi_that_should_stay_open(tmp_path):
    task_dir, tools = _solved(tmp_path, "T03", "hard")
    truth = _truth(task_dir)
    rfi = truth["stay_open"][0]
    cite = f"addenda:{next(iter(truth['to_close'].values()))}"
    r = tools.api_post(f"/rfis/{rfi}/close", {"cites": [cite]})
    assert r["status"] == 200
    assert 0.0 < grader.grade(task_dir)["score"] < 1.0


def test_t03_superseded_cite_misses(tmp_path):
    task_dir = generate("T03", 0, "hard", tmp_path / "task")
    truth = _truth(task_dir)
    tools = _client(task_dir)
    chained = truth["superseded"]
    assert chained
    rfi, old = next(iter(chained.items()))
    r = tools.api_post(f"/rfis/{rfi}/close", {"cites": [f"addenda:{old[0]}"]})
    assert r["status"] == 200
    assert grader.grade(task_dir)["checks"]["hits"] == 0


def test_grader_survives_missing_db_rows(tmp_path):
    task_dir = generate("T02", 1, "easy", tmp_path / "task")
    con = sqlite3.connect(task_dir / "judge_c.db")
    con.execute(
        "INSERT INTO submittal_actions (submittal_id, action, reason_code, cites_json, created_at)"
        " VALUES (1, 'approve', 'complies', 'not json', 'x')"
    )
    con.commit()
    con.close()
    assert grader.grade(task_dir)["score"] < 1.0


# Structural checks.


@pytest.mark.parametrize("template", TEMPLATES)
def test_truth_stays_out_of_workspace_and_db(tmp_path, template):
    task_dir = generate(template, 3, "hard", tmp_path / "task")
    assert (task_dir / "truth.json").is_file()
    ws = task_dir / "workspace"
    assert not any("truth" in p.name for p in ws.rglob("*"))
    con = sqlite3.connect(task_dir / "judge_c.db")
    try:
        for (table,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            cols = [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
            assert not any("truth" in c or "expected" in c for c in cols), table
            assert "truth" not in table
        for table in ("submittal_actions", "rfi_closures", "notes"):
            assert con.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert con.execute("SELECT count(*) FROM equipment_schedule WHERE access_panel_required IS NOT NULL").fetchone()[0] == 0
    finally:
        con.close()


def test_seed_sets(tmp_path, monkeypatch):
    monkeypatch.delenv("JUDGE_C_SEED_FILE", raising=False)
    assert load_seeds() == PUBLIC_SEEDS == tuple(range(40))
    seed_file = tmp_path / "seeds.json"
    seed_file.write_text(json.dumps(list(range(100, 110))), encoding="utf-8")
    monkeypatch.setenv("JUDGE_C_SEED_FILE", str(seed_file))
    assert len(load_seeds()) == 10


def test_knobs_cover_every_template_and_tier():
    for template in TEMPLATES:
        tiers = TIER_KNOBS[template]
        assert set(tiers) == set(TIERS)
        assert [tiers[t].page_size for t in TIERS] == [50, 20, 10]
        assert [tiers[t].fault_rate for t in TIERS] == [0.0, 0.1, 0.2]
        assert [tiers[t].stale_reads for t in TIERS] == [0, 0, 1]
        assert all(tiers[t].conflicts >= 1 for t in TIERS)
    assert TIER_KNOBS["T01"]["medium"].sheets >= 12 and TIER_KNOBS["T01"]["hard"].sheets >= 12


def test_generate_refuses_non_empty_dir(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "f").write_text("a", encoding="utf-8")
    with pytest.raises(FileExistsError):
        generate("T01", 0, "easy", tmp_path / "x")
