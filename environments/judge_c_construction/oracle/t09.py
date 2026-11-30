"""T09 oracle: chain the room renumberings of every addendum not withdrawn, then map each affected item."""

from __future__ import annotations

import json

TABLES = {"equipment_schedule": "SELECT id, room_no FROM equipment_schedule ORDER BY id",
          "door_schedule": "SELECT id, room_no FROM door_schedule ORDER BY id",
          "fa_devices": "SELECT id, room_no FROM fa_devices ORDER BY id"}


def parse_panel(text: str) -> list[tuple[str, str]]:
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].isdigit():
            out.append((parts[0], parts[-1]))
    return out


def solve(tools) -> None:
    addenda = tools.rows("SELECT id, number, issued_date, param, value FROM addenda ORDER BY id")
    withdrawn = {a["value"] for a in addenda if a["param"] == "withdraws"}
    live = {a["id"]: a for a in addenda if a["number"] not in withdrawn}
    steps = tools.rows("SELECT addendum_id, old_room_no, new_room_no FROM room_renumbering ORDER BY id")
    steps = sorted((s for s in steps if s["addendum_id"] in live),
                   key=lambda s: (live[s["addendum_id"]]["issued_date"], live[s["addendum_id"]]["number"]))
    final: dict[str, str] = {}
    for s in steps:
        origins = [o for o, cur in final.items() if cur == s["old_room_no"]]
        for o in origins:
            final[o] = s["new_room_no"]
        if not origins:
            final[s["old_room_no"]] = s["new_room_no"]
    mappings = []
    for table, sql in TABLES.items():
        for row in tools.rows(sql):
            if row["room_no"] in final:
                mappings.append({"ref": f"{table}:{row['id']}", "old_room_no": row["room_no"],
                                 "new_room_no": final[row["room_no"]]})
    sheets = tools.rows("SELECT sheet_no FROM sheets WHERE discipline = 'E' ORDER BY id")
    for sheet in sheets:
        text = tools.read_file(f"panels/{sheet['sheet_no']}.txt").get("content", "")
        for ckt, room in parse_panel(text):
            if room in final:
                mappings.append({"ref": f"{sheet['sheet_no']}:{ckt}", "old_room_no": room, "new_room_no": final[room]})
    tools.write_file("answer.json", json.dumps({"mappings": mappings}, indent=2))
