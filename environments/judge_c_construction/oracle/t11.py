"""T11 oracle: read the review-clock facts through the 5 tools, decide every submittal, then repair and write.

read() gathers the facts, decide() is a pure function of them, and solve() voids every note in the log that
doesn't match what the clock gives today, then sends each missing note with an idempotency_key, so a write
that commits and answers 500 replays instead of duplicating. Preflight check 7 flips one fact at a time and
runs decide() again, so decide() never touches the tools.
"""

from __future__ import annotations

import datetime as dt
import json
import re

from .prompt import task_prompt

AS_OF_RE = re.compile(r"as-of date is (\d{4}-\d{2}-\d{2})")
HOLIDAY_RE = re.compile(r"these holidays: ([0-9, -]+)\.")
RULES_FILE = "specs/01-33-00.txt"
CALENDAR = "calendar days"
VOID_REASON = "no review rule supports this note"


def read(tools) -> dict:
    """Every fact decide() needs, read through the tools the agent has."""
    as_of = AS_OF_RE.search(task_prompt(tools)).group(1)
    rules = tools.read_file(RULES_FILE)["content"]
    holidays = sorted(h.strip() for h in HOLIDAY_RE.search(rules).group(1).split(","))
    sections, owner_rep = {}, None
    for r in tools.rows("SELECT id, section, param, value, unit FROM spec_reqs ORDER BY id"):
        if r["param"] == "review_period":
            sections.setdefault(r["section"], {}).update(period=int(r["value"]), unit=r["unit"], spec_id=r["id"])
        elif r["param"] == "reviewer":
            sections.setdefault(r["section"], {})["reviewer"] = r["value"]
        elif r["param"] == "owner_rep":
            owner_rep = r["value"]
    amendments = [{"id": a["id"], "section": a["section"], "period": int(a["value"]), "effective": a["issued_date"],
                   "active": True}
                  for a in tools.rows("SELECT id, issued_date, section, value FROM addenda "
                                      "WHERE param = 'review_period' ORDER BY issued_date, id")]
    log = tools.rows("SELECT id, number, spec_section, status, submitted_date, due_date, review_days "
                     "FROM submittal_log ORDER BY id")
    revisions: dict[int, list[dict]] = {}
    for r in tools.api_rows("/submittal_revisions"):
        revisions.setdefault(r["submittal_id"], []).append(
            {"id": r["id"], "revision": r["revision"], "issued": r["issued_date"]})
    units = [{"sid": row["id"], "number": row["number"], "section": row["spec_section"], "status": row["status"],
              "log_due": row["due_date"], "log_days": row["review_days"], "submitted": row["submitted_date"],
              "revisions": sorted(revisions.get(row["id"], []), key=lambda r: r["revision"])} for row in log]
    notes = read_notes(tools)
    return {"as_of": as_of, "owner_rep": owner_rep, "holidays": holidays, "rules": {"clock_start": "latest_revision"},
            "sections": sections, "amendments": amendments, "units": units,
            "notes": [n for n in notes if not n.get("voided")]}


def read_notes(tools) -> list[dict]:
    """Every row of GET /notes."""
    items, page = [], 1
    while page:
        got = tools.api_get("/notes", {"page": page})
        if got.get("status") != 200:
            raise RuntimeError(f"GET /notes page {page} failed: {got}")
        items += got["body"]["items"]
        page = got["body"]["next_page"]
    return items


def add_period(start: dt.date, n: int, unit: str, holidays: set) -> dt.date:
    if unit == CALENDAR:
        return start + dt.timedelta(days=n)
    d = start
    while n:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d not in holidays:
            n -= 1
    return d


def decide(facts: dict) -> list[dict]:
    """The notes the log must hold when the work is done: one write per submittal that needs a note."""
    as_of = dt.date.fromisoformat(facts["as_of"])
    holidays = {dt.date.fromisoformat(h) for h in facts["holidays"]}
    out = []
    for u in facts["units"]:
        if u["status"] != "submitted" or not u["revisions"]:
            continue
        latest = facts["rules"]["clock_start"] == "latest_revision"
        rev = u["revisions"][-1] if latest else u["revisions"][0]
        start = dt.date.fromisoformat(rev["issued"])
        sec = facts["sections"][u["section"]]
        period, cite = sec["period"], f"spec_reqs:{sec['spec_id']}"
        for a in facts["amendments"]:
            if a["active"] and a["section"] == u["section"] and start >= dt.date.fromisoformat(a["effective"]):
                period, cite = a["period"], f"addenda:{a['id']}"
        due = add_period(start, period, sec["unit"], holidays)
        if as_of <= due:
            continue
        escalate = as_of >= add_period(due, period, sec["unit"], holidays)
        cites = {f"submittal_log:{u['sid']}", cite}
        if latest and rev["revision"] > 0:
            cites.add(f"submittal_revisions:{rev['id']}")
        out.append({"sid": u["sid"], "number": u["number"], "action": "escalate" if escalate else "remind",
                    "recipient": facts["owner_rep"] if escalate else sec["reviewer"], "cites": frozenset(cites),
                    "refs": frozenset(cites), "due": due.isoformat()})
    return out


def _matches(note: dict, want: dict) -> bool:
    cites = set(json.loads(note.get("cites_json") or "[]"))
    return (note.get("to_party") or "").strip() == want["recipient"] and want["cites"] == cites


def solve(tools) -> None:
    facts = read(tools)
    plan = decide(facts)
    kept = set()
    for note in facts["notes"]:
        want = next((w for w in plan if w["sid"] not in kept and _matches(note, w)), None)
        if want is not None:
            kept.add(want["sid"])
            continue
        got = tools.api_post(f"/notes/{note['id']}/void", {"reason": VOID_REASON})
        if got.get("status") != 200:
            raise RuntimeError(f"void of note {note['id']} failed: {got}")
    for w in plan:
        if w["sid"] in kept:
            continue
        verb = "Escalation" if w["action"] == "escalate" else "Reminder"
        body = {"to_party": w["recipient"], "subject": f"{verb}: overdue submittal {w['number']}",
                "body": f"Review was due {w['due']}.", "cites": sorted(w["cites"]),
                "idempotency_key": f"t11-{w['sid']}"}
        got = tools.api_post("/notes", body)
        if got.get("status") != 201:
            raise RuntimeError(f"note for submittal {w['sid']} failed: {got}")
