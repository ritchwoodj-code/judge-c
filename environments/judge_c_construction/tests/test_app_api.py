"""API tests against a TestClient with synthetic rows written inline."""

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from judge_c_construction.app import db
from judge_c_construction.app.main import LIST_ROUTES, create_app


@pytest.fixture
def env(tmp_path):
    path = tmp_path / "judge_c.db"
    db.init_db(path)
    con = sqlite3.connect(path)
    con.execute("INSERT INTO projects (id, project_id, name, number) VALUES (1, 1, 'Synthetic Clinic', 'P-1')")
    for i in range(1, 13):
        con.execute(
            "INSERT INTO submittal_log (id, project_id, number, spec_section, title, status)"
            " VALUES (?, 1, ?, '22 11 23', 'Domestic water pump', 'open')",
            (i, f"S-{i:03d}"),
        )
    con.execute(
        "INSERT INTO submittal_items (project_id, submittal_id, line_no, item, param, value, unit, qty)"
        " VALUES (1, 1, 1, 'pump', 'gpm', '40', 'gpm', 1)"
    )
    con.execute(
        "INSERT INTO rfis (id, project_id, number, subject, status) VALUES (1, 1, 'RFI-001', 'Pump head', 'open')"
    )
    con.commit()
    con.close()
    log = tmp_path / "api_log.jsonl"
    app = create_app(db_path=path, log_path=log, page_size_cap=5, faults=None)
    return TestClient(app), path, log


def test_seventeen_list_routes_answer(env):
    client, _, _ = env
    assert len(LIST_ROUTES) == 17
    for route in LIST_ROUTES:
        r = client.get(route)
        assert r.status_code == 200, route
        body = r.json()
        assert set(body) == {"items", "page", "page_size", "total", "next_page", "version"}


def test_paging_walks_every_page(env):
    client, _, _ = env
    seen = []
    page = 1
    while page is not None:
        body = client.get("/submittals", params={"page": page, "page_size": 50}).json()
        assert body["page_size"] == 5
        assert body["total"] == 12
        seen.extend(item["id"] for item in body["items"])
        page = body["next_page"]
    assert seen == list(range(1, 13))


def test_bad_page_params_get_422(env):
    client, _, _ = env
    assert client.get("/submittals", params={"page": 0}).status_code == 422
    assert client.get("/submittals", params={"page_size": 0}).status_code == 422


def test_submittal_detail_and_404(env):
    client, _, _ = env
    body = client.get("/submittals/1").json()
    assert body["number"] == "S-001"
    assert body["items"][0]["param"] == "gpm"
    assert client.get("/submittals/999").status_code == 404


def test_health_ok(env):
    client, _, _ = env
    assert client.get("/health").json()["ok"] is True


def test_action_enum_and_reason_code(env):
    client, _, _ = env
    good = {"action": "approve", "reason_code": "complies", "cites": ["spec_reqs:1"]}
    assert client.post("/submittals/1/action", json={**good, "action": "maybe"}).status_code == 422
    missing = {"action": "approve", "cites": ["spec_reqs:1"]}
    assert client.post("/submittals/1/action", json=missing).status_code == 422
    assert client.post("/submittals/1/action", json={**good, "reason_code": "vibes"}).status_code == 422
    r = client.post("/submittals/1/action", json=good)
    assert r.status_code == 200
    assert r.json()["status"] == "approved"
    assert r.json()["version"] == 1


def test_bad_cite_format_and_unknown_submittal(env):
    client, _, _ = env
    base = {"action": "reject", "reason_code": "param_mismatch"}
    for cite in ["spec_reqs", "spec_reqs:abc", "nope:1", "spec_reqs:1;drop", " spec_reqs:1"]:
        r = client.post("/submittals/1/action", json={**base, "cites": [cite]})
        assert r.status_code == 422, cite
    r = client.post("/submittals/999/action", json={**base, "cites": ["spec_reqs:1"]})
    assert r.status_code == 404


def test_cite_to_missing_row_is_accepted(env):
    client, _, _ = env
    body = {"action": "reject", "reason_code": "param_mismatch", "cites": ["spec_reqs:99999"]}
    assert client.post("/submittals/2/action", json=body).status_code == 200


def test_latest_action_wins_and_all_are_logged(env):
    client, path, _ = env
    client.post("/submittals/3/action", json={"action": "approve", "reason_code": "complies", "cites": []})
    client.post(
        "/submittals/3/action",
        json={"action": "revise", "reason_code": "qty_mismatch", "cites": ["submittal_items:1"]},
    )
    body = client.get("/submittals/3").json()
    assert body["status"] == "revise_resubmit"
    assert [a["action"] for a in body["actions"]] == ["approve", "revise"]
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT count(*) FROM submittal_actions WHERE submittal_id=3").fetchone()[0] == 2
    finally:
        con.close()


def test_rfi_create_and_close(env):
    client, _, _ = env
    r = client.post("/rfis", json={"subject": "Door rating", "question": "Which rating governs?", "cites": ["door_schedule:2"]})
    assert r.status_code == 201
    rfi = r.json()
    assert rfi["status"] == "open"
    assert rfi["number"] == "RFI-002"
    rid = rfi["id"]
    assert client.post(f"/rfis/{rid}/close", json={"cites": []}).status_code == 422
    r = client.post(f"/rfis/{rid}/close", json={"cites": ["addenda:1"]})
    assert r.status_code == 200
    assert r.json()["status"] == "closed"
    assert client.post(f"/rfis/{rid}/close", json={"cites": ["addenda:1"]}).status_code == 409
    assert client.post("/rfis/999/close", json={"cites": ["addenda:1"]}).status_code == 404
    rows = client.get("/rfis").json()["items"]
    assert [x["status"] for x in rows] == ["open", "closed"]


def test_notes_create_and_list(env):
    client, _, _ = env
    r = client.post("/notes", json={"to_party": "architect", "subject": "Pump", "body": "Head is short.", "cites": ["submittal_items:1"]})
    assert r.status_code == 201
    assert r.json()["version"] == 1
    items = client.get("/notes").json()["items"]
    assert items[0]["subject"] == "Pump"
    assert json.loads(items[0]["cites_json"]) == ["submittal_items:1"]
    assert client.post("/notes", json={"subject": "x", "body": "y", "cites": ["bad"]}).status_code == 422


def test_every_request_is_logged(env):
    client, _, log = env
    client.get("/submittals")
    client.post("/notes", json={"to_party": "owner", "subject": "s", "body": "b", "cites": []})
    lines = [json.loads(x) for x in log.read_text().splitlines()]
    assert [(x["method"], x["path"], x["status"]) for x in lines] == [
        ("GET", "/submittals", 200),
        ("POST", "/notes", 201),
    ]
    assert lines[1]["body"]["subject"] == "s"
