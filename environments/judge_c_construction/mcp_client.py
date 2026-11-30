"""McpToolClient: the oracle's ToolClient with all 5 tools sent through an mcp_server.py subprocess.

The client keeps the base class's retry loop and call records, so call counts match ToolClient exactly.
A tool error from the server raises ValueError, the same as JudgeCTools raising inside verifiers.
An on_call callback sees every tools/call, retries included, before any error is raised.

The replay command drives one server for a claude stand-in that calls no model:
    python -m judge_c_construction.mcp_client replay --mode oracle|noop --template T01
It reads {"prompt", "argv", "env"} from stdin, prints {"tools": [...]} and then one JSON line per tool call.
The oracle mode solves the task with the oracle. The noop mode makes no tool call.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

from .oracle.tools import Call, ToolClient

PROTOCOL_VERSION = "2025-06-18"
CLIENT_INFO = {"name": "judge-c-oracle", "version": "0.1.0"}
STDERR_TAIL = 800
REPLAY_MODES = ("oracle", "noop")
ToolCallback = Callable[[str, dict, str, bool], None]


class McpToolClient(ToolClient):
    """A ToolClient whose read_file, write_file, sql_query, api_get and api_post run on an MCP server."""

    def __init__(
        self,
        argv: list[str],
        workspace,
        db_path,
        env: dict | None = None,
        sleep: Callable[[float], None] = time.sleep,
        max_attempts: int = 8,
        timeout_s: float = 60.0,
        on_call: ToolCallback | None = None,
    ) -> None:
        self.argv = list(argv)
        self.on_call = on_call
        self.timeout_s = timeout_s
        self._next_id = 0
        self._lines: queue.Queue = queue.Queue()
        self._stderr = tempfile.TemporaryFile()
        self._proc = subprocess.Popen(
            self.argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self._stderr, env=env
        )
        self._reader = threading.Thread(target=self._read_stdout, daemon=True)
        self._reader.start()
        super().__init__(Path(workspace), Path(db_path), self._transport, sleep, max_attempts)
        try:
            self._request("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                                         "clientInfo": CLIENT_INFO})
            self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            self.close()
            raise

    def _read_stdout(self) -> None:
        for line in self._proc.stdout:
            self._lines.put(line)
        self._lines.put(None)

    def _stderr_tail(self) -> str:
        self._stderr.seek(0)
        return self._stderr.read().decode("utf-8", "replace")[-STDERR_TAIL:]

    def _send(self, msg: dict) -> None:
        try:
            self._proc.stdin.write(json.dumps(msg).encode("utf-8") + b"\n")
            self._proc.stdin.flush()
        except (BrokenPipeError, OSError, ValueError) as err:
            raise RuntimeError(f"MCP server is not running: {err}; stderr: {self._stderr_tail()}") from err

    def _request(self, method: str, params: dict) -> dict:
        self._next_id += 1
        want = self._next_id
        self._send({"jsonrpc": "2.0", "id": want, "method": method, "params": params})
        deadline = time.monotonic() + self.timeout_s
        while True:
            left = deadline - time.monotonic()
            try:
                line = self._lines.get(timeout=max(left, 0.0))
            except queue.Empty:
                raise RuntimeError(f"MCP server gave no reply to {method} in {self.timeout_s} s; "
                                   f"stderr: {self._stderr_tail()}") from None
            if line is None:
                raise RuntimeError(f"MCP server exited during {method}; stderr: {self._stderr_tail()}")
            reply = json.loads(line)
            if reply.get("id") != want:
                continue
            if "error" in reply:
                raise RuntimeError(f"MCP {method} failed: {reply['error']}")
            return reply["result"]

    def _tool(self, name: str, arguments: dict) -> Any:
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        text = result["content"][0]["text"]
        if self.on_call is not None:
            self.on_call(name, arguments, text, bool(result.get("isError")))
        if result.get("isError"):
            raise ValueError(text)
        return json.loads(text)

    def list_tools(self) -> list[dict]:
        """The server's tools/list reply: one spec dict per tool."""
        return self._request("tools/list", {})["tools"]

    def _transport(self, method: str, path: str, params: dict | None, body: dict | None) -> dict:
        if method == "GET":
            args: dict = {"path": path}
            if params is not None:
                args["params"] = params
            return self._tool("api_get", args)
        return self._tool("api_post", {"path": path, "body": body if body is not None else {}})

    def read_file(self, path: str) -> dict:
        self.calls.append(Call("read_file", {"path": path}))
        return self._tool("read_file", {"path": path})

    def write_file(self, path: str, content: str) -> dict:
        self.calls.append(Call("write_file", {"path": path}))
        return self._tool("write_file", {"path": path, "content": content})

    def sql_query(self, sql: str) -> dict:
        self.calls.append(Call("sql_query", {"sql": sql}))
        return self._tool("sql_query", {"sql": sql})

    def close(self) -> None:
        if self._proc.poll() is None:
            try:
                self._proc.stdin.close()
            except OSError:
                pass
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=5)
        self._reader.join(timeout=5)
        if self._proc.stdout:
            self._proc.stdout.close()
        self._stderr.close()

    def __enter__(self) -> McpToolClient:
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


def _emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def replay(mode: str, template: str, request: dict) -> int:
    """Run one oracle or noop session against the server in request["argv"] and print each call as JSON."""
    from .oracle import solve
    from .taskset import CONTAINER_DB

    argv = request["argv"]
    if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
        raise ValueError("replay needs argv, a non-empty list of strings")
    env = {**os.environ, **(request.get("env") or {})}
    count = 0

    def on_call(name: str, arguments: dict, text: str, is_error: bool) -> None:
        nonlocal count
        count += 1
        _emit({"call": count, "name": name, "arguments": arguments, "text": text, "isError": is_error})

    with tempfile.TemporaryDirectory(prefix="judge-c-replay-") as tmp:
        # task_prompt reads task.json beside the workspace, so the prompt goes there.
        root = Path(tmp)
        (root / "workspace").mkdir()
        (root / "task.json").write_text(json.dumps({"prompt": request.get("prompt", "")}), encoding="utf-8")
        with McpToolClient(argv, root / "workspace", CONTAINER_DB, env=env, on_call=on_call) as client:
            _emit({"tools": [t["name"] for t in client.list_tools()]})
            if mode == "oracle":
                solve(template, client)
    _emit({"done": True, "calls": count})
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m judge_c_construction.mcp_client")
    sub = parser.add_subparsers(dest="command", required=True)
    rep = sub.add_parser("replay", help="drive one MCP server with the oracle or with no call")
    rep.add_argument("--mode", required=True, choices=REPLAY_MODES)
    rep.add_argument("--template", required=True)
    args = parser.parse_args(argv)
    try:
        request = json.loads(sys.stdin.read())
        return replay(args.mode, args.template, request)
    except Exception as err:  # noqa: BLE001 - the stand-in reads the reason from stderr
        print(f"mcp_client replay: {type(err).__name__}: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
