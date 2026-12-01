"""SQLite schema setup and connection helpers for the Judge-C app.

A v2 task carries a contract.json next to its DB. load_contract() reads it, and every v2 behavior keys off
it: strict bodies, idempotency keys, voids, ambiguous commits, stale reads after writes and the task's own
API-only tables. A v1 task carries no contract.json, so it keeps API_ONLY_TABLES and the v1 schema.
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
DEFAULT_DB = "/var/lib/judge-c/judge_c.db"

PLAN_TABLES = (
    "projects",
    "sheets",
    "rooms",
    "room_renumbering",
    "equipment_schedule",
    "door_schedule",
    "hardware_sets",
    "fa_devices",
    "spec_reqs",
    "submittal_log",
    "submittal_items",
    "rfis",
    "addenda",
    "change_orders",
    "closeout_reqs",
    "closeout_received",
    "submittal_revisions",
)
APP_TABLES = ("submittal_actions", "rfi_closures", "notes", "meta")

# Tables an agent may cite as "<table>:<id>".
CITABLE_TABLES = PLAN_TABLES + ("submittal_actions", "rfi_closures", "notes")

# Live tables that sql_query refuses. An agent reads them only through the paged, faulty list routes, each at
# /<table>. tools_core.sql_query and oracle.tools.ToolClient.sql_query both import this one constant, so the
# agent and the oracle hit the same wall.
API_ONLY_TABLES = ("hardware_sets", "submittal_revisions")

# The tables sql_query reads: every plan and app table that isn't API-only.
EXPORT_TABLES = tuple(t for t in PLAN_TABLES + APP_TABLES if t not in API_ONLY_TABLES)
# Schema reads that agents, the cheaters and grader.py make. SQLite reports sqlite_schema as sqlite_master.
SCHEMA_READS = ("sqlite_master", "sqlite_temp_master", "pragma_table_info", "pragma_table_xinfo", "json_each",
                "json_tree")


# Tables only a v2 app creates. sql_query never reads them: an agent sees voids as the voided flag on a list.
V2_SCHEMA = """
CREATE TABLE IF NOT EXISTS voids (
    id INTEGER PRIMARY KEY,
    table_name TEXT NOT NULL,
    row_id INTEGER NOT NULL,
    reason TEXT,
    created_at TEXT NOT NULL,
    UNIQUE (table_name, row_id)
);
CREATE TABLE IF NOT EXISTS idempotency_keys (
    key TEXT PRIMARY KEY,
    request TEXT NOT NULL,
    status INTEGER NOT NULL,
    response TEXT NOT NULL
);
"""
CONTRACT_FILE = "contract.json"


def api_only_message(table: str) -> str:
    return f"table {table} is API-only; read it with api_get on its list route /{table}"


def refusal_message(table: str, tables: tuple[str, ...] | None = None) -> str:
    """The error text for a refused read: the API-only route for an API-only table, else the export rule.

    tables of None means API_ONLY_TABLES, read at call time.
    """
    if table.lower() in (API_ONLY_TABLES if tables is None else tables):
        return api_only_message(table.lower())
    return f"table {table} isn't an export table; sql_query reads only the export tables"


def contract_path(db_file: str | os.PathLike) -> Path:
    """JUDGE_C_CONTRACT when set, else contract.json next to the DB file."""
    return Path(os.environ.get("JUDGE_C_CONTRACT") or Path(db_file).with_name(CONTRACT_FILE))


def load_contract(db_file: str | os.PathLike) -> dict | None:
    """The task's v2 contract, or None for a v1 task. Keys that start with "_", such as "_canary", drop out."""
    path = contract_path(db_file)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


def api_only_tables(contract: dict | None) -> tuple[str, ...]:
    """A v2 task's API-only tables come only from its contract. A v1 task keeps API_ONLY_TABLES."""
    if contract is None:
        return API_ONLY_TABLES
    return tuple(contract.get("api_only_tables", ()))


def api_only_authorizer(denied: list[str], tables=API_ONLY_TABLES):
    """Return a SQLite authorizer that denies ATTACH, DETACH and any read outside the export allowlist.

    The allowlist is every plan and app table minus tables, plus SCHEMA_READS. With the default tables that
    is EXPORT_TABLES plus SCHEMA_READS. A read of sqlite_dbpage, dbstat, a V2_SCHEMA table or any other
    internal table is therefore denied too. Each denied table name goes into denied, so the caller can raise
    refusal_message for it.
    """
    blocked = {t.lower() for t in tables}
    allowed = {t.lower() for t in PLAN_TABLES + APP_TABLES + SCHEMA_READS} - blocked

    def authorize(action: int, arg1, *_rest) -> int:
        if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_READ and isinstance(arg1, str) and arg1.lower() not in allowed:
            denied.append(arg1.lower())
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    return authorize


def db_path() -> str:
    return os.environ.get("JUDGE_C_DB", DEFAULT_DB)


def init_db(path: str | os.PathLike) -> None:
    """Create every table if it's missing. Running it again changes nothing."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    try:
        con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        con.commit()
    finally:
        con.close()


def init_v2(path: str | os.PathLike) -> None:
    """Create the V2_SCHEMA tables if they're missing. Only a v2 app calls this."""
    con = sqlite3.connect(path)
    try:
        con.executescript(V2_SCHEMA)
        con.commit()
    finally:
        con.close()


def connect(path: str | os.PathLike) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def voided_ids(con: sqlite3.Connection, table: str) -> set[int]:
    """Row ids of table that a v2 void route voided."""
    return {r[0] for r in con.execute("SELECT row_id FROM voids WHERE table_name=?", (table,))}


def record_void(con: sqlite3.Connection, table: str, row_id: int, reason: str, at: str) -> None:
    con.execute("INSERT INTO voids (table_name, row_id, reason, created_at) VALUES (?, ?, ?, ?)",
                (table, row_id, reason, at))


def idempotent_get(con: sqlite3.Connection, key: str) -> sqlite3.Row | None:
    return con.execute("SELECT request, status, response FROM idempotency_keys WHERE key=?", (key,)).fetchone()


def idempotent_put(con: sqlite3.Connection, key: str, request: str, status: int, response: str) -> None:
    """Store a committed write's response under its idempotency_key, in its own transaction."""
    con.execute("INSERT INTO idempotency_keys (key, request, status, response) VALUES (?, ?, ?, ?)",
                (key, request, status, response))
    con.commit()


def get_version(con: sqlite3.Connection) -> int:
    row = con.execute("SELECT value FROM meta WHERE key='version'").fetchone()
    return int(row[0]) if row else 0


def bump_version(con: sqlite3.Connection) -> int:
    version = get_version(con) + 1
    con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('version', ?)", (str(version),))
    return version
