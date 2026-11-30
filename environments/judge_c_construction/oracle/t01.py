"""T01 oracle: read every governing RCP sheet, count terminal units above GYP ceilings, write answer.json.

The governing revision of a sheet is its latest one. When spec_reqs or a later addendum states a
governing_cutoff date, it is the latest revision issued on or before that date. A scoped addendum moves the
cutoff only for the sheets it lists. A terminal unit sits in the room its mechanical plan (M) sheet draws it
in, when an M sheet lists it, and room_renumbering then moves that room to its current number. The oracle
reads a lever's source, the M sheets or room_renumbering, only when spec_reqs states that lever's rule.
"""

from __future__ import annotations

import json
from decimal import Decimal

from .tools import apply_scope, drawn, governing, renumber

SECTION = "08 31 13"
CUTOFF = (SECTION, "ceiling type", "governing_cutoff")
TERMINAL = ("VAV", "FCU")
CEILINGS = ("ACT", "GYP", "OPEN")


def parse_sheet(text: str) -> dict[str, str]:
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] in CEILINGS and parts[0] != "ROOM":
            out[parts[0]] = parts[1]
    return out


def parse_m_sheet(text: str) -> dict[str, str]:
    """Map each terminal unit tag on a mechanical plan sheet to the room it is drawn in."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0].split("-")[0] in TERMINAL:
            out[parts[0]] = parts[1]
    return out


def solve(tools, *, drawn=drawn, apply_scope=apply_scope, renumber=renumber) -> None:
    spec = tools.rows(f"SELECT id, section, item, param, value FROM spec_reqs WHERE section = '{SECTION}'")
    adds = tools.rows("SELECT id, issued_date, section, item, param, value, scope FROM addenda"
                      f" WHERE section = '{SECTION}'")
    gov = governing(spec, adds)
    levers = {r["param"] for r in spec if r["section"] == SECTION and r["item"] == "precedence"}
    latest: dict[str, int] = {}
    sheets = tools.rows("SELECT sheet_no, revision, issued_date FROM sheets WHERE title LIKE 'REFLECTED CEILING PLAN%'")
    for row in sheets:
        cutoff = apply_scope(gov, adds, row["sheet_no"]).get(CUTOFF)
        if cutoff is not None and row["issued_date"] > cutoff:
            continue
        rev = int(row["revision"])
        latest[row["sheet_no"]] = max(rev, latest.get(row["sheet_no"], -1))
    ceilings = {r["room_no"]: r["ceiling_type"] for r in tools.rows("SELECT room_no, ceiling_type FROM rooms")}
    for sheet_no in sorted(latest):
        got = tools.read_file(f"sheets/{sheet_no}_rev{latest[sheet_no]}.txt")
        ceilings.update(parse_sheet(got.get("content", "")))

    located: dict[str, str] = {}
    m_latest: dict[str, int] = {}
    m_rows = (tools.rows("SELECT sheet_no, revision FROM sheets WHERE title LIKE 'MECHANICAL PLAN%'")
              if "xref_rule" in levers else [])
    for row in m_rows:
        m_latest[row["sheet_no"]] = max(int(row["revision"]), m_latest.get(row["sheet_no"], -1))
    for sheet_no in sorted(m_latest):
        got = tools.read_file(f"sheets/{sheet_no}_rev{m_latest[sheet_no]}.txt")
        located.update(parse_m_sheet(got.get("content", "")))
    steps = (tools.rows("SELECT addendum_id, old_room_no, new_room_no FROM room_renumbering ORDER BY id")
             if "hops_rule" in levers else [])

    units: dict[str, int] = {}
    for row in tools.rows("SELECT tag, room_no, equip_type, qty FROM equipment_schedule"):
        if row["equip_type"] in TERMINAL:
            room = renumber(drawn(row["tag"], row["room_no"], located), steps)
            units[room] = units.get(room, 0) + int(row["qty"] or 1)
    required = {room: n for room, n in units.items() if ceilings.get(room) == "GYP"}

    proposed: dict[str, int] = {}
    unit_price = Decimal(0)
    items = tools.rows(
        "SELECT i.param, i.value, i.qty FROM submittal_items i JOIN submittal_log s ON s.id = i.submittal_id"
        " WHERE s.spec_section = '08 31 13' ORDER BY i.line_no"
    )
    for row in items:
        if row["param"] == "room_no":
            proposed[row["value"]] = proposed.get(row["value"], 0) + int(row["qty"])
        elif row["param"] == "unit_price":
            unit_price = Decimal(row["value"])

    count = sum(required.values())
    conflicts = []
    for room in sorted(set(required) | set(proposed)):
        p, r = proposed.get(room, 0), required.get(room, 0)
        if p != r:
            conflicts.append({"room_no": room, "proposed": p, "required": r})
    price = (unit_price * count).quantize(Decimal("0.01"))
    answer = {"corrected_count": count, "corrected_price": float(price), "conflicts": conflicts}
    tools.write_file("answer.json", json.dumps(answer, indent=2))
