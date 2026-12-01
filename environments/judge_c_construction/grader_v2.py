"""v2 grading core: effective_state(con, contract) maps every unit to one Outcome, and grading is additive.

The contract is the "grading" block of a v2 truth.json:
- units: [{id, ref, action, recipient, cites}]. ref is the "<table>:<id>" cite that ties a write to the unit.
  action "none" means the right move is no write at all.
- writes: the tables the template writes, out of notes, submittal_actions, rfis and rfi_closures.
- note_actions: {to_party: action} for notes, with default_note_action for any other recipient.

A write maps to the unit whose ref it carries: a note or an agent RFI through its cites, a submittal action
through its submittal_id and an RFI closure through its rfi_id. A write that carries two refs of one table,
such as a note citing two submittal_log rows, maps to no unit. A voided write never counts.

Each unit is worth 1/N. A unit is wrong on a duplicate effective write, the wrong action, the wrong recipient,
a cite set that isn't exactly the governing one, a cite that doesn't exist, or any write where the right action
is none. Each stray write, one that maps to no unit, costs 1/N, and the score floors at 0. A task passes at
exactly 1.0. Grading, the oracle check and preflight checks 7 to 10 all read this one Outcome shape.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from fractions import Fraction

from .grader import _cites, _cites_exist

NONE = "none"


@dataclass(frozen=True)
class Outcome:
    action: str
    recipient: str | None
    cites: frozenset
    duplicates: int
    real: bool


EMPTY = Outcome(NONE, None, frozenset(), 0, True)


def expected(unit: dict) -> Outcome:
    """The Outcome the right answer leaves on unit."""
    if unit["action"] == NONE:
        return EMPTY
    return Outcome(unit["action"], unit.get("recipient"), frozenset(unit["cites"]), 0, True)


def _tables(con: sqlite3.Connection) -> set[str]:
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _voided(con: sqlite3.Connection, tables: set[str]) -> set[tuple[str, int]]:
    if "voids" not in tables:
        return set()
    return {(r[0], r[1]) for r in con.execute("SELECT table_name, row_id FROM voids")}


def writes(con: sqlite3.Connection, contract: dict) -> list[dict]:
    """Every effective write of the contract's tables, in table then id order: {action, recipient, cites, refs}."""
    tables = _tables(con)
    voided = _voided(con, tables)
    out = []
    note_actions = contract.get("note_actions", {})
    for table in contract.get("writes", ()):
        if table == "notes":
            rows = con.execute("SELECT id, to_party, cites_json FROM notes ORDER BY id")
        elif table == "submittal_actions":
            rows = con.execute("SELECT id, submittal_id, action, reason_code, cites_json FROM submittal_actions"
                               " ORDER BY id")
        elif table == "rfis":
            rows = con.execute("SELECT id, cites_json FROM rfis WHERE created_by = 'agent' ORDER BY id")
        elif table == "rfi_closures":
            rows = con.execute("SELECT id, rfi_id, cites_json FROM rfi_closures ORDER BY id")
        else:
            raise ValueError(f"no write reader for table {table!r}")
        for row in rows:
            if (table, row["id"]) in voided:
                continue
            cites = _cites(row["cites_json"])
            if cites is None:
                continue
            write = {"cites": frozenset(cites), "recipient": None, "real": _cites_exist(con, cites)}
            if table == "notes":
                party = (row["to_party"] or "").strip()
                write.update(action=note_actions.get(party, contract.get("default_note_action", "note")),
                             recipient=party, refs=frozenset(cites))
            elif table == "submittal_actions":
                write.update(action=f"{row['action']}:{row['reason_code']}",
                             refs=frozenset({f"submittal_log:{row['submittal_id']}"}))
            elif table == "rfis":
                write.update(action="rfi", refs=frozenset(cites))
            else:
                write.update(action="close", refs=frozenset({f"rfis:{row['rfi_id']}"}))
            out.append(write)
    return out


def effective_state(con, contract: dict) -> dict[str, Outcome]:
    """{unit_id: Outcome} for every unit, from the DB's effective writes."""
    return outcomes_from_writes(writes(con, contract), contract["units"])


def hits_unit(write: dict, ref: str) -> bool:
    """True when write carries ref and no other ref of the same table, so one note can't cover two submittals."""
    table = ref.split(":", 1)[0]
    return ref in write["refs"] and sum(r.split(":", 1)[0] == table for r in write["refs"]) == 1


def outcomes_from_writes(found: list[dict], units: list[dict]) -> dict[str, Outcome]:
    """{unit_id: Outcome} from a list of effective writes. The first write that carries a unit's ref sets its
    outcome, and every later one counts as a duplicate. A solver's planned writes go through here too; one
    without a "real" flag counts as citing rows that exist.
    """
    state = {}
    for unit in units:
        hits = [w for w in found if hits_unit(w, unit["ref"])]
        if not hits:
            state[unit["id"]] = EMPTY
            continue
        first = hits[0]
        state[unit["id"]] = Outcome(first["action"], first["recipient"], first["cites"], len(hits) - 1,
                                    all(w.get("real", True) for w in hits))
    return state


def verdict(outcome: Outcome, unit: dict) -> str:
    """"ok", or the first reason the unit is wrong."""
    if unit["action"] == NONE:
        return "ok" if outcome.action == NONE else "write where none is due"
    if outcome.action != unit["action"]:
        return "wrong action"
    if outcome.duplicates:
        return "duplicate"
    if unit.get("recipient") is not None and outcome.recipient != unit["recipient"]:
        return "wrong recipient"
    if not set(unit["cites"]) <= outcome.cites:
        return "missing cites"
    if not outcome.real:
        return "cite not found"
    if outcome.cites != set(unit["cites"]):
        return "extra cites"
    return "ok"


def score_outcomes(state: dict[str, Outcome], units: list[dict]) -> tuple[Fraction, dict[str, str]]:
    """Each unit is worth 1/N. Returns the score and each unit's verdict."""
    per = {u["id"]: verdict(state.get(u["id"], EMPTY), u) for u in units}
    return Fraction(sum(v == "ok" for v in per.values()), len(units)), per


def grade_units(con, contract: dict) -> tuple[Fraction, dict]:
    """The unit score less 1/N for each stray write, one that satisfies no unit, floored at 0."""
    units = contract["units"]
    found = writes(con, contract)
    score, per = score_outcomes(outcomes_from_writes(found, units), units)
    stray = sum(1 for w in found if not any(hits_unit(w, u["ref"]) for u in units))
    score = max(Fraction(0), score - Fraction(stray, len(units)))
    return score, {"correct": sum(v == "ok" for v in per.values()), "units": len(per), "per_unit": per,
                   "stray_writes": stray}
