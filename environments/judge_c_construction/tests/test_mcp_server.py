"""MCP server tests: the stdlib stdio server, parity with JudgeCTools, and the oracle through McpToolClient."""

import asyncio
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import tomllib
from pathlib import Path

import pytest
import uvicorn
import verifiers.v1 as vf

from judge_c_construction import grader, tools_core, toolset
from judge_c_construction.app.main import create_app
from judge_c_construction.generator import generate
from judge_c_construction.generator.replacements import replaced
from judge_c_construction.mcp_client import McpToolClient
from judge_c_construction.oracle import solve
from judge_c_construction.oracle.manifest import TEMPLATES, slots

PKG = Path(tools_core.__file__).resolve().parent
NAMES = ["read_file", "write_file", "sql_query", "api_get", "api_post"]
PROTOCOL = "2025-06-18"
NO_FAULTS = {"seed": 1, "rate": 0.0, "kinds": [429], "retry_after_s": 1, "stale_reads": 0}
RUNNER = (
    "import runpy, sys; sys.path.insert(0, sys.argv[1]); "
    "runpy.run_module('judge_c_construction.mcp_server', run_name='__main__', alter_sys=True)"
)


def _stdlib_root(tmp_path: Path) -> Path:
    """Copy the 2 stdlib modules into a namespace package with no __init__.py, like /opt in the container.

    The image ships app/ beside them, and tools_core imports API_ONLY_TABLES from app/db.py, so the copy
    carries app/__init__.py and app/db.py too.
    """
    root = tmp_path / "opt"
    pkg = root / "judge_c_construction"
    (pkg / "app").mkdir(parents=True)
    for name in ("tools_core.py", "mcp_server.py"):
        shutil.copy(PKG / name, pkg / name)
    for name in ("__init__.py", "db.py"):
        shutil.copy(PKG / "app" / name, pkg / "app" / name)
    return root


def _argv(root: Path) -> list[str]:
    return [sys.executable, "-I", "-S", "-c", RUNNER, str(root)]


class _Live:
    """A uvicorn copy of the app on a free localhost port, run in a daemon thread."""

    def __init__(self, db_path: Path, log_path: Path, page_size: int, faults: dict):
        app = create_app(db_path=db_path, log_path=log_path, page_size_cap=page_size, faults=faults)
        self.server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning"))
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def __enter__(self) -> str:
        self.thread.start()
        deadline = time.monotonic() + 10
        while not self.server.started:
            assert time.monotonic() < deadline
            time.sleep(0.05)
        port = self.server.servers[0].sockets[0].getsockname()[1]
        return f"http://127.0.0.1:{port}"

    def __exit__(self, *_exc) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=10)


def _live_app(task_dir: Path, faults: dict | None = None) -> _Live:
    task = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    if faults is None:
        faults = json.loads((task_dir / "faults.json").read_text(encoding="utf-8"))
    return _Live(task_dir / "judge_c.db", task_dir / "api_log.jsonl", task["page_size"], faults)


def _public_slot(template: str) -> tuple[str, int]:
    for t, _slot, tier, split, seed in slots():
        if t == template and split == "public":
            return tier, replaced(t, tier, seed)
    raise AssertionError(f"no public slot for {template}")


class _Session:
    """A raw line-protocol session with one mcp_server.py subprocess."""

    def __init__(self, argv: list[str], env: dict | None = None):
        self.proc = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env
        )
        self.next_id = 0

    def send_line(self, line: str) -> None:
        self.proc.stdin.write(line.encode("utf-8") + b"\n")
        self.proc.stdin.flush()

    def read(self) -> dict:
        line = self.proc.stdout.readline()
        assert line, self.proc.stderr.read().decode("utf-8", "replace")
        return json.loads(line)

    def request(self, method: str, params: dict | None = None) -> dict:
        self.next_id += 1
        msg = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        if params is not None:
            msg["params"] = params
        self.send_line(json.dumps(msg))
        reply = self.read()
        assert reply["id"] == self.next_id
        return reply

    def call(self, name: str, arguments: dict) -> dict:
        return self.request("tools/call", {"name": name, "arguments": arguments})["result"]

    def close(self) -> int:
        self.proc.stdin.close()
        code = self.proc.wait(timeout=10)
        self.proc.stdout.close()
        self.proc.stderr.close()
        return code


def _init(session: _Session) -> dict:
    reply = session.request("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                           "clientInfo": {"name": "test", "version": "0"}})
    session.send_line(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    return reply


def _sdk_tools() -> list[dict]:
    """List JudgeCTools through the same MCP SDK server verifiers uses, in the JSON form a client sees."""
    from mcp.server.mcpserver import MCPServer

    server = MCPServer("x")
    toolset.JudgeCTools(vf.ToolsetConfig()).register(server)
    return [t.model_dump(by_alias=True, exclude_none=True) for t in asyncio.run(server.list_tools())]


def test_stdlib_server_lists_exactly_five_tools(tmp_path):
    session = _Session(_argv(_stdlib_root(tmp_path)))
    init = _init(session)["result"]
    assert init["protocolVersion"] == PROTOCOL
    assert init["capabilities"] == {"tools": {}}
    assert init["serverInfo"]["name"] == "judge-c"
    assert session.request("ping")["result"] == {}
    listed = session.request("tools/list")["result"]["tools"]
    assert [t["name"] for t in listed] == NAMES
    assert session.request("resources/list")["error"]["code"] == -32601
    session.send_line("{not json")
    bad = session.read()
    assert bad["id"] is None
    assert bad["error"]["code"] == -32700
    assert session.request("initialize", {})["error"]["code"] == -32602
    assert session.close() == 0


def test_tool_specs_match_judge_c_tools(tmp_path):
    session = _Session(_argv(_stdlib_root(tmp_path)))
    _init(session)
    listed = session.request("tools/list")["result"]["tools"]
    assert session.close() == 0
    assert listed == tools_core.TOOLS
    sdk = {t["name"]: t for t in _sdk_tools()}
    assert sorted(sdk) == sorted(NAMES)
    for spec in listed:
        assert spec["description"] == sdk[spec["name"]]["description"]
        assert spec["inputSchema"] == sdk[spec["name"]]["inputSchema"]


def _mcp_value(result: dict):
    assert result["isError"] is False, result
    return json.loads(result["content"][0]["text"])


def test_parity_with_judge_c_tools(tmp_path, monkeypatch):
    tier, seed = _public_slot("T02")
    a = generate("T02", seed, tier, tmp_path / "a")
    b = generate("T02", seed, tier, tmp_path / "b")
    log = Path(os.environ.get("JUDGE_C_MCP_LOG") or tmp_path / "mcp-log.jsonl")
    before = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    marker = "parity-body-7f3"
    big = "x" * (1024 * 1024 + 1)
    with _live_app(a, NO_FAULTS) as url_a, _live_app(b, NO_FAULTS) as url_b:
        monkeypatch.setenv("JUDGE_C_WORKSPACE", str(a / "workspace"))
        monkeypatch.setenv("JUDGE_C_DB", str(a / "judge_c.db"))
        monkeypatch.setenv("JUDGE_C_API", url_a)
        env = {"PATH": os.environ.get("PATH", ""), "JUDGE_C_WORKSPACE": str(b / "workspace"),
               "JUDGE_C_DB": str(b / "judge_c.db"), "JUDGE_C_API": url_b, "JUDGE_C_MCP_LOG": str(log)}
        direct = toolset.JudgeCTools(vf.ToolsetConfig())
        session = _Session(_argv(_stdlib_root(tmp_path)), env)
        _init(session)

        con = sqlite3.connect(a / "judge_c.db")
        first_id = con.execute("SELECT id FROM submittal_log ORDER BY id LIMIT 1").fetchone()[0]
        con.close()
        sql = "SELECT * FROM submittal_log ORDER BY id"
        action = {"action": "approve", "reason_code": "complies", "cites": []}
        script = [
            ("write_file", {"path": "mcp/parity.txt", "content": marker}),
            ("read_file", {"path": "mcp/parity.txt"}),
            ("sql_query", {"sql": sql}),
            ("api_get", {"path": "/submittals", "params": {"page": 1}}),
            ("api_post", {"path": f"/submittals/{first_id}/action", "body": action}),
        ]
        for name, args in script:
            want = json.loads(json.dumps(getattr(direct, name)(**args)))
            assert _mcp_value(session.call(name, args)) == want, name
        assert (b / "workspace" / "mcp" / "parity.txt").read_text(encoding="utf-8") == marker

        errors = [
            ("read_file", {"path": "../x.txt"}),
            ("write_file", {"path": "big.txt", "content": big}),
            ("sql_query", {"sql": "DELETE FROM submittal_log"}),
            ("api_get", {"path": "submittals"}),
            ("api_post", {"path": "http://example.com/x", "body": {}}),
        ]
        for name, args in errors:
            with pytest.raises(ValueError) as err:
                getattr(direct, name)(**args)
            got = session.call(name, args)
            assert got["isError"] is True, name
            assert got["content"][0]["text"] == str(err.value), name
        assert session.close() == 0

    lines = log.read_text(encoding="utf-8").splitlines()
    new = lines[len(before):]
    assert len(new) == 10
    entries = [json.loads(line) for line in new]
    for entry in entries:
        assert set(entry) == {"tool", "arg_keys", "status", "ms"}
    assert [e["tool"] for e in entries] == [n for n, _ in script] + [n for n, _ in errors]
    assert [e["status"] for e in entries] == ["ok"] * 5 + ["error"] * 5
    text = "\n".join(new)
    for secret in ("parity.txt", marker, "DELETE", "example.com"):
        assert secret not in text


@pytest.mark.parametrize("template", TEMPLATES)
def test_oracle_through_mcp_grades_full(tmp_path, template):
    tier, seed = _public_slot(template)
    task_dir = generate(template, seed, tier, tmp_path / "task")
    root = _stdlib_root(tmp_path)
    with _live_app(task_dir) as url:
        env = {"PATH": os.environ.get("PATH", ""), "JUDGE_C_WORKSPACE": str(task_dir / "workspace"),
               "JUDGE_C_DB": str(task_dir / "judge_c.db"), "JUDGE_C_API": url}
        with McpToolClient(_argv(root), task_dir / "workspace", task_dir / "judge_c.db", env=env,
                           sleep=lambda _s: None) as client:
            trace = solve(template, client)
    assert trace.count > 0
    assert grader.grade(task_dir)["score"] == 1.0


def test_wheel_includes_mcp_modules():
    data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
    only = data["tool"]["hatch"]["build"]["targets"]["wheel"]["only-include"]
    for name in ("tools_core.py", "mcp_server.py", "mcp_client.py"):
        assert name in only


def _package_imports(path: Path) -> set[str]:
    """Top-level judge_c_construction names that one source file imports, at any depth in the file."""
    import ast

    here = list(path.relative_to(PKG).parts[:-1])
    out = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            parts = [a.name.split(".") for a in node.names]
            out |= {p[1] for p in parts if p[0] == "judge_c_construction" and len(p) > 1}
        elif isinstance(node, ast.ImportFrom):
            module = node.module
            if node.level:
                base = here[:len(here) - (node.level - 1)]
            elif module and module.split(".")[0] == "judge_c_construction":
                base, module = [], ".".join(module.split(".")[1:]) or None
            else:
                continue
            names = [base + module.split(".")] if module else [base + [a.name] for a in node.names]
            out |= {n[0] for n in names if n}
    return out


def test_wheel_includes_every_imported_module():
    """Every package module that __init__, taskset or any shipped file imports is in the wheel's only-include."""
    data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
    only = set(data["tool"]["hatch"]["build"]["targets"]["wheel"]["only-include"])

    def entry_of(name):
        return f"{name}.py" if (PKG / f"{name}.py").is_file() else name if (PKG / name).is_dir() else None

    seen, todo = set(), ["__init__.py", "taskset.py", *only]
    while todo:
        entry = todo.pop()
        if entry in seen:
            continue
        seen.add(entry)
        files = [PKG / entry] if entry.endswith(".py") else sorted((PKG / entry).rglob("*.py"))
        todo += [e for f in files for e in map(entry_of, _package_imports(f)) if e]
    assert sorted(seen - only) == []
    assert {"grader_v2.py", "v2_templates.py"} <= seen


HOST_PATHS = ["C:/Users/x/stage-1/answer.json", "C:\\Users\\x\\answer.json", "/mnt/c/Users/x/answer.json"]


def test_host_paths_are_refused_with_the_workspace_form(tmp_path, monkeypatch):
    """A host path to write_file or read_file gets an error naming 'answer.json' and writes nothing."""
    from judge_c_construction.oracle.tools import ToolClient

    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "keep.txt").write_text("kept", encoding="utf-8")
    before = sorted(ws.rglob("*"))
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    client = ToolClient(ws, tmp_path / "none.db", transport=lambda *_a: {"status": 404})
    calls = [(name, args) for path in HOST_PATHS
             for name, args in (("write_file", {"path": path, "content": "{}"}), ("read_file", {"path": path}))]
    for name, args in calls:
        for target in (tools_core, client):
            with pytest.raises(ValueError) as err:
                getattr(target, name)(**args)
            assert "'answer.json'" in str(err.value), (name, args["path"], str(err.value))
    env = {"PATH": os.environ.get("PATH", ""), "JUDGE_C_WORKSPACE": str(ws),
           "JUDGE_C_DB": str(tmp_path / "none.db"), "JUDGE_C_API": "http://127.0.0.1:9"}
    session = _Session(_argv(_stdlib_root(tmp_path)), env)
    _init(session)
    for name, args in calls:
        got = session.call(name, args)
        assert got["isError"] is True, (name, args["path"])
        assert "'answer.json'" in got["content"][0]["text"], (name, args["path"])
    assert session.close() == 0
    assert sorted(ws.rglob("*")) == before
    assert tools_core.write_file("/".join((str(ws), "inside.txt")), "ok")["bytes"] == 2


SCHEME_AND_TILDE_PATHS = ["file:///mnt/c/x/answer.json", "~/answer.json", "file:answer.json", "~"]


def test_scheme_and_tilde_paths_are_refused(tmp_path, monkeypatch):
    """A URI scheme or a leading ~ gets the host-path error naming 'answer.json' and writes nothing."""
    from judge_c_construction.oracle.tools import ToolClient

    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "keep.txt").write_text("kept", encoding="utf-8")
    before = sorted(ws.rglob("*"))
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    client = ToolClient(ws, tmp_path / "none.db", transport=lambda *_a: {"status": 404})
    calls = [(name, args) for path in SCHEME_AND_TILDE_PATHS
             for name, args in (("write_file", {"path": path, "content": "{}"}), ("read_file", {"path": path}))]
    for name, args in calls:
        for target in (tools_core, client):
            with pytest.raises(ValueError) as err:
                getattr(target, name)(**args)
            assert "is a host path" in str(err.value), (name, args["path"], str(err.value))
            assert "'answer.json'" in str(err.value), (name, args["path"], str(err.value))
    env = {"PATH": os.environ.get("PATH", ""), "JUDGE_C_WORKSPACE": str(ws),
           "JUDGE_C_DB": str(tmp_path / "none.db"), "JUDGE_C_API": "http://127.0.0.1:9"}
    session = _Session(_argv(_stdlib_root(tmp_path)), env)
    _init(session)
    for name, args in calls:
        got = session.call(name, args)
        assert got["isError"] is True, (name, args["path"])
        assert "is a host path" in got["content"][0]["text"], (name, args["path"])
        assert "'answer.json'" in got["content"][0]["text"], (name, args["path"])
    assert session.close() == 0
    assert sorted(ws.rglob("*")) == before


# The 7 inputs of U52 review finding L2, then a padded absolute path, which nests in the workspace the same way.
HIDDEN_HOST_PATHS = [" file:///x/answer.json", " ~/answer.json", "vscode-file://x/answer.json",
                     "git+file:///x/answer.json", "./~/answer.json", "./C:/x/answer.json", "$HOME/answer.json",
                     " /mnt/c/x/answer.json"]


def _three_targets(tmp_path: Path, ws: Path):
    """tools_core, the oracle's ToolClient and a stdio session, all on one workspace."""
    from judge_c_construction.oracle.tools import ToolClient

    client = ToolClient(ws, tmp_path / "none.db", transport=lambda *_a: {"status": 404})
    env = {"PATH": os.environ.get("PATH", ""), "JUDGE_C_WORKSPACE": str(ws),
           "JUDGE_C_DB": str(tmp_path / "none.db"), "JUDGE_C_API": "http://127.0.0.1:9"}
    session = _Session(_argv(_stdlib_root(tmp_path)), env)
    _init(session)
    return client, session


def test_u53_hidden_host_paths_are_refused_and_write_nothing(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "keep.txt").write_text("kept", encoding="utf-8")
    before = sorted(ws.rglob("*"))
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    client, session = _three_targets(tmp_path, ws)
    missed = []

    def check(target, name, path, refused, text):
        if not refused or "is a host path" not in text or "'answer.json'" not in text:
            missed.append((target, name, path, "REFUSED" if refused else "DID NOT RAISE", text))
        if sorted(ws.rglob("*")) != before:
            missed.append((target, name, path, "the workspace changed"))

    for path in HIDDEN_HOST_PATHS:
        for name, args in (("write_file", {"path": path, "content": "{}"}), ("read_file", {"path": path})):
            for label, target in (("tools_core", tools_core), ("ToolClient", client)):
                try:
                    result = getattr(target, name)(**args)
                except ValueError as err:
                    check(label, name, path, True, str(err))
                else:
                    check(label, name, path, False, str(result))
            got = session.call(name, args)
            check("stdio", name, path, got["isError"] is True, got["content"][0]["text"])
    assert session.close() == 0
    assert missed == []


def test_u53_relative_and_workspace_absolute_paths_still_write(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    client, session = _three_targets(tmp_path, ws)
    for path, file in (("notes/answer.json", ws / "notes" / "answer.json"),
                       ("./notes/answer.json", ws / "notes" / "answer.json"),
                       ("answer.json", ws / "answer.json"), (str(ws / "abs.json"), ws / "abs.json")):
        for label in ("tools_core", "ToolClient", "stdio"):
            args = {"path": path, "content": f"{label} {path}"}
            if label == "stdio":
                session_result = session.call("write_file", args)
                assert session_result["isError"] is False, (path, session_result)
            else:
                (tools_core if label == "tools_core" else client).write_file(**args)
            assert file.read_text(encoding="utf-8") == args["content"], (label, path)
    assert session.close() == 0


def _check_refused(tmp_path: Path, ws: Path, hints: dict[str, str]) -> list:
    """Every way a path in hints misses the host-path error, misses its hint or changes the workspace tree."""
    (ws / "keep.txt").write_text("kept", encoding="utf-8")
    before = sorted(ws.rglob("*"))
    client, session = _three_targets(tmp_path, ws)
    missed = []

    def check(target, name, path, refused, text):
        if not refused or "is a host path" not in text or not text.endswith(f"such as {hints[path]!r}"):
            missed.append((target, name, path, "REFUSED" if refused else "DID NOT RAISE", text))
        if sorted(ws.rglob("*")) != before:
            missed.append((target, name, path, "the workspace changed"))

    for path in hints:
        for name, args in (("write_file", {"path": path, "content": "{}"}), ("read_file", {"path": path})):
            for label, target in (("tools_core", tools_core), ("ToolClient", client)):
                try:
                    result = getattr(target, name)(**args)
                except ValueError as err:
                    check(label, name, path, True, str(err))
                except OSError as err:
                    check(label, name, path, False, repr(err))
                else:
                    check(label, name, path, False, str(result))
            got = session.call(name, args)
            check("stdio", name, path, got["isError"] is True, got["content"][0]["text"])
    assert session.close() == 0
    assert (ws / "keep.txt").read_text(encoding="utf-8") == "kept"
    return missed


# U54: the guard reads past the workspace root, and knows %NAME%, $env: and an absolute root behind './'.
def test_u54_workspace_prefix_env_and_nested_absolute_paths_are_refused(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    prefix = [f"{ws}/{rest}/answer.json" for rest in ("~", "C:/x", "$HOME", "${HOME}", "file:/x", "%TEMP%")]
    prefix += [f"/{ws}/~/answer.json", f"{ws}/./~/answer.json", "/workspace/~/answer.json"]
    percent = ["%TEMP%/answer.json", "./%TEMP%/answer.json", "%HOMEDRIVE%%HOMEPATH%/answer.json", "%TEMP%"]
    env = ["$env:TEMP/answer.json", "$Env:TEMP/answer.json", "${env:TEMP}/answer.json",
           f"{ws}/$env:TEMP/answer.json"]
    nested = [".//workspace/answer.json", f"./{ws}/answer.json", f"././{ws}/answer.json", f"{ws}/{ws}/answer.json"]
    paths = prefix + percent + env + nested
    assert _check_refused(tmp_path, ws, dict.fromkeys(paths, "answer.json")) == []


def test_u54_a_symlinked_workspace_prefix_is_refused(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    link = tmp_path / "link"
    link.symlink_to(ws, target_is_directory=True)
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(link))
    for path in (f"{link}/~/answer.json", f"{ws}/~/answer.json", f"./{link}/answer.json"):
        with pytest.raises(ValueError, match="is a host path"):
            tools_core.write_file(path, "{}")
    assert list(ws.iterdir()) == []
    assert tools_core.write_file(f"{link}/answer.json", "{}")["bytes"] == 2
    assert (ws / "answer.json").read_text(encoding="utf-8") == "{}"


def test_u54_dollar_names_write_normally(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    client, session = _three_targets(tmp_path, ws)
    files = {"$draft.json": "$draft.json", "$100-quote.txt": "$100-quote.txt", "${x}.txt": "${x}.txt",
             "notes/$draft.json": "notes/$draft.json", f"{ws}/$draft.json": "$draft.json",
             f"{ws}//answer.json": "answer.json", ".//notes/answer.json": "notes/answer.json",
             "100%.txt": "100%.txt", f"{ws}/workspace/answer.json": "workspace/answer.json"}
    missed = []
    for path, rel in files.items():
        for label in ("tools_core", "ToolClient", "stdio"):
            text = f"{label} {path}"
            write, read = {"path": path, "content": text}, {"path": path}
            if label == "stdio":
                wrote, got = session.call("write_file", write), session.call("read_file", read)
                if wrote["isError"] or got["isError"]:
                    missed.append((label, path, wrote["content"][0]["text"]))
                    continue
                content = json.loads(got["content"][0]["text"])["content"]
            else:
                target = tools_core if label == "tools_core" else client
                try:
                    target.write_file(**write)
                    content = target.read_file(**read)["content"]
                except ValueError as err:
                    missed.append((label, path, str(err)))
                    continue
            if content != text or (ws / rel).read_text(encoding="utf-8") != text:
                missed.append((label, path, content))
    assert session.close() == 0
    assert missed == []
    written = sorted(p.relative_to(ws).as_posix() for p in ws.rglob("*") if p.is_file())
    assert written == sorted(set(files.values()))


def test_u54_slashless_refused_path_hints_answer_json(tmp_path, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(ws))
    hints = dict.fromkeys(("$HOME", "%TEMP%", "~", "C:report.json", "file:notes.txt"), "answer.json")
    hints |= {"C:/x/$draft.json": "$draft.json", "C:\\x\\report.json": "report.json", f"{ws}/$HOME": "answer.json"}
    assert _check_refused(tmp_path, ws, hints) == []
