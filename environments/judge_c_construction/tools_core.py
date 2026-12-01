"""The 5 Judge-C agent tools, with their names, descriptions and input schemas, in the standard library only.

toolset.py wraps these functions as a verifiers Toolset, and mcp_server.py serves them over stdio MCP.
Both harnesses therefore run the same code. Each function reads its environment at call time.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

from .app.db import API_ONLY_TABLES, api_only_authorizer, api_only_tables, load_contract, refusal_message

READ_CAP = 256 * 1024
WRITE_CAP = 1024 * 1024
ROW_CAP = 500
SQL_TIME_LIMIT_S = 5.0
HTTP_TIMEOUT_S = 30.0
DEFAULT_WORKSPACE = "/workspace"
DEFAULT_DB = "/var/lib/judge-c/judge_c.db"
DEFAULT_API = "http://127.0.0.1:8000"
HOST_PREFIX = re.compile(
    r"\w[\w+.-]*:|~|\$\{?env:"
    r"|(?:\$(?:\w+|\{\w+\}))+(?=/|\Z)"
    r"|(?:%[A-Za-z_][\w()]*%)+(?=/|\Z)",
    re.IGNORECASE,
)


def _workspace() -> Path:
    return Path(os.path.realpath(os.environ.get("JUDGE_C_WORKSPACE", DEFAULT_WORKSPACE)))


def _roots(root: Path) -> list[str]:
    """Every absolute spelling of the workspace root: root itself, /workspace and the JUDGE_C_WORKSPACE value."""
    named = (str(root), DEFAULT_WORKSPACE, os.environ.get("JUDGE_C_WORKSPACE", DEFAULT_WORKSPACE))
    return [r for r in ("/" + n.strip("/") for n in named) if r != "/"]


def _below_root(path: str, roots: list[str]) -> str | None:
    """The part of an absolute path below a workspace root ('' for the root itself), or None outside every root."""
    norm = "/" + posixpath.normpath(path).lstrip("/")
    for root in roots:
        if norm == root or norm.startswith(root + "/"):
            return norm[len(root) + 1:]
    return None


def _nests_root(path: str, roots: list[str]) -> bool:
    """True for a root spelled after './' or after another root, as in './/workspace/answer.json'."""
    for at in (m.start() for m in re.finditer("//", path)):
        head = path[:at]
        at_top = head and (posixpath.normpath(head) == "." or _below_root(head, roots) == "")
        if at_top and _below_root(path[at:], roots) is not None:
            return True
    return False


def is_host_path(path: str, root: Path) -> bool:
    """True for a host path, which never names a file in the workspace at root.

    A host path starts with a drive letter, a URI scheme such as file: or git+file:, a ~ or a $env: name, or it
    holds a backslash. A first segment made only of $NAME, ${NAME} or %NAME% variables marks one too, so
    $draft.json and 100%.txt stay workspace names. HOST_PREFIX matches a drive letter such as C: too. The check
    reads the stripped and normalized path below the workspace root, so ' ~/answer.json', './C:/x/answer.json'
    and '/workspace/~/answer.json' can't hide the prefix. An absolute path behind a space, or a workspace root
    behind ./ or another root, is a host path too, since it would nest in the workspace.
    """
    text = path.strip()
    norm = posixpath.normpath(text).strip()
    hidden_abs = norm.startswith("/") and not path.startswith("/")
    roots = _roots(root)
    rel = (_below_root(norm, roots) if norm.startswith("/") else None) or norm
    return hidden_abs or bool(HOST_PREFIX.match(rel)) or _nests_root(text, roots) or "\\" in path


def host_path_error(path: str) -> str:
    """The error for a host path. It names a workspace-relative form: the path's last component.

    The form is answer.json when the path has no slash, or when the last component is itself a host path.
    """
    _, slash, tail = path.strip().replace("\\", "/").rstrip("/").rpartition("/")
    if not slash or tail in ("", ".") or HOST_PREFIX.match(tail):
        tail = "answer.json"
    return (f"path {path!r} is a host path; write_file and read_file take a workspace-relative path "
            f"such as {tail!r}")


def _resolve(path: str) -> Path:
    """Map a path onto the workspace, rejecting '..', host paths, outside paths and symlink escapes.

    On Linux a drive-letter path such as C:/Users/x/answer.json is relative, so it would land inside the
    workspace under a C: folder. file:///mnt/c/x/answer.json and ~/answer.json would nest the same way, so the
    guard refuses a URI scheme, a leading ~ and a leading $NAME, %NAME% or $env: variable too, before anything
    touches the disk. It refuses each of them behind the workspace root as well. An absolute path outside the
    workspace, such as /mnt/c/Users/x/answer.json, gets the same error.
    """
    if not isinstance(path, str) or not path.strip():
        raise ValueError("path must be a non-empty string")
    if "\x00" in path:
        raise ValueError("path must not contain NUL")
    if ".." in PurePosixPath(path).parts or ".." in Path(path).parts:
        raise ValueError("path must not contain '..'")
    root = _workspace()
    if is_host_path(path, root):
        raise ValueError(host_path_error(path))
    candidate = Path(path) if os.path.isabs(path) else root / path
    real = Path(os.path.realpath(candidate))
    if real != root and root not in real.parents:
        if os.path.isabs(path):
            raise ValueError(host_path_error(path))
        raise ValueError(f"path {path!r} is outside the workspace")
    return real


def _api_url(path: str, params: dict | None = None) -> str:
    if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
        raise ValueError("path must start with a single '/', like /submittals")
    if "://" in path or "\\" in path:
        raise ValueError("path must be a route on the Judge-C API")
    base = os.environ.get("JUDGE_C_API", DEFAULT_API).rstrip("/")
    url = base + path
    if params:
        url += ("&" if "?" in path else "?") + urllib.parse.urlencode(params)
    return url


def _call(req: urllib.request.Request) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
            status, headers, raw = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as err:
        status, headers, raw = err.code, err.headers, err.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
        return {"status": None, "retry_after": None, "body": {"error": f"request failed: {err}"}}
    text = raw.decode("utf-8", "replace")
    try:
        body: Any = json.loads(text) if text else None
    except ValueError:
        body = text
    return {"status": status, "retry_after": headers.get("Retry-After"), "body": body}


def read_file(path: str) -> dict:
    real = _resolve(path)
    if not real.is_file():
        return {"path": path, "error": "not found"}
    with real.open("rb") as fh:
        data = fh.read(READ_CAP + 1)
    return {
        "path": path,
        "content": data[:READ_CAP].decode("utf-8", "replace"),
        "truncated": len(data) > READ_CAP,
    }


def write_file(path: str, content: str) -> dict:
    data = content.encode("utf-8")
    if len(data) > WRITE_CAP:
        raise ValueError(f"content is {len(data)} bytes; the limit is {WRITE_CAP}")
    real = _resolve(path)
    if real == _workspace():
        raise ValueError("path must name a file inside the workspace")
    real.parent.mkdir(parents=True, exist_ok=True)
    if Path(os.path.realpath(real.parent)) != real.parent:
        raise ValueError(f"path {path!r} is outside the workspace")
    with open(real, "wb") as fh:
        fh.write(data)
    return {"path": path, "bytes": len(data)}


def sql_query(sql: str, time_limit_s: float | None = None) -> dict:
    """Run sql read-only. time_limit_s of None means SQL_TIME_LIMIT_S, read at call time.

    A read of any API-only table raises ValueError that names the table's list route. A v1 task's API-only
    tables are API_ONLY_TABLES. A v2 task's come from the contract.json beside its DB. A read of any other
    table outside the plan and app tables raises ValueError too.
    """
    limit = SQL_TIME_LIMIT_S if time_limit_s is None else time_limit_s
    db = os.environ.get("JUDGE_C_DB", DEFAULT_DB)
    contract = load_contract(db)
    blocked = API_ONLY_TABLES if contract is None else api_only_tables(contract)
    uri = "file:" + urllib.parse.quote(db) + "?mode=ro"
    try:
        con = sqlite3.connect(uri, uri=True, timeout=5)
    except sqlite3.Error as err:
        raise ValueError(f"database unavailable: {err}") from err
    denied: list[str] = []
    try:
        con.execute("PRAGMA query_only=ON")
        con.set_authorizer(api_only_authorizer(denied, blocked))
        deadline = time.monotonic() + limit
        con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10000)
        cur = con.execute(sql)
        columns = [d[0] for d in cur.description or []]
        rows = cur.fetchmany(ROW_CAP + 1)
    except (sqlite3.Error, sqlite3.Warning) as err:
        if denied:
            raise ValueError(refusal_message(denied[0], blocked)) from err
        raise ValueError(f"sql error: {err}") from err
    finally:
        con.close()
    return {
        "columns": columns,
        "rows": [list(r) for r in rows[:ROW_CAP]],
        "row_count": min(len(rows), ROW_CAP),
        "truncated": len(rows) > ROW_CAP,
    }


def api_get(path: str, params: dict | None = None) -> dict:
    clean = {k: v for k, v in (params or {}).items() if v is not None}
    return _call(urllib.request.Request(_api_url(path, clean), method="GET"))


def api_post(path: str, body: dict | None = None) -> dict:
    data = json.dumps(body if body is not None else {}).encode("utf-8")
    req = urllib.request.Request(
        _api_url(path), data=data, method="POST", headers={"Content-Type": "application/json"}
    )
    return _call(req)


def _str_arg(title: str) -> dict:
    return {"title": title, "type": "string"}


def _object_or_null_arg(title: str) -> dict:
    return {
        "anyOf": [{"additionalProperties": True, "type": "object"}, {"type": "null"}],
        "default": None,
        "title": title,
    }


# These specs match what the MCP SDK derives from the JudgeCTools signatures; tests/test_mcp_server.py checks it.
TOOLS: list[dict] = [
    {
        "name": "read_file",
        "description": "Read a text file inside the workspace. Returns up to 256 KB of content.",
        "inputSchema": {"properties": {"path": _str_arg("Path")}, "required": ["path"],
                        "title": "read_fileArguments", "type": "object"},
    },
    {
        "name": "write_file",
        "description": "Write a text file inside the workspace, creating folders as needed. Max 1 MB.",
        "inputSchema": {"properties": {"path": _str_arg("Path"), "content": _str_arg("Content")},
                        "required": ["path", "content"], "title": "write_fileArguments", "type": "object"},
    },
    {
        "name": "sql_query",
        "description": "Run one read-only SQL statement on the project database. Returns at most 500 rows.",
        "inputSchema": {"properties": {"sql": _str_arg("Sql")}, "required": ["sql"],
                        "title": "sql_queryArguments", "type": "object"},
    },
    {
        "name": "api_get",
        "description": "GET a route on the document-control API. Returns status, retry_after and body.",
        "inputSchema": {"properties": {"path": _str_arg("Path"), "params": _object_or_null_arg("Params")},
                        "required": ["path"], "title": "api_getArguments", "type": "object"},
    },
    {
        "name": "api_post",
        "description": "POST a JSON body to a route on the document-control API. Returns status, retry_after and body.",
        "inputSchema": {"properties": {"path": _str_arg("Path"), "body": _object_or_null_arg("Body")},
                        "required": ["path"], "title": "api_postArguments", "type": "object"},
    },
]

HANDLERS = {
    "read_file": read_file,
    "write_file": write_file,
    "sql_query": sql_query,
    "api_get": api_get,
    "api_post": api_post,
}

DESCRIPTIONS = {spec["name"]: spec["description"] for spec in TOOLS}
_SPECS = {spec["name"]: spec["inputSchema"] for spec in TOOLS}


def call(name: str, arguments: dict | None) -> dict:
    """Check arguments against the tool's input schema, then run the tool. Bad input raises ValueError."""
    if name not in HANDLERS:
        raise ValueError(f"unknown tool: {name}")
    args = {} if arguments is None else arguments
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    schema = _SPECS[name]
    missing = [key for key in schema["required"] if key not in args]
    if missing:
        raise ValueError(f"{name} is missing required argument(s): {', '.join(missing)}")
    extra = sorted(set(args) - set(schema["properties"]))
    if extra:
        raise ValueError(f"{name} got unexpected argument(s): {', '.join(extra)}")
    for key, value in args.items():
        if schema["properties"][key].get("type") == "string":
            if not isinstance(value, str):
                raise ValueError(f"{name} argument {key} must be a string")
        elif value is not None and not isinstance(value, dict):
            raise ValueError(f"{name} argument {key} must be an object or null")
    return HANDLERS[name](**args)
