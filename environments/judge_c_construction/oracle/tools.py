"""ToolClient: the oracle's copy of the 5 agent tools, with retry and a count of every call.

It returns the same dict shapes as toolset.py but doesn't import it, so verifiers stays out of the oracle.
HTTP goes through an injected transport(method, path, params, body) that returns
{"status", "retry_after", "body"}.
"""

from __future__ import annotations

import os
import sqlite3
import time
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from ..app.db import API_ONLY_TABLES, api_only_authorizer, api_only_tables, load_contract, refusal_message
from ..tools_core import host_path_error, is_host_path

ROW_CAP = 500
RETRY_STATUSES = (429, 500, None)

Transport = Callable[[str, str, dict | None, dict | None], dict]


@dataclass
class Call:
    tool: str
    args: dict
    status: Any = None


@dataclass
class ToolClient:
    workspace: Path
    db_path: Path
    transport: Transport
    sleep: Callable[[float], None] = time.sleep
    max_attempts: int = 8
    calls: list[Call] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.workspace = Path(os.path.realpath(self.workspace))
        self.db_path = Path(self.db_path)

    @property
    def count(self) -> int:
        return len(self.calls)

    def _resolve(self, path: str) -> Path:
        if not isinstance(path, str) or not path.strip() or ".." in Path(path).parts:
            raise ValueError(f"bad workspace path {path!r}")
        if is_host_path(path, self.workspace):
            raise ValueError(host_path_error(path))
        real = Path(os.path.realpath(self.workspace / path))
        if real != self.workspace and self.workspace not in real.parents:
            if os.path.isabs(path):
                raise ValueError(host_path_error(path))
            raise ValueError(f"path {path!r} is outside the workspace")
        return real

    def read_file(self, path: str) -> dict:
        self.calls.append(Call("read_file", {"path": path}))
        real = self._resolve(path)
        if not real.is_file():
            return {"path": path, "error": "not found"}
        return {"path": path, "content": real.read_text(encoding="utf-8"), "truncated": False}

    def write_file(self, path: str, content: str) -> dict:
        self.calls.append(Call("write_file", {"path": path}))
        real = self._resolve(path)
        real.parent.mkdir(parents=True, exist_ok=True)
        data = content.encode("utf-8")
        real.write_bytes(data)
        return {"path": path, "bytes": len(data)}

    def sql_query(self, sql: str) -> dict:
        """Run sql read-only. Like tools_core.sql_query, it raises ValueError on a read of an API-only table or of any
        table outside the plan and app tables. A v2 task's API-only tables come from the contract.json beside its DB.
        """
        self.calls.append(Call("sql_query", {"sql": sql}))
        uri = "file:" + urllib.parse.quote(str(self.db_path)) + "?mode=ro"
        contract = load_contract(self.db_path)
        blocked = API_ONLY_TABLES if contract is None else api_only_tables(contract)
        con = sqlite3.connect(uri, uri=True, timeout=5)
        denied: list[str] = []
        con.set_authorizer(api_only_authorizer(denied, blocked))
        try:
            cur = con.execute(sql)
            columns = [d[0] for d in cur.description or []]
            rows = cur.fetchmany(ROW_CAP + 1)
        except sqlite3.DatabaseError as err:
            if denied:
                raise ValueError(refusal_message(denied[0], blocked)) from err
            raise
        finally:
            con.close()
        return {"columns": columns, "rows": [list(r) for r in rows[:ROW_CAP]],
                "row_count": min(len(rows), ROW_CAP), "truncated": len(rows) > ROW_CAP}

    def rows(self, sql: str) -> list[dict]:
        """Run sql_query and return the rows as dicts keyed by column name."""
        out = self.sql_query(sql)
        if out["truncated"]:
            raise RuntimeError("sql_query hit the row cap; page the query")
        return [dict(zip(out["columns"], r)) for r in out["rows"]]

    def _http(self, tool: str, method: str, path: str, params: dict | None, body: dict | None) -> dict:
        result: dict = {"status": None, "retry_after": None, "body": None}
        for _ in range(self.max_attempts):
            result = self.transport(method, path, params, body)
            self.calls.append(Call(tool, {"path": path, "params": dict(params) if params else None},
                                   result.get("status")))
            if result.get("status") not in RETRY_STATUSES:
                return result
            try:
                wait = float(result.get("retry_after") or 1)
            except (TypeError, ValueError):
                wait = 1.0
            self.sleep(wait)
        return result

    def api_get(self, path: str, params: dict | None = None) -> dict:
        return self._http("api_get", "GET", path, params, None)

    def api_post(self, path: str, body: dict | None = None) -> dict:
        return self._http("api_post", "POST", path, None, body if body is not None else {})

    def api_rows(self, path: str) -> list[dict]:
        """GET every page of a list route, from page 1 until next_page is null, and return all items."""
        out, page = [], 1
        while page:
            got = self.api_get(path, {"page": page})
            if got.get("status") != 200 or not isinstance(got.get("body"), dict):
                raise RuntimeError(f"GET {path} page {page} failed: {got}")
            out += got["body"]["items"]
            page = got["body"].get("next_page")
        return out


def governing(spec: list[dict], addenda: list[dict]) -> dict[tuple[str, str, str], str]:
    """Map (section, item, param) to its governing value: the spec_reqs value, then each addendum in issue order.

    A later addendum governs over an earlier one and over the spec row, as the hidden-rule precedence row states.
    An addendum with a scope applies only to the targets it lists, so governing() skips it and apply_scope()
    adds it per target.
    """
    out = {(r["section"], r["item"], r["param"]): r["value"] for r in spec}
    for a in sorted(addenda, key=lambda r: (r["issued_date"] or "", r["id"])):
        if a.get("scope"):
            continue
        out[(a["section"], a["item"], a["param"])] = a["value"]
    return out


def scope_names(scope: str | None) -> list[str]:
    """The sheets, rooms or doors a scope such as 'sheets: A-104, A-109' lists."""
    _kind, _sep, names = (scope or "").partition(":")
    return [n.strip() for n in names.split(",") if n.strip()]


def apply_scope(gov: dict, addenda: list[dict], target: str) -> dict:
    """Return gov with every scoped addendum that lists target applied on top, in issue order."""
    out = dict(gov)
    for a in sorted(addenda, key=lambda r: (r["issued_date"] or "", r["id"])):
        if a.get("scope") and target in scope_names(a["scope"]):
            out[(a["section"], a["item"], a["param"])] = a["value"]
    return out


def renumber(room: str, rows: list[dict]) -> str:
    """Follow room_renumbering from room to its current number. Each row maps old_room_no to new_room_no."""
    step = {r["old_room_no"]: r["new_room_no"] for r in rows}
    seen = set()
    while room in step and room not in seen:
        seen.add(room)
        room = step[room]
    return room


def drawn(key: str, schedule, sheet: dict):
    """The governing sheet's value for key, or the schedule's value when the sheet doesn't list key."""
    return sheet.get(key, schedule)
