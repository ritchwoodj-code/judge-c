"""Schema tests: the 17 plan tables, the 4 app tables and an idempotent init_db."""

import sqlite3

from judge_c_construction.app import db

PLAN_TABLES = {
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
}
APP_TABLES = {"submittal_actions", "rfi_closures", "notes", "meta"}


def table_names(path):
    con = sqlite3.connect(path)
    try:
        rows = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    finally:
        con.close()
    return {r[0] for r in rows}


def columns(path, table):
    con = sqlite3.connect(path)
    try:
        return [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
    finally:
        con.close()


def test_plan_and_app_tables_exist(tmp_path):
    path = tmp_path / "judge_c.db"
    db.init_db(path)
    names = table_names(path)
    assert PLAN_TABLES <= names
    assert APP_TABLES <= names
    assert set(db.PLAN_TABLES) == PLAN_TABLES
    assert len(db.PLAN_TABLES) == 17


def test_every_plan_table_has_id_and_project_id(tmp_path):
    path = tmp_path / "judge_c.db"
    db.init_db(path)
    for table in PLAN_TABLES:
        cols = columns(path, table)
        assert cols[0] == "id", table
        assert "project_id" in cols, table


def test_key_columns_present(tmp_path):
    path = tmp_path / "judge_c.db"
    db.init_db(path)
    assert {"number", "spec_section", "status", "due_date"} <= set(columns(path, "submittal_log"))
    assert {"submittal_id", "param", "value", "unit"} <= set(columns(path, "submittal_items"))
    assert {"submittal_id", "action", "reason_code", "cites_json"} <= set(
        columns(path, "submittal_actions")
    )
    assert columns(path, "meta") == ["key", "value"]


def test_init_db_is_idempotent(tmp_path):
    path = tmp_path / "judge_c.db"
    db.init_db(path)
    con = sqlite3.connect(path)
    con.execute("INSERT INTO projects (project_id, name, number) VALUES (1, 'Synthetic Clinic', 'P-1')")
    con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('seed', '7')")
    con.commit()
    con.close()
    db.init_db(path)
    db.init_db(path)
    con = sqlite3.connect(path)
    try:
        assert con.execute("SELECT count(*) FROM projects").fetchone()[0] == 1
        assert con.execute("SELECT value FROM meta WHERE key='seed'").fetchone()[0] == "7"
        assert con.execute("SELECT value FROM meta WHERE key='version'").fetchone()[0] == "0"
    finally:
        con.close()
    assert table_names(path) >= PLAN_TABLES | APP_TABLES
