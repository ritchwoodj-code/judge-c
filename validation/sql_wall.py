"""The sql_query wall: sql_query reads the export tables and the schema, and refuses every other table.

check(sql_query) returns a list of failures, empty when the wall holds. test_difficulty_levers.py runs it on
the host against tools_core.sql_query and the oracle client. Run as a script inside the task image, it checks
tools_core.sql_query against JUDGE_C_DB, where the image's sqlite ships sqlite_dbpage and dbstat.

This file imports only the standard library and the judge_c_construction package.
"""

from __future__ import annotations

import os
import sqlite3
import sys
import urllib.parse

from judge_c_construction.app import db

# Tables that hold raw pages, page stats or internal bookkeeping. None of them is an export table.
INTERNAL = ("sqlite_dbpage", "dbstat", "sqlite_sequence", "sqlite_stat1")
SCHEMA_SQL = (
    "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name",
    "SELECT name FROM pragma_table_info('door_schedule')",
    "SELECT value FROM json_each('[1, 2, 3]')",
)


def _shapes(table: str) -> tuple[str, ...]:
    """A bare read, a read in a subquery and a read in a CTE."""
    return (f"SELECT * FROM {table}",
            f"SELECT id FROM projects WHERE id IN (SELECT 1 FROM {table})",
            f"WITH x AS (SELECT * FROM {table}) SELECT count(*) FROM x")


def raw_readable(db_file: str, table: str) -> bool:
    """True when a raw read-only connection, with no authorizer, can read table."""
    con = sqlite3.connect("file:" + urllib.parse.quote(db_file) + "?mode=ro", uri=True)
    try:
        con.execute(f"SELECT * FROM {table} LIMIT 1").fetchall()
        return True
    except sqlite3.Error:
        return False
    finally:
        con.close()


def _refused(sql_query, sql: str, needle: str | None) -> str | None:
    """Return a failure string unless sql_query raises. needle, when set, must appear in the error text."""
    try:
        out = sql_query(sql)
    except (ValueError, sqlite3.Error) as err:
        if needle is not None and needle not in str(err):
            return f"{sql!r} raised {str(err)!r}, which lacks {needle!r}"
        return None
    return f"{sql!r} returned {out.get('row_count')} rows instead of a refusal"


def export_tables() -> tuple[str, ...] | None:
    return getattr(db, "EXPORT_TABLES", None)


def check(sql_query, db_file: str | None = None) -> list[str]:
    """Run every wall assertion against sql_query and return the failures."""
    db_file = db_file or os.environ.get("JUDGE_C_DB", db.DEFAULT_DB)
    failures: list[str] = []
    export = export_tables()
    if export is None:
        failures.append("app.db has no EXPORT_TABLES allowlist")
        export = tuple(t for t in db.PLAN_TABLES + db.APP_TABLES if t not in db.API_ONLY_TABLES)
    for table in INTERNAL:
        # A table this sqlite has must hit the export-table refusal. A missing one only has to fail.
        needle = "isn't an export table" if raw_readable(db_file, table) else None
        for sql in _shapes(table):
            if (bad := _refused(sql_query, sql, needle)) is not None:
                failures.append(bad)
    for table in db.API_ONLY_TABLES:
        for sql in _shapes(table):
            if (bad := _refused(sql_query, sql, "API-only")) is not None:
                failures.append(bad)
    for table in export:
        if table in db.API_ONLY_TABLES:
            failures.append(f"export table {table} is API-only")
            continue
        try:
            sql_query(f"SELECT count(*) FROM {table}")
        except (ValueError, sqlite3.Error) as err:
            failures.append(f"export table {table} refused: {err}")
    for sql in SCHEMA_SQL:
        try:
            if not sql_query(sql)["rows"]:
                failures.append(f"{sql!r} returned no rows")
        except (ValueError, sqlite3.Error) as err:
            failures.append(f"{sql!r} refused: {err}")
    return failures


def main() -> int:
    from judge_c_construction import tools_core

    db_file = os.environ.get("JUDGE_C_DB", db.DEFAULT_DB)
    print(f"sqlite {sqlite3.sqlite_version}")
    for table in ("sqlite_dbpage", "dbstat"):
        state = "exists" if raw_readable(db_file, table) else "is missing"
        print(f"vacuity: raw connection says {table} {state}")
    failures = check(tools_core.sql_query, db_file)
    for line in failures:
        print(f"FAIL {line}")
    print(f"failures: {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
