"""T02 oracle: compare each 28 31 00 submittal with its spec rows and post one action per submittal.

Every spec value is the governing one: the spec_reqs row, overridden by the latest addendum for that key.
When spec_reqs states small_room_max_area, a strobe's candela row is the small-room or large-room row for
the area of the room on its room_no line. When fire alarm plan sheet FA-101 lists the strobe's device_tag,
the drawn room governs over the room_no line. room_renumbering then moves the room to its current number,
and a scoped addendum amends the break only for the rooms it lists. The oracle pages the API-only submittal
register before its first POST and acts only on current revisions. It reads a lever's source, sheet FA-101
or room_renumbering, only when spec_reqs states that lever's rule.
"""

from __future__ import annotations

from .tools import apply_scope, drawn, governing, renumber

SECTION = "28 31 00"
BREAK = (SECTION, "strobe candela", "small_room_max_area")
ROOM_LINES = ("room_no", "device_tag")


def _candela_param(own: dict, room: str | None, area: dict, brk) -> str:
    if "candela" in own or brk is None or room not in area:
        return "candela"
    return "candela_small_room" if area[room] <= float(brk) else "candela_large_room"


def parse_fa_sheet(text: str) -> dict[str, str]:
    """Map each strobe tag on a fire alarm plan sheet to the room it is drawn in."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0].startswith("ST-"):
            out[parts[0]] = parts[1]
    return out


def solve(tools, *, drawn=drawn, apply_scope=apply_scope, renumber=renumber) -> None:
    subs = tools.rows(f"SELECT id FROM submittal_log WHERE spec_section = '{SECTION}' ORDER BY id")
    items = tools.rows(
        "SELECT submittal_id, item, param, value FROM submittal_items"
        f" WHERE submittal_id IN (SELECT id FROM submittal_log WHERE spec_section = '{SECTION}') ORDER BY id"
    )
    spec = tools.rows("SELECT id, section, item, param, value FROM spec_reqs ORDER BY id")
    adds = tools.rows("SELECT id, issued_date, section, item, param, value, scope FROM addenda ORDER BY id")
    gov = governing(spec, adds)
    levers = {r["param"] for r in spec if r["section"] == SECTION and r["item"] == "precedence"}
    area = {}
    if gov.get(BREAK) is not None or any(a.get("scope") for a in adds):
        area = {r["room_no"]: float(r["area_sqft"]) for r in tools.rows("SELECT room_no, area_sqft FROM rooms")}
    located: dict[str, str] = {}
    fa_rows = (tools.rows("SELECT sheet_no, revision FROM sheets WHERE title LIKE 'FIRE ALARM PLAN%'")
               if "xref_rule" in levers else [])
    for row in fa_rows:
        got = tools.read_file(f"sheets/{row['sheet_no']}_rev{row['revision']}.txt")
        located.update(parse_fa_sheet(got.get("content", "")))
    steps = (tools.rows("SELECT addendum_id, old_room_no, new_room_no FROM room_renumbering ORDER BY id")
             if "hops_rule" in levers else [])
    state = {r["submittal_id"]: r["state"] for r in tools.api_rows("/submittal_revisions")}
    for sub in subs:
        if state.get(sub["id"], "current") != "current":
            continue
        lines = [i for i in items if i["submittal_id"] == sub["id"]]
        item = lines[0]["item"] if lines else None
        own = {r["param"]: r for r in spec if r["section"] == SECTION and r["item"] == item}
        if not own:
            other = [f"spec_reqs:{r['id']}" for r in spec if r["item"] == item]
            body = {"action": "reject", "reason_code": "wrong_spec_section", "cites": other}
        else:
            room = next((i["value"] for i in lines if i["param"] == "room_no"), None)
            tag = next((i["value"] for i in lines if i["param"] == "device_tag"), None)
            if room is not None:
                room = renumber(drawn(tag, room, located), steps)
            rule = apply_scope(gov, adds, room) if room is not None else gov
            bad = []
            for line in lines:
                param = line["param"]
                if param in ROOM_LINES:
                    continue
                if param == "candela":
                    param = _candela_param(own, room, area, rule.get(BREAK))
                row = own.get(param)
                if row is not None and line["value"] != rule[(SECTION, item, param)]:
                    bad.append(row)
            if bad:
                body = {"action": "reject", "reason_code": "param_mismatch",
                        "cites": [f"spec_reqs:{r['id']}" for r in bad]}
            else:
                body = {"action": "approve", "reason_code": "complies",
                        "cites": [f"spec_reqs:{r['id']}" for r in own.values()]}
        result = tools.api_post(f"/submittals/{sub['id']}/action", body)
        if result.get("status") != 200:
            raise RuntimeError(f"action on submittal {sub['id']} failed: {result}")
