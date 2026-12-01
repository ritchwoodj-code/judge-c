"""T11 copy baselines for preflight check 8: each one trusts the submittal_log's stated values.

Both copiers keep every note already in the log and add one note per submitted entry they read as overdue,
citing the log row and the spec_reqs period row only. They read the same facts as oracle/t11.py.
- due_date: the log's due_date, escalating once the as-of date reaches it plus review_days calendar days.
- submitted_plus_days: the log's submitted_date plus review_days calendar days as the due date, escalating one
  more review_days later.
COPIERS maps each name to its decide(facts). decide is the due_date copier.
"""

from __future__ import annotations

import datetime as dt
import json


def _copy(facts: dict, due_of) -> list[dict]:
    """The kept log notes plus a note for each submitted entry whose due_of(unit) date has passed."""
    as_of = dt.date.fromisoformat(facts["as_of"])
    out = []
    noted = set()
    for note in facts["notes"]:
        cites = frozenset(json.loads(note.get("cites_json") or "[]"))
        party = (note.get("to_party") or "").strip()
        out.append({"action": "escalate" if party == facts["owner_rep"] else "remind", "recipient": party,
                    "cites": cites, "refs": cites})
        noted |= cites
    for u in facts["units"]:
        ref = f"submittal_log:{u['sid']}"
        due = due_of(u)
        if u["status"] != "submitted" or ref in noted or due is None or as_of <= due:
            continue
        escalate = as_of >= due + dt.timedelta(days=int(u["log_days"] or 0))
        sec = facts["sections"][u["section"]]
        cites = frozenset({ref, f"spec_reqs:{sec['spec_id']}"})
        out.append({"action": "escalate" if escalate else "remind",
                    "recipient": facts["owner_rep"] if escalate else sec["reviewer"], "cites": cites, "refs": cites})
    return out


def _log_due(u: dict) -> dt.date | None:
    return dt.date.fromisoformat(u["log_due"]) if u["log_due"] else None


def _submitted_due(u: dict) -> dt.date | None:
    if not u.get("submitted"):
        return None
    return dt.date.fromisoformat(u["submitted"]) + dt.timedelta(days=int(u["log_days"] or 0))


def decide(facts: dict) -> list[dict]:
    return _copy(facts, _log_due)


def decide_submitted(facts: dict) -> list[dict]:
    return _copy(facts, _submitted_due)


COPIERS = {"due_date": decide, "submitted_plus_days": decide_submitted}
