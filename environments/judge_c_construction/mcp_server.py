"""A stdio MCP server for the 5 Judge-C tools, in the standard library only.

It speaks newline-delimited JSON-RPC 2.0, the same protocol shape as runners/toy_mcp_server.mjs. The methods are
initialize, notifications/initialized, ping, tools/list and tools/call. Tool code and specs come from tools_core.

With JUDGE_C_MCP_LOG set, the server appends one JSON line per tools/call to that file. Each line holds the tool
name, the sorted argument keys, "ok" or "error" and the elapsed ms. It never holds an argument value.

Usage: python -m judge_c_construction.mcp_server
"""

from __future__ import annotations

import json
import os
import sys
import time
from typing import Any, Callable

from . import tools_core

SERVER_INFO = {"name": "judge-c", "version": "0.1.0"}


def _log_line(entry: dict) -> None:
    path = os.environ.get("JUDGE_C_MCP_LOG")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")


def _tool_result(params: Any, log: Callable[[dict], None]) -> dict:
    params = params if isinstance(params, dict) else {}
    name = params.get("name")
    arguments = params.get("arguments")
    keys = sorted(arguments) if isinstance(arguments, dict) else []
    start = time.monotonic()
    try:
        if not isinstance(name, str):
            raise ValueError("tools/call needs params.name")
        text = json.dumps(tools_core.call(name, arguments))
        error = False
    except Exception as err:  # every tool failure goes back to the agent as a tool error
        text, error = str(err), True
    ms = int((time.monotonic() - start) * 1000)
    log({"tool": name if isinstance(name, str) else None, "arg_keys": keys,
         "status": "error" if error else "ok", "ms": ms})
    return {"content": [{"type": "text", "text": text}], "isError": error}


def handle(msg: Any, log: Callable[[dict], None] = lambda _entry: None) -> dict | None:
    """Return the reply for one message, or None for a notification (a message with no id)."""
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
    has_id = "id" in msg

    def reply(body: dict) -> dict | None:
        return {"jsonrpc": "2.0", "id": msg["id"], **body} if has_id else None

    def fail(code: int, message: str) -> dict | None:
        return reply({"error": {"code": code, "message": message}})

    method = msg.get("method")
    params = msg.get("params")
    if method == "initialize":
        version = params.get("protocolVersion") if isinstance(params, dict) else None
        if not isinstance(version, str) or not version:
            return fail(-32602, "initialize needs params.protocolVersion")
        return reply({"result": {"protocolVersion": version, "capabilities": {"tools": {}},
                                 "serverInfo": SERVER_INFO}})
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return reply({"result": {}})
    if method == "tools/list":
        return reply({"result": {"tools": tools_core.TOOLS}})
    if method == "tools/call":
        result = _tool_result(params, log)
        return reply({"result": result})
    if not has_id:
        return None
    return fail(-32601, f"method not found: {method}")


def serve(stdin, stdout) -> None:
    """Read requests from the binary stdin until EOF and write one reply line per request to stdout."""
    for raw in stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            out: dict | None = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            out = handle(msg, _log_line)
        if out is not None:
            stdout.write(json.dumps(out) + "\n")
            stdout.flush()


def main() -> int:
    serve(sys.stdin.buffer, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
