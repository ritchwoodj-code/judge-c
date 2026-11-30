"""T09: addenda renumber rooms, so map every affected schedule item and panel circuit to its final room number."""

from __future__ import annotations

from .common import day, project_row, rng_for, write_data_text

ROOM_NAMES = ("Office", "Exam", "Storage", "Conference", "Lab", "Workroom", "Lounge", "Records", "Waiting")
EQUIP = ("VAV", "FCU", "EF", "UH")
DEVICES = ("smoke detector", "horn/strobe", "heat detector")
LOADS = ("RECEPTACLES", "LIGHTING", "EXHAUST FAN", "UNIT HEATER", "HAND DRYER", "DATA RACK")
SOURCES = ("equipment_schedule", "door_schedule", "fa_devices", "panel")

PROMPT = (
    "You are the document controller. Addenda renumber rooms through the room_renumbering table, "
    "whose addendum_id points at an addenda row. "
    "Apply the renumberings in addendum issued_date order, so a room renumbered twice ends at its last number. "
    "An addendum that a later addenda row withdraws (param withdraws, value the withdrawn addendum number) "
    "renumbers nothing. "
    "Find every item that still shows a renumbered room: equipment_schedule, door_schedule and fa_devices rows, "
    "and panel circuits in the files panels/<sheet_no>.txt for every sheet the sheets table lists with discipline E. "
    "Write answer.json in the workspace with one key, mappings, a list of objects with ref, old_room_no and "
    "new_room_no. ref is <table>:<id> for a table row, or <sheet_no>:<circuit> for a panel circuit."
)


def panel_text(sheet_no: str, panel: str, circuits: list[tuple[int, str, str]]) -> str:
    lines = [f"SHEET {sheet_no}  PANEL SCHEDULE {panel}", "", "CKT  LOAD                  ROOM"]
    for ckt, load, room in circuits:
        lines.append(f"{ckt:<4} {load:<21} {room}")
    return "\n".join(lines + [""])


def build(seed: int, tier: str, knobs, workspace) -> dict:
    rng = rng_for("T09", seed, tier)
    rooms = [f"{level}{i:02d}" for level in (1, 2, 3) for i in range(1, 13)]
    level_of = {r: r[0] for r in rooms}
    order = list(rooms)
    rng.shuffle(order)
    n_real = knobs.conflicts + 2
    n_withdrawn = 1 + knobs.near_miss // 2
    real, withdrawn_rooms, plain = order[:n_real], order[n_real:n_real + n_withdrawn], order[n_real + n_withdrawn:]
    chained = real[:knobs.chain_depth]
    fresh: dict[str, int] = {}

    def new_number(room: str) -> str:
        lv = level_of[room]
        fresh[lv] = fresh.get(lv, 50) + 1
        return f"{lv}{fresh[lv]:02d}"

    first = {r: new_number(r) for r in real}
    second = {first[r]: new_number(r) for r in chained}
    gone = {r: new_number(r) for r in withdrawn_rooms}
    final = {r: second.get(first[r], first[r]) for r in real}

    addenda = [
        {"number": "ADD-01", "issued": day(20), "param": "renumbering", "value": "room_renumbering",
         "text": "Rooms are renumbered per the attached room renumbering list."},
        {"number": "ADD-02", "issued": day(27), "param": "renumbering", "value": "room_renumbering",
         "text": "Rooms are renumbered per the attached room renumbering list."},
        {"number": "ADD-03", "issued": day(34), "param": "renumbering", "value": "room_renumbering",
         "text": "Further room renumbering per the attached list."},
        {"number": "ADD-04", "issued": day(41), "param": "withdraws", "value": "ADD-02",
         "text": "Addendum ADD-02 is withdrawn in full. Disregard its room renumbering."},
    ]
    add_rows = [{"id": i + 1, "project_id": 1, "number": a["number"], "issued_date": a["issued"],
                 "section": "01 26 00", "item": "room numbers", "param": a["param"], "value": a["value"],
                 "unit": None, "answers_rfi": None, "text": a["text"]} for i, a in enumerate(addenda)]
    renum = [(1, r, first[r]) for r in real] + [(2, r, gone[r]) for r in withdrawn_rooms]
    renum += [(3, mid, second[mid]) for mid in sorted(second)]
    rng.shuffle(renum)
    renum_rows = [{"id": i + 1, "project_id": 1, "addendum_id": a, "old_room_no": o, "new_room_no": n}
                  for i, (a, o, n) in enumerate(renum)]

    # Items: affected ones sit in really renumbered rooms, distractors in withdrawn and untouched rooms.
    placed = [(rng.choice(SOURCES), r) for r in chained]
    placed += [(rng.choice(SOURCES), rng.choice(real)) for _ in range(knobs.rows - len(placed))]
    decoys = [(rng.choice(SOURCES), r) for r in withdrawn_rooms]
    decoys += [(rng.choice(SOURCES), rng.choice(plain)) for _ in range(knobs.rows // 2 + 2)]
    sheets = [f"E{601 + k}" for k in range(knobs.sheets)]
    circuits: dict[str, list] = {s: [] for s in sheets}
    tables = {"equipment_schedule": [], "door_schedule": [], "fa_devices": []}
    entries = [(src, room, True) for src, room in placed] + [(src, room, False) for src, room in decoys]
    entries += [("panel", rng.choice(plain), False) for _ in range(len(sheets))]
    rng.shuffle(entries)
    mappings, chain_refs, withdrawn_refs = [], [], []
    for src, room, affected in entries:
        if src == "panel":
            sheet = min(sheets, key=lambda s: (len(circuits[s]), rng.random()))
            ckt = 2 * len(circuits[sheet]) + 1
            circuits[sheet].append((ckt, rng.choice(LOADS), room))
            ref = f"{sheet}:{ckt}"
        else:
            rows = tables[src]
            rid = len(rows) + 1
            if src == "equipment_schedule":
                rows.append({"id": rid, "project_id": 1, "tag": f"{rng.choice(EQUIP)}-{rid}", "room_no": room,
                             "equip_type": rng.choice(EQUIP), "model": f"M-{rng.randrange(10, 99)}", "qty": 1})
            elif src == "door_schedule":
                rows.append({"id": rid, "project_id": 1, "door_no": f"D{rid:03d}", "room_no": room,
                             "fire_rating_min": rng.choice((0, 0, 20, 45)), "hardware_set": f"HW-{rng.randrange(1, 6)}",
                             "width_in": 36.0, "height_in": 84.0})
            else:
                rows.append({"id": rid, "project_id": 1, "device_tag": f"FA-{rid:03d}", "room_no": room,
                             "device_type": rng.choice(DEVICES), "candela": None, "mounting": "ceiling",
                             "mounting_height_in": None})
            ref = f"{src}:{rid}"
        if affected:
            mappings.append([ref, room, final[room]])
            if room in chained:
                chain_refs.append([ref, room, first[room], final[room]])
        elif room in gone:
            withdrawn_refs.append([ref, room, gone[room]])

    sheet_rows = []
    for k, sheet in enumerate(sheets):
        sheet_rows.append({"id": k + 1, "project_id": 1, "sheet_no": sheet, "title": f"PANEL SCHEDULE LP-{k + 1}",
                           "discipline": "E", "revision": "0", "issued_date": day(5)})
        write_data_text(workspace / "panels" / f"{sheet}.txt", panel_text(sheet, f"LP-{k + 1}", circuits[sheet]))
    sheet_rows.append({"id": len(sheets) + 1, "project_id": 1, "sheet_no": "A101", "title": "FLOOR PLAN LEVEL 1",
                       "discipline": "A", "revision": "2", "issued_date": day(5)})
    room_rows = [{"id": i + 1, "project_id": 1, "room_no": r, "name": rng.choice(ROOM_NAMES), "level": level_of[r],
                  "area_sqft": float(rng.randrange(90, 600)), "ceiling_type": "ACT"} for i, r in enumerate(rooms)]
    out = {"projects": [project_row(rng)], "sheets": sheet_rows, "rooms": room_rows,
           "room_renumbering": renum_rows, "addenda": add_rows, **tables}
    truth = {"mappings": sorted(mappings), "chained": chain_refs, "withdrawn": withdrawn_refs}
    return {"tables": out, "truth": truth, "prompt": PROMPT}
