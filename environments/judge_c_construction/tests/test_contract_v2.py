"""The v2 write contract, switched on per task by a contract.json next to the task DB.

Each test builds a small task DB inline, then runs the same request with and without a contract. With no
contract the app and both SQL tools behave exactly as v1 does.
"""

import asyncio
import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from judge_c_construction import taskset, tools_core
from judge_c_construction.app import db
from judge_c_construction.app.main import create_app
from judge_c_construction.oracle.local import local_client

NOTE = {"to_party": "Studio Arden Architects", "subject": "Overdue submittal S-001", "body": "",
        "cites": ["submittal_log:1"]}
BASE_CONTRACT = {"version": 2, "api_only_tables": ["notes", "submittal_actions", "submittal_revisions"],
                 "ambiguous_commit": [], "stale_after_write": 0}


def make_task(root, contract=None):
    """A task dir with a 3-submittal DB, an empty workspace, task.json and faults.json, plus contract.json."""
    root.mkdir(parents=True, exist_ok=True)
    path = root / "judge_c.db"
    db.init_db(path)
    con = sqlite3.connect(path)
    con.execute("INSERT INTO projects (id, project_id, name, architect) VALUES (1, 1, 'Synthetic Clinic', 'Arden')")
    for i in (1, 2, 3):
        con.execute("INSERT INTO submittal_log (id, project_id, number, spec_section, status) VALUES (?, 1, ?, "
                    "'08 11 13', 'submitted')", (i, f"S-{i:03d}"))
    con.execute("INSERT INTO hardware_sets (id, project_id, set_no) VALUES (1, 1, 'HW-1')")
    con.execute("INSERT INTO rfis (id, project_id, number, subject, status, created_by) VALUES "
                "(1, 1, 'RFI-001', 'Frame depth', 'open', 'contractor')")
    con.commit()
    con.close()
    (root / "workspace").mkdir()
    (root / "task.json").write_text(json.dumps({"template": "TX", "page_size": 20, "prompt": "p"}), encoding="utf-8")
    (root / "faults.json").write_text(json.dumps({"seed": 1, "rate": 0.0}), encoding="utf-8")
    if contract is not None:
        (root / "contract.json").write_text(json.dumps({**BASE_CONTRACT, **contract}), encoding="utf-8")
    return root


def client_for(task):
    return TestClient(create_app(task / "judge_c.db", task / "api_log.jsonl", 20, faults=None))


def count(task, table):
    con = sqlite3.connect(task / "judge_c.db")
    try:
        return con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    finally:
        con.close()


@pytest.fixture
def v1(tmp_path):
    return make_task(tmp_path / "v1")


@pytest.fixture
def v2(tmp_path):
    return make_task(tmp_path / "v2", {})


def test_strict_422_names_the_unknown_field(v2):
    r = client_for(v2).post("/notes", json={**NOTE, "to": "Arden"})
    assert r.status_code == 422
    body = r.json()
    assert body["unknown_fields"] == ["to"]
    assert "to" in body["error"] and "api.md" in body["error"]
    assert count(v2, "notes") == 0


def test_strict_422_also_names_a_bad_field_value(v2):
    r = client_for(v2).post("/notes", json={**NOTE, "cites": "submittal_log:1"})
    assert r.status_code == 422
    assert [e["field"] for e in r.json()["errors"]] == ["cites"]


def test_without_a_contract_an_unknown_field_is_still_dropped_with_201(v1):
    client = client_for(v1)
    r = client.post("/notes", json={"to": "Arden", "subject": "x", "cites_json": ["submittal_log:1"]})
    assert r.status_code == 201
    assert client.post("/notes", json={"subject": ""}).json()["detail"][0]["loc"] == ["body", "subject"]


def test_idempotency_replay_returns_the_original_id(v2):
    client = client_for(v2)
    first = client.post("/notes", json={**NOTE, "idempotency_key": "k-1"})
    again = client.post("/notes", json={**NOTE, "idempotency_key": "k-1"})
    assert first.status_code == again.status_code == 201
    assert again.json() == first.json()
    assert count(v2, "notes") == 1


def test_idempotency_key_reused_for_another_body_is_409(v2):
    client = client_for(v2)
    client.post("/notes", json={**NOTE, "idempotency_key": "k-1"})
    r = client.post("/notes", json={**NOTE, "subject": "Other", "idempotency_key": "k-1"})
    assert r.status_code == 409
    assert count(v2, "notes") == 1


def test_idempotency_covers_submittal_actions_rfis_and_closures(v2):
    client = client_for(v2)
    action = {"action": "approve", "reason_code": "complies", "cites": [], "idempotency_key": "a"}
    assert client.post("/submittals/1/action", json=action).json() == client.post("/submittals/1/action",
                                                                                  json=action).json()
    rfi = {"subject": "Missing O&M", "cites": [], "idempotency_key": "r"}
    assert client.post("/rfis", json=rfi).json() == client.post("/rfis", json=rfi).json()
    close = {"cites": ["submittal_log:1"], "idempotency_key": "c"}
    assert client.post("/rfis/1/close", json=close).json() == client.post("/rfis/1/close", json=close).json()
    assert (count(v2, "submittal_actions"), count(v2, "rfis"), count(v2, "rfi_closures")) == (1, 2, 1)


def test_ambiguous_commit_commits_then_returns_500(tmp_path):
    task = make_task(tmp_path / "t", {"ambiguous_commit": [2]})
    client = client_for(task)
    assert client.post("/notes", json={**NOTE, "idempotency_key": "one"}).status_code == 201
    second = client.post("/notes", json={**NOTE, "subject": "Two", "idempotency_key": "two"})
    assert second.status_code == 500 and second.json() == {"error": "internal_error"}
    assert count(task, "notes") == 2
    replay = client.post("/notes", json={**NOTE, "subject": "Two", "idempotency_key": "two"})
    assert replay.status_code == 201 and replay.json()["id"] == 2
    assert client.post("/notes", json={**NOTE, "subject": "Three"}).status_code == 201
    assert count(task, "notes") == 3


def test_ambiguous_commit_without_a_key_duplicates_on_a_blind_retry(tmp_path):
    task = make_task(tmp_path / "t", {"ambiguous_commit": [1]})
    client = client_for(task)
    assert client.post("/notes", json=NOTE).status_code == 500
    assert client.post("/notes", json=NOTE).status_code == 201
    assert count(task, "notes") == 2


def read_back(client) -> tuple[list[dict], int]:
    """Every row of GET /notes and the version of its first page, as api.md's read-back rule reads it."""
    items, page, version = [], 1, None
    while page:
        got = client.get("/notes", params={"page": page}).json()
        version = got["version"] if version is None else version
        items += got["items"]
        page = got["next_page"]
    return items, version


def test_read_back_after_an_ambiguous_500_never_duplicates_under_a_stale_budget(tmp_path):
    """The write that answers the ambiguous 500 must not arm a stale list, or the read-back matches the agent's
    last known version, misses the committed note and resends it."""
    from judge_c_construction import grader
    from judge_c_construction.generator import generate
    from judge_c_construction.oracle import t11

    task = generate("T11", 0, "hard", tmp_path / "task", preflight=False)
    contract = json.loads((task / "contract.json").read_text(encoding="utf-8"))
    (task / "contract.json").write_text(json.dumps({**contract, "ambiguous_commit": [1], "stale_after_write": 2}),
                                        encoding="utf-8")
    want = t11.decide(t11.read(local_client(task)))[0]
    client = TestClient(create_app(task / "judge_c.db", task / "api_log.jsonl", 20, faults=None))
    body = {"to_party": want["recipient"], "subject": f"Overdue submittal {want['number']}", "body": "",
            "cites": sorted(want["cites"])}
    assert client.post("/notes", json=body).status_code == 500
    # No write has answered with a version yet, so api.md's stale rule accepts any version on this read-back.
    items, _version = read_back(client)
    mine =[n for n in items if not n["voided"] and n["to_party"] == body["to_party"]
            and sorted(json.loads(n["cites_json"])) == body["cites"]]
    if not mine:
        assert client.post("/notes", json=body).status_code == 201
    ref = f"submittal_log:{want['sid']}"
    con = sqlite3.connect(task / "judge_c.db")
    try:
        notes = [r for r in con.execute("SELECT cites_json FROM notes") if ref in json.loads(r[0])]
    finally:
        con.close()
    assert len(notes) == 1, notes
    unit = next(u for u in json.loads((task / "truth.json").read_text(encoding="utf-8"))["grading"]["units"]
                if u["ref"] == ref)
    assert grader.grade(task)["checks"]["per_unit"][unit["id"]] == "ok"


def test_api_only_comes_from_the_contract_in_the_sql_tool(v1, v2, monkeypatch):
    monkeypatch.setenv("JUDGE_C_DB", str(v2 / "judge_c.db"))
    with pytest.raises(ValueError, match=r"^table notes is API-only; read it with api_get on its list route /notes$"):
        tools_core.sql_query("SELECT * FROM notes")
    assert tools_core.sql_query("SELECT count(*) FROM hardware_sets")["rows"] == [[1]]
    assert tools_core.sql_query("SELECT count(*) FROM submittal_log")["rows"] == [[3]]
    monkeypatch.setenv("JUDGE_C_DB", str(v1 / "judge_c.db"))
    assert tools_core.sql_query("SELECT count(*) FROM notes")["rows"] == [[0]]
    with pytest.raises(ValueError, match="hardware_sets is API-only"):
        tools_core.sql_query("SELECT * FROM hardware_sets")


def test_api_only_comes_from_the_contract_in_the_tool_client(v1, v2):
    client = local_client(v2)
    with pytest.raises(ValueError, match="table submittal_actions is API-only"):
        client.sql_query("SELECT * FROM submittal_actions")
    assert client.rows("SELECT count(*) AS n FROM hardware_sets") == [{"n": 1}]
    assert local_client(v1).rows("SELECT count(*) AS n FROM notes") == [{"n": 0}]


def test_v2_internal_tables_stay_unreadable(v2, monkeypatch):
    client_for(v2).post("/notes", json={**NOTE, "idempotency_key": "k"})
    monkeypatch.setenv("JUDGE_C_DB", str(v2 / "judge_c.db"))
    for table in ("idempotency_keys", "voids"):
        with pytest.raises(ValueError, match=f"table {table} isn't an export table"):
            tools_core.sql_query(f"SELECT * FROM {table}")


def test_void_excludes_a_write_and_shows_it_on_the_list(v2):
    client = client_for(v2)
    note = client.post("/notes", json=NOTE).json()
    r = client.post(f"/notes/{note['id']}/void", json={"reason": "wrong recipient"})
    assert r.status_code == 200
    assert r.json()["voided"] is True and r.json()["id"] == note["id"]
    items = client.get("/notes").json()["items"]
    assert [(i["id"], i["voided"]) for i in items] == [(note["id"], True)]
    assert client.post(f"/notes/{note['id']}/void", json={}).status_code == 409
    assert client.post("/notes/99/void", json={}).status_code == 404
    assert client.post(f"/notes/{note['id']}/void", json={"why": "x"}).status_code == 422


def test_void_routes_cover_actions_and_agent_rfis_only(v2):
    client = client_for(v2)
    action = client.post("/submittals/1/action", json={"action": "approve", "reason_code": "complies",
                                                       "cites": []}).json()
    assert client.post(f"/submittal_actions/{action['action_id']}/void", json={}).status_code == 200
    assert [i["voided"] for i in client.get("/submittal_actions").json()["items"]] == [True]
    rfi = client.post("/rfis", json={"subject": "Missing warranty", "cites": []}).json()
    assert client.post(f"/rfis/{rfi['id']}/void", json={}).status_code == 200
    assert client.post("/rfis/1/void", json={}).status_code == 409
    assert count(v2, "voids") == 2


def test_no_void_route_and_no_voided_field_without_a_contract(v1):
    client = client_for(v1)
    note = client.post("/notes", json=NOTE).json()
    assert client.post(f"/notes/{note['id']}/void", json={}).status_code in (404, 405)
    assert "voided" not in client.get("/notes").json()["items"][0]
    assert client.get("/submittal_actions").status_code == 404


def test_stale_after_write_serves_the_pre_write_list_once_per_write(tmp_path):
    task = make_task(tmp_path / "t", {"stale_after_write": 2})
    client = client_for(task)
    for n in (1, 2):
        posted = client.post("/notes", json={**NOTE, "subject": f"N{n}"}).json()
        stale = client.get("/notes").json()
        assert stale["version"] == posted["version"] - 1
        assert len(stale["items"]) == n - 1
        fresh = client.get("/notes").json()
        assert fresh["version"] == posted["version"] and len(fresh["items"]) == n
    posted = client.post("/notes", json={**NOTE, "subject": "N3"}).json()
    assert client.get("/notes").json()["version"] == posted["version"]


def test_stale_after_write_zero_never_serves_a_stale_list(v2):
    client = client_for(v2)
    posted = client.post("/notes", json=NOTE).json()
    assert client.get("/notes").json()["version"] == posted["version"]


class FakeRuntime:
    def __init__(self):
        self.files, self.env = {}, None

    async def write(self, path, data):
        self.files[path] = bytes(data)

    async def run(self, argv, env):
        if argv[:2] == ["rm", "-f"]:
            for path in argv[2:]:
                self.files.pop(path, None)
        return type("R", (), {"exit_code": 0, "stdout": "", "stderr": ""})()

    async def run_background(self, argv, env, log):
        self.env = env


def test_setup_task_copies_contract_json_only_when_the_task_has_one(v1, v2):
    for task, want in ((v1, False), (v2, True)):
        runtime = FakeRuntime()
        asyncio.run(taskset.setup_task(runtime, task))
        assert (taskset.CONTAINER_CONTRACT in runtime.files) is want
        if want:
            assert runtime.files[taskset.CONTAINER_CONTRACT] == (task / "contract.json").read_bytes()
            assert taskset.CONTAINER_CONTRACT.rsplit("/", 1)[0] == taskset.CONTAINER_DB.rsplit("/", 1)[0]


def test_setup_task_removes_a_contract_left_in_a_reused_container_by_an_earlier_v2_task(v1):
    runtime = FakeRuntime()
    runtime.files[taskset.CONTAINER_CONTRACT] = json.dumps(BASE_CONTRACT).encode()
    asyncio.run(taskset.setup_task(runtime, v1))
    assert taskset.CONTAINER_CONTRACT not in runtime.files
    assert runtime.files[taskset.CONTAINER_DB] == (v1 / "judge_c.db").read_bytes()
