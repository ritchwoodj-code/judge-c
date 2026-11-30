"""T05 oracle: build each door's required hardware, add a closer for rated doors, and act on each submittal.

The closer threshold comes from spec_reqs and addenda when they state one. With no rule row, a door needs a
closer when its rating is above 0, as the disclosure 0 prompt says. A scoped addendum amends the threshold
only for the doors it lists. room_renumbering moves the door number in a submittal title to its current
number, and door hardware schedule sheet A-601, when present, governs the door's hardware set. hardware_sets
and the submittal register are API-only, so the oracle pages both list routes before its first POST, which
keeps stale reads away. The oracle reads a lever's source, sheet A-601 or room_renumbering, only when
spec_reqs states that lever's rule.
"""

from __future__ import annotations

import re

from .tools import apply_scope, drawn, governing, renumber

SECTION = "08 71 00"
TITLE_RE = re.compile(r"Door (\S+) hardware")
RULE = (SECTION, "door closer", "closer_min_fire_rating")


def parse_hw_sheet(text: str) -> dict[str, str]:
    """Map each door on a door hardware schedule sheet to its hardware set."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].startswith("HW-"):
            out[parts[0]] = parts[1]
    return out


def solve(tools, *, drawn=drawn, apply_scope=apply_scope, renumber=renumber) -> None:
    subs = tools.rows(f"SELECT id, title FROM submittal_log WHERE spec_section = '{SECTION}' ORDER BY id")
    items = tools.rows(
        "SELECT submittal_id, item, qty FROM submittal_items"
        f" WHERE submittal_id IN (SELECT id FROM submittal_log WHERE spec_section = '{SECTION}') ORDER BY id"
    )
    doors = {r["door_no"]: r for r in tools.rows("SELECT id, door_no, fire_rating_min, hardware_set FROM door_schedule")}
    spec = tools.rows(f"SELECT id, section, item, param, value FROM spec_reqs WHERE section = '{SECTION}'")
    adds = tools.rows("SELECT id, issued_date, section, item, param, value, scope FROM addenda"
                      f" WHERE section = '{SECTION}'")
    gov = governing(spec, adds)
    levers = {r["param"] for r in spec if r["section"] == SECTION and r["item"] == "precedence"}
    assigned: dict[str, str] = {}
    hw_rows = (tools.rows("SELECT sheet_no, revision FROM sheets WHERE title = 'DOOR HARDWARE SCHEDULE'")
               if "xref_rule" in levers else [])
    for row in hw_rows:
        got = tools.read_file(f"sheets/{row['sheet_no']}_rev{row['revision']}.txt")
        assigned.update(parse_hw_sheet(got.get("content", "")))
    steps = (tools.rows("SELECT addendum_id, old_room_no, new_room_no FROM room_renumbering ORDER BY id")
             if "hops_rule" in levers else [])
    sets: dict[str, dict[str, tuple[int, str]]] = {}
    for r in sorted(tools.api_rows("/hardware_sets"), key=lambda r: r["id"]):
        sets.setdefault(r["set_no"], {})[r["item_code"]] = (int(r["qty"]), f"hardware_sets:{r['id']}")
    state = {r["submittal_id"]: r["state"] for r in tools.api_rows("/submittal_revisions")}
    for sub in subs:
        if state.get(sub["id"], "current") != "current":
            continue
        door = doors.get(renumber(TITLE_RE.fullmatch(sub["title"]).group(1), steps))
        if door is None:
            continue
        required = dict(sets.get(drawn(door["door_no"], door["hardware_set"], assigned), {}))
        threshold = apply_scope(gov, adds, door["door_no"]).get(RULE)
        rating = door["fire_rating_min"] or 0
        needs_closer = rating >= int(threshold) if threshold is not None else rating > 0
        if needs_closer and "CL" not in required:
            required["CL"] = (1, f"door_schedule:{door['id']}")
        have = {i["item"]: int(i["qty"]) for i in items if i["submittal_id"] == sub["id"]}
        missing = [cite for code, (_q, cite) in sorted(required.items()) if code not in have]
        wrong = [cite for code, (q, cite) in sorted(required.items()) if code in have and have[code] != q]
        if missing:
            body = {"action": "reject", "reason_code": "missing_item", "cites": missing}
        elif wrong:
            body = {"action": "reject", "reason_code": "qty_mismatch", "cites": wrong}
        else:
            body = {"action": "approve", "reason_code": "complies", "cites": []}
        result = tools.api_post(f"/submittals/{sub['id']}/action", body)
        if result.get("status") != 200:
            raise RuntimeError(f"action on submittal {sub['id']} failed: {result}")
