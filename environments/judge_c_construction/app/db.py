"""SQLite schema setup and connection helpers for the Judge-C app."""

from __future__ import annotations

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


def api_only_message(table: str) -> str:
    return f"table {table} is API-only; read it with api_get on its list route /{table}"


def refusal_message(table: str) -> str:
    """The error text for a refused read: the API-only route for an API-only table, else the export rule."""
    if table.lower() in API_ONLY_TABLES:
        return api_only_message(table.lower())
    return f"table {table} isn't an export table; sql_query reads only the export tables"


def api_only_authorizer(denied: list[str], tables=API_ONLY_TABLES):
    """Return a SQLite authorizer that denies ATTACH, DETACH and any read outside the export allowlist.

    The allowlist is EXPORT_TABLES minus tables, plus SCHEMA_READS. A read of sqlite_dbpage, dbstat or any
    other internal table is therefore denied too. Each denied table name goes into denied, so the caller can
    raise refusal_message for it.
    """
    blocked = {t.lower() for t in tables}
    allowed = {t.lower() for t in EXPORT_TABLES + SCHEMA_READS} - blocked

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


def connect(path: str | os.PathLike) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def get_version(con: sqlite3.Connection) -> int:
    row = con.execute("SELECT value FROM meta WHERE key='version'").fetchone()
    return int(row[0]) if row else 0


def bump_version(con: sqlite3.Connection) -> int:
    version = get_version(con) + 1
    con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('version', ?)", (str(version),))
    return version
