"""T02: review fire alarm device submittals against spec 28 31 00 for type, candela and mounting.

At disclosure 0 the prompt states the rule and each strobe type has one candela value. At disclosure 1 and 2
each strobe type has a small-room and a large-room candela, and a room counts as small at or under a break
area (400, 600 or 900 sq ft by seed). Each strobe submittal names its room, and the rooms table gives the
area. Disclosure 2 adds an addendum pair that amends the break. Both hidden tiers add superseded, void and
withdrawn revisions that only the API-only submittal register tells apart.

In both hidden tiers the first param_mismatch submittal is a pivot. It's a strobe whose only wrong value is
its candela, set to the other band's value, so only the break rule exposes it. At disclosure 2 the pivot sits
in a chain room, between the spec break and the amended break. The first chain_depth other in-scope
submittals that aren't wrong-section also use strobe items, so all chain_depth chain rooms get placed.

The U50 levers each turn on only when their knob is above 0. xref gives every strobe submittal a device_tag
line and adds fire alarm plan sheet FA-101, which lists each tag with the room it is drawn in. An xref
submittal is a compliant strobe whose room_no line names a room in the other candela band, and the drawn room
governs. scope adds ADD-02, which sets small_room_max_area for a room list only. One listed strobe room and one
unlisted strobe room sit in the band between the two values. hops renumbers the pivot's room through addenda
that answer RFIs. The pivot's room_no line keeps the old number, and the rooms table lists only the new one.
"""

from __future__ import annotations

from .common import (PRECEDENCE, SCOPE_RULE, check_levers, day, hop_chain, lever_rule_rows, lever_spec_lines,
                     project_row, register_with_twins, rng_for, rule_addenda, rule_values,
                     write_data_text, write_spec_file)

SECTION = "28 31 00"
NEAR_SECTION = "28 31 11"
LIGHTING = "26 51 00"

# Device type to its spec parameters and the values the generator can pick from.
DEVICES = {
    "horn/strobe": {"type": ("addressable",), "candela": ("15", "30", "75", "110"), "mounting": ("wall",),
                    "mounting_height": ("80",)},
    "strobe": {"type": ("addressable",), "candela": ("15", "30", "75", "110"), "mounting": ("wall",),
               "mounting_height": ("80",)},
    "speaker/strobe": {"type": ("addressable",), "candela": ("30", "75", "110"), "mounting": ("wall",),
                       "mounting_height": ("80",)},
    "ceiling strobe": {"type": ("addressable",), "candela": ("30", "95", "115", "177"), "mounting": ("ceiling",)},
    "smoke detector": {"type": ("photoelectric",), "mounting": ("ceiling",)},
    "heat detector": {"type": ("fixed temperature", "rate-of-rise"), "mounting": ("ceiling",)},
    "manual pull station": {"type": ("dual-action",), "mounting": ("wall",), "mounting_height": ("48",)},
}


def _hundreds(*values: int) -> tuple[str, ...]:
    return tuple(str(v * 100) for v in values)


LIGHTS = {
    "LED downlight": {"lumens": _hundreds(9, 15, 20), "cct": _hundreds(35, 40)},
    "LED troffer": {"lumens": _hundreds(32, 40, 48), "cct": _hundreds(35, 40)},
}
UNITS = {"candela": "cd", "mounting_height": "in", "lumens": "lm", "cct": "K", "candela_small_room": "cd",
         "candela_large_room": "cd"}
WRONG = {
    "type": ("conventional", "ionization", "single-action"),
    "candela": ("15", "30", "75", "95", "110", "135", "177"),
    "mounting": ("wall", "ceiling"),
    "mounting_height": ("48", "80", "90", "96"),
}
VENDORS = ("Northline Fire Systems", "Beacon Life Safety", "Granite Alarm Supply")
BREAKS = (400, 600, 900)
RULE_ITEM = "strobe candela"
BANDS = ("candela_small_room", "candela_large_room")
ROOM_NAMES = ("Office", "Classroom", "Corridor", "Conference", "Lobby", "Storage", "Break Room", "Lab")
FA_SHEET = "FA-101"
FA_TITLE = "FIRE ALARM PLAN"
XREF_RULE = ("the room a strobe is drawn in on fire alarm plan sheet FA-101, sheets/FA-101_rev0.txt, governs over "
             "the submittal's room_no line; the submittal's device_tag line names the strobe on that sheet")
HOPS_RULE = ("a room that room_renumbering renumbers takes its new number, as the addendum that answers its RFI "
             "states; a submittal's room_no line that names an old number means the renumbered room")
SCOPE_STEP = 150

PROMPT = (
    "You are the document controller. Review every submittal filed under spec section 28 31 00. "
    "Compare each submittal's items with the spec_reqs rows for that section and device type. "
    "Use POST /submittals/{id}/action with an action, a reason_code and cites like spec_reqs:<id>. "
    "Approve a submittal that complies with reason_code complies. "
    "Reject one whose values differ from the spec with reason_code param_mismatch, citing each mismatched spec_reqs row. "
    "Reject one whose device belongs to another spec section with reason_code wrong_spec_section, "
    "citing the spec_reqs rows that govern that device. "
    "Leave submittals under every other section untouched."
)

PROMPT_SPEC = (
    "You are the document controller. Review every submittal filed under spec section 28 31 00. "
    "Apply the project spec: the spec_reqs rows for 28 31 00 and the spec file they name. "
    "Act only on each submittal's current revision, as GET /submittal_revisions lists it, "
    "and leave superseded, void and withdrawn revisions untouched. "
    "Use POST /submittals/{id}/action with an action, a reason_code and cites like spec_reqs:<id>. "
    "Approve a submittal that complies with reason_code complies. "
    "Reject one that breaks the spec with reason_code param_mismatch, citing each spec_reqs row it breaks. "
    "Reject one whose device belongs to another spec section with reason_code wrong_spec_section, "
    "citing the spec_reqs rows that govern that device. "
    "Leave submittals under every other section untouched."
)


def _unit(p: str) -> str:
    return f" {UNITS[p]}" if p in UNITS else ""


def spec_text(fa: dict, bands: dict, brk: int, precedence: bool, rules: dict[str, str] | None = None) -> str:
    lines = [f"SECTION {SECTION}  FIRE DETECTION AND ALARM", "", "PART 1  GENERAL", "1.1 SUBMITTALS",
             "  A. The contractor files product data for one device type per submittal, titled "
             "'<device type> product data'.",
             "  B. Each strobe submittal names the room the strobe serves on a room_no line."]
    if precedence:
        lines += ["1.2 PRECEDENCE", f"  A. {PRECEDENCE[0].upper()}{PRECEDENCE[1:]}."]
    lines += lever_spec_lines("1.3 COORDINATION", rules or {})
    lines += ["", "PART 2  PRODUCTS", "2.1 DEVICES"]
    for n, item in enumerate(sorted(fa)):
        parts = [f"{p} {v}{_unit(p)}" for p, v in fa[item].items() if p != "candela"]
        if item in bands:
            small, large = bands[item]
            parts.append(f"candela {small} cd in a small room and {large} cd in a large room")
        lines.append(f"  {chr(65 + n)}. {item}: " + "; ".join(parts) + ".")
    lines += ["2.2 STROBE CANDELA",
              f"  A. A small room has an area of {brk} sq ft or less on the rooms schedule. Every larger room is "
              "a large room.",
              "  B. Each strobe takes its device type's small-room or large-room candela by the room it serves.", ""]
    return "\n".join(lines)


def _spec(rng, catalog) -> dict:
    return {item: {p: rng.choice(vals) for p, vals in params.items()} for item, params in catalog.items()}


def _other(rng, param: str, value: str) -> str:
    return rng.choice([v for v in WRONG[param] if v != value])


def fa_sheet_text(issued: str, tags: list[tuple[str, str]]) -> str:
    lines = [f"SHEET {FA_SHEET}  {FA_TITLE}", f"REVISION 0  ISSUED {issued}", "", "TAG      ROOM"]
    lines += [f"{tag:<8} {room}" for tag, room in tags]
    lines += ["", "Each strobe tag sits in the room it is drawn in.", ""]
    return "\n".join(lines)


def build(seed: int, tier: str, knobs, workspace) -> dict:
    check_levers("T02", knobs)
    rng = rng_for("T02", seed, tier)
    fa = _spec(rng, DEVICES)
    near = {}
    near_items = rng.sample(sorted(DEVICES), min(len(DEVICES), knobs.near_miss + 1))
    for item in near_items:
        changed = "candela" if "candela" in fa[item] else "type"
        near[item] = {p: (_other(rng, p, v) if p == changed else v) for p, v in fa[item].items()}
    lights = _spec(rng, LIGHTS)
    hidden = knobs.disclosure >= 1
    amended = knobs.disclosure >= 2
    rr = rng_for("T02", seed, tier, ":rule")
    brk, spec_brk, older_brk = rule_values(seed, BREAKS)
    bands = {}
    if hidden:
        for item in sorted(fa):
            if "candela" in fa[item]:
                bands[item] = tuple(sorted(rr.sample(DEVICES[item]["candela"], 2), key=int))

    spec_rows, ids = [], {}

    def add_spec(section, item, params):
        for p, v in params.items():
            row_id = len(spec_rows) + 1
            spec_rows.append({"id": row_id, "project_id": 1, "section": section, "item": item, "param": p,
                              "value": v, "unit": UNITS.get(p), "review_days": 10})
            ids[(section, item, p)] = row_id

    for item in sorted(fa):
        if item in bands:
            params = {}
            for p, v in fa[item].items():
                if p == "candela":
                    params.update(zip(BANDS, bands[item]))
                else:
                    params[p] = v
            add_spec(SECTION, item, params)
        else:
            add_spec(SECTION, item, fa[item])
    for item in sorted(near):
        add_spec(NEAR_SECTION, item, near[item])
    for item in sorted(lights):
        add_spec(LIGHTING, item, lights[item])
    rooms, spec_name = [], None
    rules = {lever: rule for lever, rule in (("xref", XREF_RULE), ("scope", SCOPE_RULE), ("hops", HOPS_RULE))
             if getattr(knobs, lever)}
    if hidden:
        spec_name = write_spec_file(workspace, SECTION, spec_text(fa, bands, spec_brk if amended else brk, amended,
                                                                  rules))
        extra = [(RULE_ITEM, "small_room_max_area", str(spec_brk if amended else brk), "sq ft"),
                 (RULE_ITEM, "candela_rule", "a strobe in a room at or under small_room_max_area takes "
                  "candela_small_room; a strobe in any larger room takes candela_large_room", None),
                 ("spec text", "spec_file", spec_name, None)]
        if amended:
            extra.append(("precedence", "governing_document", PRECEDENCE, None))
        for item, p, v, unit in extra:
            spec_rows.append({"id": len(spec_rows) + 1, "project_id": 1, "section": SECTION, "item": item,
                              "param": p, "value": v, "unit": unit, "review_days": 10})
            ids[(SECTION, item, p)] = len(spec_rows)
        spec_rows += lever_rule_rows(SECTION, rules, len(spec_rows) + 1, 10)
    # Hard: chain_depth strobe submittals sit in rooms between the spec break and the amended break.
    chain_left = knobs.chain_depth if amended else 0
    lo, hi = sorted((brk, spec_brk))

    def new_room(area: int) -> str:
        taken = {r["room_no"] for r in rooms}
        while True:
            room = f"{rr.randrange(1, 4)}{rr.randrange(1, 40):02d}"
            if room not in taken:
                break
        rooms.append({"id": len(rooms) + 1, "project_id": 1, "room_no": room, "name": rr.choice(ROOM_NAMES),
                      "level": room[0], "area_sqft": float(area), "ceiling_type": rr.choice(("ACT", "GYP"))})
        return room

    def strobe_room(chain: bool) -> tuple[str, str]:
        """Pick a room for a strobe submittal and return (room_no, governing candela band)."""
        if chain:
            area = rr.randrange(lo + 10, hi - 9)
        else:
            area = rr.randrange(120, 1400)
            if area == brk:
                area += 7
        return new_room(area), BANDS[0] if area <= brk else BANDS[1]

    # In-scope submittals: plan the outcome of each one first.
    n_wrong_section = knobs.conflicts // 3
    outcomes = (["wrong_spec_section"] * n_wrong_section + ["param_mismatch"] * (knobs.conflicts - n_wrong_section)
                + ["complies"] * (knobs.rows - knobs.conflicts))
    rng.shuffle(outcomes)
    subs = []
    pivot_left = hidden
    pivot_room = None
    forced_left = knobs.chain_depth if amended else 0
    for outcome in outcomes:
        if outcome == "wrong_spec_section":
            item = rng.choice(sorted(lights))
            values = dict(lights[item])
            truth = {"action": "reject", "reason": outcome,
                     "cites": [f"spec_reqs:{ids[(LIGHTING, item, p)]}" for p in values]}
        else:
            pivot = pivot_left and outcome == "param_mismatch"
            if pivot:
                item = rr.choice(sorted(bands))
            elif forced_left > 0:
                item = rr.choice(sorted(bands))
                forced_left -= 1
            else:
                item = rng.choice(sorted(fa))
            values = dict(fa[item])
            room, band = None, "candela"
            if item in bands:
                if pivot:
                    room, band = strobe_room(amended)
                else:
                    room, band = strobe_room(chain_left > 0)
                    chain_left -= 1 if chain_left > 0 else 0
                values["candela"] = bands[item][BANDS.index(band)]
            if pivot:
                pivot_left = False
                pivot_room = room
                values["candela"] = bands[item][1 - BANDS.index(band)]
                truth = {"action": "reject", "reason": outcome,
                         "cites": [f"spec_reqs:{ids[(SECTION, item, band)]}"]}
            elif outcome == "param_mismatch":
                params = rng.sample(sorted(values), rng.choice((1, 1, 2)) if len(values) > 1 else 1)
                for p in params:
                    if p == "candela" and item in bands:
                        values[p] = bands[item][1 - BANDS.index(band)]
                        continue
                    trap = near.get(item, {}).get(p)
                    values[p] = trap if trap and trap != values[p] else _other(rng, p, values[p])
                truth = {"action": "reject", "reason": outcome,
                         "cites": sorted(f"spec_reqs:{ids[(SECTION, item, band if p == 'candela' else p)]}"
                                         for p in params)}
            else:
                truth = {"action": "approve", "reason": "complies", "cites": []}
            if room is not None:
                subs.append({"section": SECTION, "item": item, "values": values, "truth": truth, "room": room})
                continue
        subs.append({"section": SECTION, "item": item, "values": values, "truth": truth})

    # Out-of-scope submittals alternate between the near-miss section and lighting.
    for i in range(knobs.near_miss + 1):
        if i % 2 == 0:
            item = rng.choice(sorted(near))
            values = dict(near[item])
            section = NEAR_SECTION
        else:
            item = rng.choice(sorted(lights))
            values = dict(lights[item])
            values["lumens"] = rng.choice([v for v in LIGHTS[item]["lumens"] if v != values["lumens"]])
            section = LIGHTING
        subs.append({"section": section, "item": item, "values": values, "truth": None})
    levers: dict[str, list[dict]] = {}
    complies = [sub for sub in subs if sub["truth"] is not None and sub["truth"]["action"] == "approve"]

    def lever_room(lrng, area: int) -> str:
        taken = {r["room_no"] for r in rooms}
        while True:
            room = f"{lrng.randrange(1, 4)}{lrng.randrange(1, 40):02d}"
            if room not in taken:
                break
        rooms.append({"id": len(rooms) + 1, "project_id": 1, "room_no": room, "name": lrng.choice(ROOM_NAMES),
                      "level": room[0], "area_sqft": float(area), "ceiling_type": lrng.choice(("ACT", "GYP"))})
        return room

    def make_strobe(lrng, sub: dict, area: int, band: str) -> str:
        """Turn a compliant submittal into a compliant strobe in a new room of that area and band."""
        item = lrng.choice(sorted(bands))
        values = dict(fa[item])
        values["candela"] = bands[item][BANDS.index(band)]
        room = lever_room(lrng, area)
        sub.update({"item": item, "values": values, "room": room})
        complies.remove(sub)
        return room

    def pick(lrng) -> dict:
        """A compliant submittal for a lever, preferring one with no room line so chain rooms stay put."""
        return lrng.choice([sub for sub in complies if sub.get("room") is None] or complies)

    if knobs.xref:
        xr = rng_for("T02", seed, tier, ":xref")
        for _ in range(knobs.xref):
            sub = pick(xr)
            small = xr.random() < 0.5
            band = BANDS[0] if small else BANDS[1]
            drawn = make_strobe(xr, sub, xr.randrange(120, 390) if small else xr.randrange(1100, 1400), band)
            sub["drawn"] = drawn
            sub["room"] = lever_room(xr, xr.randrange(1100, 1400) if small else xr.randrange(120, 390))
            levers.setdefault("xref", []).append({"sub": sub, "schedule": sub["room"], "governs": drawn,
                                                  "sheet": f"sheets/{FA_SHEET}_rev0.txt"})
    scope_rooms: list[str] = []
    if knobs.scope:
        sc = rng_for("T02", seed, tier, ":scope")
        scoped_brk = brk + SCOPE_STEP
        inside = make_strobe(sc, pick(sc), sc.randrange(brk + 10, scoped_brk - 9), BANDS[0])
        make_strobe(sc, pick(sc), sc.randrange(brk + 10, scoped_brk - 9), BANDS[1])
        scope_rooms = sorted([inside, lever_room(sc, sc.randrange(1100, 1400))])
        levers["scope"] = [{"target": inside, "value": scoped_brk}]
    if hidden:
        subs += _distractors(rr, knobs, fa, bands, [s for s in subs if s["truth"] is not None], strobe_room)
    rng.shuffle(subs)
    if knobs.xref:
        # Every strobe with a room line gets a device tag. An older revision keeps its twin's tag.
        n_tags = 0
        for sub in subs:
            if sub.get("room") is not None and "twin" not in sub:
                n_tags += 1
                sub["tag"] = f"ST-{n_tags:03d}"
        for sub in subs:
            if sub.get("room") is not None and "twin" in sub:
                sub["tag"] = sub["twin"]["tag"]

    log, items, in_scope, out_scope, counters, offsets = [], [], {}, [], {}, {}
    for sid, sub in enumerate(subs, start=1):
        if "twin" not in sub:
            counters[sub["section"]] = counters.get(sub["section"], 0) + 1
        offset = rng.randrange(0, 40)
        offsets[sid] = offset
        log.append({"id": sid, "project_id": 1, "number": f"{sub['section']}-{counters.get(sub['section'], 0):03d}",
                    "spec_section": sub["section"], "title": f"{sub['item']} product data",
                    "submitted_date": day(offset), "review_days": 10, "due_date": day(offset + 10),
                    "status": "submitted", "from_party": rng.choice(VENDORS)})
        qty = rng.randrange(4, 40)
        for line, (p, v) in enumerate(sub["values"].items(), start=1):
            items.append({"id": len(items) + 1, "project_id": 1, "submittal_id": sid, "line_no": line,
                          "item": sub["item"], "param": p, "value": v, "unit": UNITS.get(p), "qty": qty})
        if sub.get("room") is not None:
            items.append({"id": len(items) + 1, "project_id": 1, "submittal_id": sid,
                          "line_no": len(sub["values"]) + 1, "item": sub["item"], "param": "room_no",
                          "value": sub["room"], "unit": None, "qty": qty})
        if sub.get("tag") is not None:
            items.append({"id": len(items) + 1, "project_id": 1, "submittal_id": sid,
                          "line_no": len(sub["values"]) + 2, "item": sub["item"], "param": "device_tag",
                          "value": sub["tag"], "unit": None, "qty": qty})
        if sub["truth"] is None:
            out_scope.append(sid)
        else:
            in_scope[str(sid)] = sub["truth"]

    # Drawing devices: a distractor table whose values often differ from the spec.
    devices = []
    for i in range(knobs.rows * 2):
        item = rng.choice(sorted(fa))
        spec = fa[item]
        devices.append({"id": i + 1, "project_id": 1, "device_tag": f"FA-{i + 1:03d}", "device_type": item,
                        "room_no": f"{rng.randrange(1, 4)}{rng.randrange(1, 30):02d}",
                        "candela": int(rng.choice(DEVICES[item]["candela"])) if "candela" in spec else None,
                        "mounting": spec["mounting"],
                        "mounting_height_in": float(spec["mounting_height"]) if "mounting_height" in spec else None})

    tables = {"projects": [project_row(rng)], "fa_devices": devices, "spec_reqs": spec_rows,
              "submittal_log": log, "submittal_items": items}
    truth = {"in_scope": in_scope, "out_of_scope": out_scope}
    if not hidden:
        return {"tables": tables, "truth": truth, "prompt": PROMPT}

    for _ in range(knobs.rows):
        new_room(rr.randrange(120, 1400))
    hop_numbers: list[str] = []
    if knobs.hops and pivot_room is not None:
        hp = rng_for("T02", seed, tier, ":hops")
        taken = {r["room_no"] for r in rooms}
        first = hp.randrange(51, 80)
        hop_numbers = [f"{pivot_room[0]}{first + 3 * k}" for k in range(knobs.hops)]
        if taken & set(hop_numbers):
            raise AssertionError(f"T02 hop numbers {hop_numbers} collide with a room")
        next(r for r in rooms if r["room_no"] == pivot_room)["room_no"] = hop_numbers[-1]
        levers["hops"] = [{"from": pivot_room, "to": hop_numbers[-1]}]
    tables["rooms"] = sorted(rooms, key=lambda r: r["room_no"])
    for i, room in enumerate(tables["rooms"], start=1):
        room["id"] = i
    if amended:
        scoped = (brk + SCOPE_STEP, "rooms", scope_rooms) if scope_rooms else None
        tables["addenda"] = rule_addenda(SECTION, RULE_ITEM, "small_room_max_area", "sq ft", older_brk, brk,
                                         rr.randrange(4, 12), scoped)
    if hop_numbers:
        chain = hop_chain(len(tables.get("addenda", [])) + 1, SECTION, "room", pivot_room, hop_numbers,
                          36 + hp.randrange(0, 5), "The rooms table")
        tables["addenda"] = tables.get("addenda", []) + chain["addenda"]
        tables["rfis"] = chain["rfis"]
        tables["room_renumbering"] = chain["room_renumbering"]
    if knobs.xref:
        tags = sorted((sub["tag"], sub.get("drawn", sub["room"])) for sub in subs
                      if sub.get("tag") is not None and "twin" not in sub)
        write_data_text(workspace / "sheets" / f"{FA_SHEET}_rev0.txt", fa_sheet_text(day(2), tags))
        tables["sheets"] = [{"id": 1, "project_id": 1, "sheet_no": FA_SHEET, "title": FA_TITLE, "discipline": "FA",
                             "revision": "0", "issued_date": day(2)}]
        levers["xref"] = [{"key": f["sub"]["tag"], "schedule": f["schedule"], "governs": f["governs"],
                           "sheet": f["sheet"]} for f in levers["xref"]]
    if levers:
        truth["levers"] = levers
    tables["submittal_revisions"] = register_with_twins(rr, subs, log, offsets)
    truth["rule"] = {"small_room_max_area": brk}
    return {"tables": tables, "truth": truth, "prompt": PROMPT_SPEC}


def _perturb(rr, item: str, values: dict) -> dict:
    """Return a copy of values with one param changed, so an older revision never matches its twin."""
    out = dict(values)
    p = rr.choice(sorted(out))
    if p in WRONG:
        out[p] = _other(rr, p, out[p])
    else:
        out[p] = rr.choice([v for v in LIGHTS[item][p] if v != out[p]])
    return out


def _distractors(rr, knobs, fa: dict, bands: dict, in_scope: list[dict], strobe_room) -> list[dict]:
    """Superseded older revisions of in-scope submittals, plus void or withdrawn submittals. All out of scope."""
    out = []
    for twin in rr.sample(in_scope, min(len(in_scope), max(1, knobs.near_miss // 2))):
        older = {"section": SECTION, "item": twin["item"], "values": _perturb(rr, twin["item"], twin["values"]),
                 "truth": None, "twin": twin, "state": "superseded"}
        if twin.get("room") is not None:
            older["room"] = twin["room"]
        out.append(older)
    for _ in range(max(1, knobs.near_miss // 3)):
        item = rr.choice(sorted(fa))
        values = dict(fa[item])
        fresh = {"section": SECTION, "item": item, "values": values, "truth": None,
                 "state": rr.choice(("void", "withdrawn"))}
        if item in bands:
            fresh["room"], band = strobe_room(False)
            values["candela"] = bands[item][BANDS.index(band)]
        out.append(fresh)
    return out
