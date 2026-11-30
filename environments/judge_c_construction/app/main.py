"""FastAPI document-control app the agent talks to through api_get and api_post."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
import threading
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from . import db
from .faults import FaultConfig, FaultSchedule, coerce, load_config

DEFAULT_LOG = "/var/lib/judge-c/api_log.jsonl"
DEFAULT_PAGE_SIZE = 20

LIST_ROUTES = {
    "/projects": "projects",
    "/sheets": "sheets",
    "/rooms": "rooms",
    "/room_renumbering": "room_renumbering",
    "/equipment": "equipment_schedule",
    "/doors": "door_schedule",
    "/hardware_sets": "hardware_sets",
    "/fa_devices": "fa_devices",
    "/spec_reqs": "spec_reqs",
    "/submittals": "submittal_log",
    "/rfis": "rfis",
    "/addenda": "addenda",
    "/change_orders": "change_orders",
    "/closeout_reqs": "closeout_reqs",
    "/closeout_received": "closeout_received",
    "/notes": "notes",
    "/submittal_revisions": "submittal_revisions",
}

ACTION_STATUS = {"approve": "approved", "reject": "rejected", "revise": "revise_resubmit"}
REASON_CODES = (
    "complies",
    "param_mismatch",
    "qty_mismatch",
    "missing_item",
    "wrong_spec_section",
    "superseded_by_addendum",
    "incomplete_submittal",
)
CITE_RE = re.compile(r"(%s):[0-9]+" % "|".join(db.CITABLE_TABLES))


def check_cites(cites: list[str]) -> list[str]:
    for cite in cites:
        if not isinstance(cite, str) or not CITE_RE.fullmatch(cite):
            raise ValueError(f"cite {cite!r} must look like <table>:<id> with a known table")
    return cites


class CitedBody(BaseModel):
    cites: list[str] = Field(default_factory=list)

    @field_validator("cites")
    @classmethod
    def _known_cites(cls, value: list[str]) -> list[str]:
        return check_cites(value)


class ActionBody(CitedBody):
    action: Literal["approve", "reject", "revise"]
    reason_code: Literal[REASON_CODES]  # type: ignore[valid-type]


class RfiBody(CitedBody):
    subject: str = Field(min_length=1)
    question: str = ""


class CloseBody(CitedBody):
    cites: list[str] = Field(min_length=1)
    answer: str = ""


class NoteBody(CitedBody):
    to_party: str = ""
    subject: str = Field(min_length=1)
    body: str = ""


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class StaleRead:
    """Holds a copy of the DB from before the first committed write, for one list GET."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled
        self.snapshot: sqlite3.Connection | None = None
        self.pending = False
        self.used = False

    def before_write(self, con: sqlite3.Connection) -> sqlite3.Connection | None:
        if not self.enabled or self.used or self.pending:
            return None
        snap = sqlite3.connect(":memory:", check_same_thread=False)
        con.backup(snap)
        snap.row_factory = sqlite3.Row
        return snap

    def after_commit(self, snap: sqlite3.Connection | None) -> None:
        if snap is not None:
            self.snapshot = snap
            self.pending = True

    def take(self) -> sqlite3.Connection | None:
        if not self.pending:
            return None
        self.pending = False
        self.used = True
        snap, self.snapshot = self.snapshot, None
        return snap


def create_app(
    db_path: str | os.PathLike | None = None,
    log_path: str | os.PathLike | None = None,
    page_size_cap: int | None = None,
    faults: FaultConfig | dict | None | str = "env",
) -> FastAPI:
    app = FastAPI(title="Judge-C document control", docs_url=None, redoc_url=None, openapi_url=None)
    db_file = str(db_path or db.db_path())
    log_file = Path(log_path or os.environ.get("JUDGE_C_API_LOG", DEFAULT_LOG))
    cap = int(page_size_cap or os.environ.get("JUDGE_C_PAGE_SIZE", DEFAULT_PAGE_SIZE))
    config = load_config("env") if faults == "env" else coerce(faults)
    app.state.faults = FaultSchedule(config)
    app.state.stale = StaleRead(bool(config and config.stale_reads))
    lock = threading.Lock()
    log_lock = threading.Lock()
    ready = {"done": False}

    def open_db() -> sqlite3.Connection:
        if not ready["done"]:
            db.init_db(db_file)
            ready["done"] = True
        return db.connect(db_file)

    def write(fn):
        """Run fn(con) in one transaction, bump the version and return (result, version)."""
        with lock:
            con = open_db()
            try:
                snap = app.state.stale.before_write(con)
                try:
                    result = fn(con)
                    version = db.bump_version(con)
                    con.commit()
                except BaseException:
                    con.rollback()
                    if snap is not None:
                        snap.close()
                    raise
                app.state.stale.after_commit(snap)
                return result, version
            finally:
                con.close()

    def log_line(entry: dict) -> None:
        with log_lock:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            with log_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, sort_keys=True) + "\n")

    @app.middleware("http")
    async def faults_and_log(request: Request, call_next):
        raw = await request.body()
        try:
            body = json.loads(raw) if raw else None
        except ValueError:
            body = raw.decode("utf-8", "replace")
        n, kind = (None, None) if request.url.path == "/health" else app.state.faults.next_numbered()
        if kind == 429:
            retry = str(app.state.faults.config.retry_after_s)
            response = JSONResponse({"error": "rate_limited", "retry_after_s": int(retry)}, 429, {"Retry-After": retry})
        elif kind == 500:
            response = JSONResponse({"error": "internal_error"}, 500)
        else:
            response = await call_next(request)
        log_line(
            {
                "ts": now(),
                "n": n,
                "method": request.method,
                "path": request.url.path,
                "query": dict(request.query_params),
                "body": body,
                "status": response.status_code,
                "fault": kind,
            }
        )
        return response

    @app.get("/health")
    def health():
        return {"ok": True}

    def lister(table: str):
        def list_rows(page: int = Query(1, ge=1), page_size: int | None = Query(None, ge=1)):
            size = min(page_size or cap, cap)
            snap = app.state.stale.take()
            con = snap or open_db()
            try:
                total = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                rows = con.execute(
                    f"SELECT * FROM {table} ORDER BY id LIMIT ? OFFSET ?", (size, (page - 1) * size)
                ).fetchall()
                version = db.get_version(con)
            finally:
                con.close()
            return {
                "items": [dict(r) for r in rows],
                "page": page,
                "page_size": size,
                "total": total,
                "next_page": page + 1 if page * size < total else None,
                "version": version,
            }

        list_rows.__name__ = f"list_{table}"
        return list_rows

    for route, table in LIST_ROUTES.items():
        app.add_api_route(route, lister(table), methods=["GET"])

    @app.get("/submittals/{submittal_id}")
    def get_submittal(submittal_id: int):
        con = open_db()
        try:
            row = con.execute("SELECT * FROM submittal_log WHERE id=?", (submittal_id,)).fetchone()
            if row is None:
                raise HTTPException(404, "submittal not found")
            items = con.execute(
                "SELECT * FROM submittal_items WHERE submittal_id=? ORDER BY line_no, id", (submittal_id,)
            ).fetchall()
            actions = con.execute(
                "SELECT * FROM submittal_actions WHERE submittal_id=? ORDER BY id", (submittal_id,)
            ).fetchall()
            version = db.get_version(con)
        finally:
            con.close()
        out = dict(row)
        out["items"] = [dict(r) for r in items]
        out["actions"] = [dict(r) for r in actions]
        out["version"] = version
        return out

    @app.post("/submittals/{submittal_id}/action")
    def submittal_action(submittal_id: int, body: ActionBody):
        status = ACTION_STATUS[body.action]

        def run(con):
            if con.execute("SELECT 1 FROM submittal_log WHERE id=?", (submittal_id,)).fetchone() is None:
                raise HTTPException(404, "submittal not found")
            cur = con.execute(
                "INSERT INTO submittal_actions (submittal_id, action, reason_code, cites_json, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (submittal_id, body.action, body.reason_code, json.dumps(body.cites), now()),
            )
            con.execute("UPDATE submittal_log SET status=? WHERE id=?", (status, submittal_id))
            return cur.lastrowid

        action_id, version = write(run)
        return {"submittal_id": submittal_id, "action_id": action_id, "status": status, "version": version}

    @app.post("/rfis", status_code=201)
    def create_rfi(body: RfiBody):
        def run(con):
            project = con.execute("SELECT min(project_id) FROM projects").fetchone()[0] or 1
            count = con.execute("SELECT count(*) FROM rfis").fetchone()[0]
            number = f"RFI-{count + 1:03d}"
            opened = dt.date.today().isoformat()
            cur = con.execute(
                "INSERT INTO rfis (project_id, number, subject, question, status, opened_date, cites_json, created_by)"
                " VALUES (?, ?, ?, ?, 'open', ?, ?, 'agent')",
                (project, number, body.subject, body.question, opened, json.dumps(body.cites)),
            )
            return {"id": cur.lastrowid, "number": number, "status": "open", "opened_date": opened}

        rfi, version = write(run)
        return {**rfi, "version": version}

    @app.post("/rfis/{rfi_id}/close")
    def close_rfi(rfi_id: int, body: CloseBody):
        def run(con):
            row = con.execute("SELECT status FROM rfis WHERE id=?", (rfi_id,)).fetchone()
            if row is None:
                raise HTTPException(404, "rfi not found")
            if row["status"] == "closed":
                raise HTTPException(409, "rfi already closed")
            closed = dt.date.today().isoformat()
            con.execute(
                "INSERT INTO rfi_closures (rfi_id, answer, cites_json, created_at) VALUES (?, ?, ?, ?)",
                (rfi_id, body.answer, json.dumps(body.cites), now()),
            )
            con.execute("UPDATE rfis SET status='closed', closed_date=? WHERE id=?", (closed, rfi_id))
            return {"id": rfi_id, "status": "closed", "closed_date": closed}

        result, version = write(run)
        return {**result, "version": version}

    @app.post("/notes", status_code=201)
    def create_note(body: NoteBody):
        def run(con):
            cur = con.execute(
                "INSERT INTO notes (to_party, subject, body, cites_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (body.to_party, body.subject, body.body, json.dumps(body.cites), now()),
            )
            return cur.lastrowid

        note_id, version = write(run)
        return {"id": note_id, "version": version}

    return app


app = create_app()
