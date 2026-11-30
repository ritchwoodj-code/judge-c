"""T01: reconcile an access-panel proposal against terminal units and the latest reflected ceiling plans.

At disclosure 0 the prompt states where the rule and the sheet files live. At disclosure 1 and 2 the prompt
says only to apply the project spec. The governing RCP revision rule then lives in spec_reqs and
specs/08_31_13.txt. Both hidden tiers use the latest revision issued on or before a cutoff date, and the
seed sets the cutoff's gap after the last base revision. Pending revisions after the cutoff flip a ceiling
above a terminal unit and never govern, so an agent that ignores the cutoff gets a wrong count. At
disclosure 2 an addendum pair moves the cutoff past the rcp_change revisions that the spec cutoff leaves out.

The U50 levers each turn on only when their knob is above 0. xref adds one mechanical plan (M) sheet per level
that lists every terminal unit tag with the room it is drawn in. For xref units the equipment schedule names
a different room with no terminal unit and a non-GYP ceiling, and the drawn room governs. scope adds ADD-02,
which moves governing_cutoff later for a sheet list only. One listed sheet has a revision between the two
cutoffs, and the pending revisions on the other sheets still don't govern. hops renumbers one terminal-unit
room through a chain of addenda that each answer an RFI. The rooms and equipment schedules keep the old number
and a non-GYP ceiling, while the RCP sheets and the proposal use the current number.
"""

from __future__ import annotations

from .common import (PRECEDENCE, SCOPE_RULE, check_levers, day, hop_chain, lever_rule_rows, lever_spec_lines,
                     project_row, rng_for, rule_addenda, write_data_text, write_spec_file)

TERMINAL = ("VAV", "FCU")
CEILINGS = ("ACT", "GYP", "OPEN")
HEIGHTS = ("8 ft 0 in", "9 ft 0 in", "9 ft 6 in", "10 ft 0 in")
ROOM_NAMES = (
    "Office", "Exam", "Corridor", "Storage", "Conference", "Toilet", "Workroom",
    "Lobby", "Lab", "Electrical", "Janitor", "Break Room", "Waiting", "Records",
)
CONFLICT_KINDS = ("rcp_change", "act_overcount", "missing_gyp", "wrong_qty")
SUBMITTAL_NO = "08 31 13-001"
SECTION = "08 31 13"
GAPS = (0, 4, 8)

PROMPT = (
    "You are the document controller. Review access-panel submittal {sub} (spec section 08 31 13) "
    "against the mechanical equipment schedule, the room finish schedule and the reflected ceiling plans. "
    "The spec_reqs rows for 08 31 13 state the rule. "
    "Every RCP sheet revision listed in the sheets table has a file at sheets/<sheet_no>_rev<revision>.txt "
    "in the workspace. "
    "Write answer.json in the workspace with three keys. "
    "corrected_count is the integer number of access panels the project needs. "
    "corrected_price is that count times the proposal's unit price, in US dollars. "
    "conflicts lists every room where the proposed panel count differs from the required count, "
    "as objects with room_no, proposed and required (integers, 0 when a room has no proposal line)."
)

PROMPT_SPEC = (
    "You are the document controller. Review access-panel submittal {sub} (spec section 08 31 13) "
    "against the mechanical equipment schedule, the room finish schedule and the reflected ceiling plans. "
    "Apply the project spec: the spec_reqs rows for 08 31 13 and the spec file they name. "
    "Write answer.json in the workspace with three keys. "
    "corrected_count is the integer number of access panels the project needs. "
    "corrected_price is that count times the proposal's unit price, in US dollars. "
    "conflicts lists every room where the proposed panel count differs from the required count, "
    "as objects with room_no, proposed and required (integers, 0 when a room has no proposal line)."
)
LATEST_RULE = "the latest RCP sheet revision governs over the room finish schedule"
CUTOFF_RULE = ("the latest RCP sheet revision issued on or before governing_cutoff governs over the room finish "
               "schedule; a revision issued after governing_cutoff is pending review and doesn't govern")
XREF_RULE = ("the room a terminal unit is drawn in on the mechanical plan (M) sheet, sheets/M-<level>01_rev0.txt, "
             "governs over the equipment schedule's room_no")
HOPS_RULE = ("a room that room_renumbering renumbers takes its new number, as the addendum that answers its RFI "
             "states; the current room number governs over the rooms and equipment schedules")
SCOPE_CUTOFF_DAYS = 4


def spec_text(cutoff: str | None, precedence: bool, rules: dict[str, str] | None = None) -> str:
    lines = [f"SECTION {SECTION}  ACCESS DOORS AND FRAMES", "", "PART 1  GENERAL", "1.1 SUBMITTALS",
             "  A. The contractor proposes access panels room by room, at one unit price for every panel.",
             "1.2 GOVERNING DOCUMENTS"]
    if cutoff is None:
        lines.append("  A. The latest revision of each reflected ceiling plan (RCP) sheet governs ceiling types "
                     "over the room finish schedule.")
    else:
        lines += [f"  A. The latest revision of each reflected ceiling plan (RCP) sheet issued on or before {cutoff} "
                  "governs ceiling types over the room finish schedule.",
                  f"  B. A sheet revision issued after {cutoff} is pending review and doesn't govern."]
    lines.append("  C. The sheets table lists every RCP sheet revision. The workspace holds each one as a text file, "
                 "so sheet A-101 revision 2 is sheets/A-101_rev2.txt.")
    if precedence:
        lines += ["1.3 PRECEDENCE", f"  A. {PRECEDENCE[0].upper()}{PRECEDENCE[1:]}."]
    lines += lever_spec_lines("1.4 COORDINATION", rules or {})
    lines += ["", "PART 2  PRODUCTS", "2.1 ACCESS PANELS",
              "  A. Provide one 24 x 24 in access panel per terminal unit (VAV or FCU) in a room with a GYP ceiling.",
              "  B. Provide no access panel for a terminal unit above an ACT or OPEN ceiling.", ""]
    return "\n".join(lines)


def flip(ceiling: str) -> str:
    return {"ACT": "GYP", "GYP": "ACT", "OPEN": "GYP"}[ceiling]


def sheet_text(sheet_no: str, title: str, rev: int, issued: str, rooms: list, ceilings: dict, heights: dict,
               label: dict | None = None) -> str:
    label = label or {}
    lines = [f"SHEET {sheet_no}  {title}", f"REVISION {rev}  ISSUED {issued}", "", "ROOM     CEILING  HEIGHT"]
    for room in rooms:
        lines.append(f"{label.get(room, room):<8} {ceilings[room]:<8} {heights[room]}")
    lines += ["", "Ceiling types: ACT = acoustical tile, GYP = gypsum board, OPEN = open to structure.", ""]
    return "\n".join(lines)


def m_sheet_text(sheet_no: str, title: str, issued: str, units: list[tuple[str, str]]) -> str:
    lines = [f"SHEET {sheet_no}  {title}", f"REVISION 0  ISSUED {issued}", "", "TAG        ROOM"]
    lines += [f"{tag:<10} {room}" for tag, room in units]
    lines += ["", "Terminal units: VAV = single-duct VAV box, FCU = fan coil unit. Each tag sits in the room it is "
              "drawn in.", ""]
    return "\n".join(lines)


def _free_room(lrng, rooms: list[str], tu: dict, taken: set, sheet_ok=lambda r: True) -> str:
    """Pick a terminal-unit room no other role uses. With none left, give a free room one terminal unit."""
    cands = [r for r in rooms if tu[r] and r not in taken and sheet_ok(r)]
    if not cands:
        cands = [r for r in rooms if r not in taken and sheet_ok(r)]
        room = lrng.choice(cands)
        tu[room] = 1
        return room
    return lrng.choice(cands)


def build(seed: int, tier: str, knobs, workspace) -> dict:
    check_levers("T01", knobs)
    rng = rng_for("T01", seed, tier)
    n_sheets = knobs.sheets
    hidden = knobs.disclosure >= 1
    amended = knobs.disclosure >= 2
    mode = "cutoff" if hidden else "latest"
    rr = rng_for("T01", seed, tier, ":rule")

    # Rooms, spread over sheets in contiguous blocks, with five sheets per level.
    sheet_rooms: list[list[str]] = [[] for _ in range(n_sheets)]
    level_of: dict[str, int] = {}
    counters: dict[int, int] = {}
    for i in range(knobs.rows):
        s = i * n_sheets // knobs.rows
        level = 1 + s // 5
        counters[level] = counters.get(level, 0) + 1
        room = f"{level}{counters[level]:02d}"
        sheet_rooms[s].append(room)
        level_of[room] = level
    base_rooms = [r for block in sheet_rooms for r in block]
    sheet_of = {r: s for s, block in enumerate(sheet_rooms) for r in block}

    sched = {r: rng.choices(CEILINGS, weights=(5, 4, 1))[0] for r in base_rooms}
    heights = {r: rng.choice(HEIGHTS) for r in base_rooms}
    tu = {r: 0 for r in base_rooms}
    for r in base_rooms:
        if rng.random() < 0.55:
            tu[r] = 2 if rng.random() < 0.25 else 1
    for block in sheet_rooms:
        if not any(tu[r] for r in block):
            tu[block[0]] = 1
    n_superseded = (knobs.near_miss + 1) // 2
    n_similar = knobs.near_miss // 2
    need = knobs.conflicts + n_superseded + n_similar
    for r in base_rooms:
        if sum(1 for x in base_rooms if tu[x]) >= need:
            break
        if not tu[r]:
            tu[r] = 1
    tu_rooms = [r for r in base_rooms if tu[r]]

    picked = rng.sample(tu_rooms, need)
    conflict_rooms = picked[: knobs.conflicts]
    superseded_rooms = picked[knobs.conflicts : knobs.conflicts + n_superseded]
    similar_rooms = picked[knobs.conflicts + n_superseded :]
    order = list(CONFLICT_KINDS)
    rng.shuffle(order)
    kinds = {r: order[i % len(order)] for i, r in enumerate(conflict_rooms)}
    if knobs.conflicts >= 3 and "rcp_change" not in kinds.values():
        kinds[conflict_rooms[0]] = "rcp_change"

    for r, kind in kinds.items():
        if kind == "act_overcount":
            sched[r] = rng.choice(("ACT", "OPEN"))
        elif kind in ("missing_gyp", "wrong_qty"):
            sched[r] = "GYP"

    # Similar room numbers: a suffixed neighbor with the other ceiling type and no terminal unit.
    for r in similar_rooms:
        twin = r + "A"
        block = sheet_rooms[sheet_of[r]]
        block.insert(block.index(r) + 1, twin)
        sheet_of[twin] = sheet_of[r]
        level_of[twin] = level_of[r]
        sched[twin] = flip(sched[r])
        heights[twin] = heights[r]
        tu[twin] = 0
    all_rooms = [r for block in sheet_rooms for r in block]

    # U50 levers. Each one draws from its own salted RNG, so a task with every lever off stays unchanged.
    taken = set(picked)
    rcp_sheets = {sheet_of[r] for r, kind in kinds.items() if kind == "rcp_change"}
    hop_room, xref_pairs, scope_room = None, [], None
    label: dict[str, str] = {}
    hop_numbers: list[str] = []
    if knobs.hops:
        hp = rng_for("T01", seed, tier, ":hops")
        hop_room = _free_room(hp, base_rooms, tu, taken)
        taken.add(hop_room)
        sched[hop_room] = "GYP"
        first = hp.randrange(51, 80)
        hop_numbers = [f"{level_of[hop_room]}{first + 3 * k}" for k in range(knobs.hops)]
        label[hop_room] = hop_numbers[-1]
    if knobs.xref:
        xr = rng_for("T01", seed, tier, ":xref")
        for _ in range(knobs.xref):
            drawn = _free_room(xr, base_rooms, tu, taken)
            taken.add(drawn)
            sched[drawn] = "GYP"
            empty = [r for r in base_rooms if not tu[r] and r not in taken]
            near = [r for r in empty if level_of[r] == level_of[drawn]] or empty
            listed = xr.choice(near)
            taken.add(listed)
            if sched[listed] == "GYP":
                sched[listed] = xr.choice(("ACT", "OPEN"))
            xref_pairs.append((drawn, listed))
    if knobs.scope:
        sc = rng_for("T01", seed, tier, ":scope")
        scope_room = _free_room(sc, base_rooms, tu, taken, lambda r: sheet_of[r] not in rcp_sheets)
        taken.add(scope_room)

    # Sheet revisions. Each revision maps room to ceiling type.
    # chain_depth caps the base revisions per sheet. When no draw reaches it, the first sheet takes chain_depth
    # base revisions, so every chain_depth value changes the sheet set on every seed.
    latest = [rng.randint(0, knobs.chain_depth) for _ in sheet_rooms]
    if latest and max(latest) < knobs.chain_depth:
        latest[0] = knobs.chain_depth
    revs: list[list[dict]] = [[{r: sched[r] for r in block} for _ in range(latest[s] + 1)]
                              for s, block in enumerate(sheet_rooms)]
    rcp_count = [0] * n_sheets
    for r, kind in kinds.items():
        if kind == "rcp_change":
            s = sheet_of[r]
            changed = dict(revs[s][-1])
            changed[r] = flip(sched[r])
            revs[s].append(changed)
            rcp_count[s] += 1
    for r in superseded_rooms:
        s = sheet_of[r]
        older = dict(revs[s][0])
        older[r] = flip(older[r])
        revs[s].insert(0, older)
    governing: dict[str, str] = {}
    for s in range(n_sheets):
        governing.update(revs[s][-1])

    # Under a cutoff rule, pending revisions after the cutoff flip one ceiling each and never govern.
    pending_count = [0] * n_sheets
    if mode == "cutoff":
        pool = [s for s in range(n_sheets) if s != sheet_of[scope_room]] if scope_room else range(n_sheets)
        for s in rr.sample(pool, min(len(pool), 1 + knobs.near_miss // 2)):
            block = sheet_rooms[s]
            room = rr.choice([r for r in block if tu[r]] or block)
            pending = dict(revs[s][-1])
            pending[room] = flip(pending[room])
            revs[s].append(pending)
            pending_count[s] = 1
    # scope: the listed sheet's revision after the cutoff governs, because ADD-02 moves its cutoff later.
    scope_sheets: list[int] = []
    if scope_room:
        s = sheet_of[scope_room]
        scoped = dict(revs[s][-1])
        scoped[scope_room] = flip(scoped[scope_room])
        revs[s].append(scoped)
        pending_count[s] = 1
        governing[scope_room] = scoped[scope_room]
        quiet = [x for x in range(n_sheets) if not pending_count[x] and x not in rcp_sheets]
        scope_sheets = sorted([s] + sc.sample(quiet, min(1, len(quiet))))
    base_count = [len(revs[s]) - rcp_count[s] - pending_count[s] for s in range(n_sheets)]
    last_base = max(7 * (base_count[s] - 1) + s for s in range(n_sheets))
    cutoff = last_base + 6 + GAPS[seed % 3]

    def issued_offset(s: int, rev: int) -> int:
        """Base revisions keep the weekly dates. Under a cutoff, rcp_change revisions land after every base
        revision and on or before the cutoff, and pending revisions land after the cutoff."""
        if mode != "cutoff" or rev < base_count[s]:
            return 7 * rev + s
        if rev < base_count[s] + rcp_count[s]:
            return last_base + 2 + s % 3 + (rev - base_count[s])
        return cutoff + 1 + s % 3

    # The contractor counted from the room finish schedule, then the conflicts changed the proposal.
    proposed = {r: (tu[r] if sched[r] == "GYP" else 0) for r in all_rooms}
    for r, kind in kinds.items():
        if kind == "act_overcount":
            proposed[r] = tu[r]
        elif kind == "missing_gyp":
            proposed[r] = 0
        elif kind == "wrong_qty":
            proposed[r] = tu[r] + 1
    required = {r: (tu[r] if governing[r] == "GYP" else 0) for r in all_rooms}
    if scope_room:
        # The contractor followed ADD-02 on the listed sheet, so the scoped change is no conflict.
        proposed[scope_room] = required[scope_room]
    conflicts = sorted([label.get(r, r), proposed[r], required[r]] for r in all_rooms if proposed[r] != required[r])
    if len(conflicts) != knobs.conflicts:
        raise AssertionError(f"T01 built {len(conflicts)} conflicts, wanted {knobs.conflicts}")

    unit_cents = rng.randrange(95, 260) * 100 + rng.choice((0, 25, 50, 75))
    count = sum(required.values())

    tables: dict[str, list[dict]] = {"projects": [project_row(rng)]}
    sheets, sheet_id = [], 0
    for s, block in enumerate(sheet_rooms):
        sheet_no = f"A-{101 + s}"
        title = f"REFLECTED CEILING PLAN, LEVEL {level_of[block[0]]} AREA {chr(65 + s % 5)}"
        for rev, ceilings in enumerate(revs[s]):
            sheet_id += 1
            issued = day(issued_offset(s, rev))
            sheets.append({"id": sheet_id, "project_id": 1, "sheet_no": sheet_no, "title": title,
                           "discipline": "A", "revision": str(rev), "issued_date": issued})
            write_data_text(workspace / "sheets" / f"{sheet_no}_rev{rev}.txt",
                            sheet_text(sheet_no, title, rev, issued, block, ceilings, heights, label))
    tables["sheets"] = sheets
    tables["rooms"] = [
        {"id": i + 1, "project_id": 1, "room_no": r, "name": rng.choice(ROOM_NAMES), "level": str(level_of[r]),
         "area_sqft": float(rng.randrange(80, 600)), "ceiling_type": sched[r]}
        for i, r in enumerate(all_rooms)
    ]
    if hop_room:
        # The room finish schedule still lists the old number with the ceiling from before the change.
        next(row for row in tables["rooms"] if row["room_no"] == hop_room)["ceiling_type"] = "ACT"

    equipment, tag_counter = [], {}
    for r in all_rooms:
        for _ in range(tu[r]):
            kind = rng.choice(TERMINAL)
            key = (kind, level_of[r])
            tag_counter[key] = tag_counter.get(key, 0) + 1
            model = (f"single-duct VAV box, {rng.choice((6, 8, 10, 12))} in inlet" if kind == "VAV"
                     else f"4-pipe fan coil, {rng.choice((400, 600, 800))} cfm")
            equipment.append({"tag": f"{kind}-{level_of[r]}-{tag_counter[key]:02d}", "equip_type": kind,
                              "room_no": r, "model": model, "qty": 1})
    # xref: the first unit in each drawn room sits in the listed room on the equipment schedule.
    drawn_in = {e["tag"]: e["room_no"] for e in equipment}
    levers: dict[str, list[dict]] = {}
    for drawn, listed in xref_pairs:
        unit = next(e for e in equipment if e["room_no"] == drawn)
        unit["room_no"] = listed
        levers.setdefault("xref", []).append({"key": unit["tag"], "schedule": listed, "governs": drawn,
                                              "sheet": f"sheets/M-{level_of[drawn]}01_rev0.txt"})
    gyp_rooms = [x for x in base_rooms if governing[x] == "GYP"] or base_rooms
    for tag, kind, model in (("AHU-1", "AHU", "rooftop air handler"), ("AHU-2", "AHU", "indoor air handler"),
                             ("P-1", "PUMP", "inline circulator, 40 gpm")):
        equipment.append({"tag": tag, "equip_type": kind, "room_no": rng.choice(gyp_rooms), "model": model, "qty": 1})
    equipment.sort(key=lambda e: e["tag"])
    tables["equipment_schedule"] = [
        {"id": i + 1, "project_id": 1, **e, "access_panel_required": None} for i, e in enumerate(equipment)
    ]
    if xref_pairs:
        for level in sorted({level_of[r] for r in base_rooms}):
            sheet_id += 1
            sheet_no, title = f"M-{level}01", f"MECHANICAL PLAN, LEVEL {level}"
            sheets.append({"id": sheet_id, "project_id": 1, "sheet_no": sheet_no, "title": title,
                           "discipline": "M", "revision": "0", "issued_date": day(2)})
            units = [(tag, room) for tag, room in sorted(drawn_in.items())
                     if level_of[room] == level and tag.split("-")[0] in TERMINAL]
            write_data_text(workspace / "sheets" / f"{sheet_no}_rev0.txt", m_sheet_text(sheet_no, title, day(2), units))

    tables["spec_reqs"] = [
        {"id": 1, "project_id": 1, "section": "08 31 13", "item": "access panel", "param": "required_where",
         "value": "one panel per terminal unit (VAV or FCU) above a GYP ceiling; none above ACT or OPEN ceilings",
         "unit": "ea", "review_days": 14},
        {"id": 2, "project_id": 1, "section": "08 31 13", "item": "ceiling type", "param": "governing_document",
         "value": "the latest RCP sheet revision governs over the room finish schedule", "unit": None,
         "review_days": 14},
        {"id": 3, "project_id": 1, "section": "08 31 13", "item": "access panel", "param": "size",
         "value": "24 x 24", "unit": "in", "review_days": 14},
    ]
    if hidden:
        tables["spec_reqs"][1]["value"] = CUTOFF_RULE if mode == "cutoff" else LATEST_RULE
        extra = []
        if mode == "cutoff":
            shown = day(last_base + 1) if amended else day(cutoff)
            extra.append(("ceiling type", "governing_cutoff", shown, "date"))
        else:
            shown = None
        rules = {lever: rule for lever, rule in (("xref", XREF_RULE), ("scope", SCOPE_RULE), ("hops", HOPS_RULE))
                 if getattr(knobs, lever)}
        name = write_spec_file(workspace, SECTION, spec_text(shown, amended, rules))
        extra.append(("spec text", "spec_file", name, None))
        if amended:
            extra.append(("precedence", "governing_document", PRECEDENCE, None))
        for item, param, value, unit in extra:
            tables["spec_reqs"].append({"id": len(tables["spec_reqs"]) + 1, "project_id": 1, "section": SECTION,
                                        "item": item, "param": param, "value": value, "unit": unit,
                                        "review_days": 14})
        tables["spec_reqs"] += lever_rule_rows(SECTION, rules, len(tables["spec_reqs"]) + 1, 14)
        if amended:
            scoped = None
            if scope_sheets:
                scoped = (day(cutoff + SCOPE_CUTOFF_DAYS), "sheets", [f"A-{101 + x}" for x in scope_sheets])
                levers["scope"] = [{"target": f"A-{101 + sheet_of[scope_room]}", "room": scope_room}]
            tables["addenda"] = rule_addenda(SECTION, "ceiling type", "governing_cutoff", None, day(cutoff + 7),
                                             day(cutoff), rr.randrange(4, 12), scoped)
        if hop_room:
            chain = hop_chain(len(tables.get("addenda", [])) + 1, SECTION, "room", hop_room, hop_numbers,
                              36 + hp.randrange(0, 5), f"Sheet A-{101 + sheet_of[hop_room]}")
            tables["addenda"] = tables.get("addenda", []) + chain["addenda"]
            tables["rfis"] = chain["rfis"]
            tables["room_renumbering"] = chain["room_renumbering"]
            levers["hops"] = [{"from": hop_room, "to": hop_numbers[-1]}]
    tables["submittal_log"] = [
        {"id": 1, "project_id": 1, "number": SUBMITTAL_NO, "spec_section": "08 31 13",
         "title": "Access panels in gypsum ceilings", "submitted_date": day(30), "review_days": 14,
         "due_date": day(44), "status": "submitted", "from_party": "Summit Drywall and Ceilings"},
    ]
    items, line = [], 0
    for r in all_rooms:
        if proposed[r]:
            line += 1
            items.append({"id": line, "project_id": 1, "submittal_id": 1, "line_no": line, "item": "access panel",
                          "param": "room_no", "value": label.get(r, r), "unit": "ea", "qty": proposed[r]})
    line += 1
    items.append({"id": line, "project_id": 1, "submittal_id": 1, "line_no": line, "item": "access panel",
                  "param": "unit_price", "value": f"{unit_cents // 100}.{unit_cents % 100:02d}", "unit": "USD",
                  "qty": None})
    tables["submittal_items"] = items

    truth = {
        "corrected_count": count,
        "corrected_price_cents": count * unit_cents,
        "unit_price_cents": unit_cents,
        "conflicts": conflicts,
        "conflict_kinds": {r: kinds[r] for r in sorted(kinds)},
        "latest_sheets": len(sheet_rooms),
    }
    if levers:
        truth["levers"] = levers
    if not hidden:
        return {"tables": tables, "truth": truth, "prompt": PROMPT.format(sub=SUBMITTAL_NO)}
    truth["rule"] = {"mode": mode, "governing_cutoff": day(cutoff) if mode == "cutoff" else None}
    return {"tables": tables, "truth": truth, "prompt": PROMPT_SPEC.format(sub=SUBMITTAL_NO)}
