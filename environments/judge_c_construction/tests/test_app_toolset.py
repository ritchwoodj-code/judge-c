"""Toolset tests: the 5 tools, workspace jail, read-only SQL and the 2 API tools."""

import os
import sqlite3
import threading
import time

import pytest
import uvicorn
import verifiers.v1 as vf
from verifiers.v1.utils.decorators import discover_decorated

from judge_c_construction import toolset
from judge_c_construction.app import db
from judge_c_construction.app.main import create_app


@pytest.fixture
def tools(tmp_path, monkeypatch):
    ws = tmp_path / "workspace"
    ws.mkdir()
    path = tmp_path / "judge_c.db"
    db.init_db(path)
    con = sqlite3.connect(path)
    con.executemany(
        "INSERT INTO rooms (project_id, room_no, name) VALUES (1, ?, 'Exam')",
        [(f"R{i}",) for i in range(600)],
    )
    con.commit()
    con.close()
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    monkeypatch.setenv("JUDGE_C_DB", str(path))
    return toolset.JudgeCTools(vf.ToolsetConfig()), ws, path


def test_exactly_five_tools():
    t = toolset.JudgeCTools(vf.ToolsetConfig())
    names = sorted(getattr(f, "tool_name", None) or f.__name__ for f in discover_decorated(t, "tool"))
    assert names == ["api_get", "api_post", "read_file", "sql_query", "write_file"]


def test_main_guard_present():
    src = open(toolset.__file__, encoding="utf-8").read().rstrip()
    assert src.endswith('if __name__ == "__main__":\n    JudgeCTools.run()')


def test_write_then_read(tools):
    t, ws, _ = tools
    t.write_file("out/answer.json", '{"ok": true}')
    assert (ws / "out" / "answer.json").read_text() == '{"ok": true}'
    assert t.read_file("out/answer.json")["content"] == '{"ok": true}'
    assert t.read_file(str(ws / "out" / "answer.json"))["content"] == '{"ok": true}'


@pytest.mark.parametrize("bad", ["../x.txt", "a/../../x.txt", "/etc/passwd", "/tmp/x.txt", ""])
def test_path_escapes_rejected(tools, bad):
    t, _, _ = tools
    with pytest.raises(ValueError):
        t.read_file(bad)
    with pytest.raises(ValueError):
        t.write_file(bad, "x")


def test_symlink_escape_rejected(tools, tmp_path):
    t, ws, _ = tools
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("truth")
    os.symlink(outside, ws / "link")
    with pytest.raises(ValueError):
        t.read_file("link/secret.txt")
    with pytest.raises(ValueError):
        t.write_file("link/new.txt", "x")
    assert not (outside / "new.txt").exists()


def test_size_caps(tools):
    t, ws, _ = tools
    with pytest.raises(ValueError):
        t.write_file("big.txt", "x" * (1024 * 1024 + 1))
    (ws / "huge.txt").write_text("y" * (300 * 1024))
    got = t.read_file("huge.txt")
    assert len(got["content"]) == 256 * 1024
    assert got["truncated"] is True
    assert t.read_file("missing.txt")["error"] == "not found"


def test_sql_reads_and_caps_rows(tools):
    t, _, _ = tools
    res = t.sql_query("SELECT room_no FROM rooms ORDER BY id")
    assert res["columns"] == ["room_no"]
    assert len(res["rows"]) == 500
    assert res["truncated"] is True
    small = t.sql_query("SELECT count(*) AS n FROM rooms")
    assert small["rows"] == [[600]]
    assert small["truncated"] is False


def test_sql_is_read_only(tools):
    t, _, path = tools
    for stmt in [
        "DELETE FROM rooms",
        "INSERT INTO rooms (project_id, room_no) VALUES (1, 'X')",
        "UPDATE meta SET value='9' WHERE key='version'",
        f"ATTACH DATABASE '{path}' AS other",
        "SELECT 1; DELETE FROM rooms",
    ]:
        with pytest.raises(ValueError):
            t.sql_query(stmt)
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT count(*) FROM rooms").fetchone()[0] == 600
    finally:
        con.close()


def test_sql_runaway_query_stops(tools, monkeypatch):
    t, _, _ = tools
    monkeypatch.setattr(toolset, "SQL_TIME_LIMIT_S", 0.2)
    start = time.monotonic()
    with pytest.raises(ValueError):
        t.sql_query(
            "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT count(*) FROM c"
        )
    assert time.monotonic() - start < 5


@pytest.fixture
def live_api(tmp_path, monkeypatch):
    path = tmp_path / "api.db"
    db.init_db(path)
    con = sqlite3.connect(path)
    con.execute("INSERT INTO submittal_log (id, project_id, number, status) VALUES (1, 1, 'S-001', 'open')")
    con.commit()
    con.close()
    app = create_app(
        db_path=path,
        log_path=tmp_path / "api_log.jsonl",
        page_size_cap=10,
        faults={"seed": 1, "rate": 0.0, "kinds": [429], "retry_after_s": 4, "stale_reads": 0},
    )
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    monkeypatch.setenv("JUDGE_C_API", f"http://127.0.0.1:{port}")
    yield app
    server.should_exit = True
    thread.join(timeout=10)


def test_api_tools_against_live_server(live_api):
    t = toolset.JudgeCTools(vf.ToolsetConfig())
    got = t.api_get("/submittals", {"page": 1})
    assert got["status"] == 200
    assert got["retry_after"] is None
    assert got["body"]["items"][0]["number"] == "S-001"
    posted = t.api_post("/submittals/1/action", {"action": "approve", "reason_code": "complies", "cites": []})
    assert posted["status"] == 200
    assert posted["body"]["status"] == "approved"
    bad = t.api_post("/submittals/1/action", {"action": "approve", "cites": []})
    assert bad["status"] == 422
    assert t.api_get("/submittals/999")["status"] == 404


def test_api_tools_report_retry_after(live_api):
    live_api.state.faults.config.rate = 1.0
    t = toolset.JudgeCTools(vf.ToolsetConfig())
    got = t.api_get("/rfis")
    assert got["status"] == 429
    assert got["retry_after"] == "4"


@pytest.mark.parametrize("bad", ["submittals", "http://example.com/x", "//example.com/x", ""])
def test_api_paths_must_start_with_slash(bad, monkeypatch):
    monkeypatch.setenv("JUDGE_C_API", "http://127.0.0.1:9")
    t = toolset.JudgeCTools(vf.ToolsetConfig())
    with pytest.raises(ValueError):
        t.api_get(bad)
    with pytest.raises(ValueError):
        t.api_post(bad, {})
