"""T05: check one hardware submittal per door against its hardware set. Fire-rated doors also need a closer.

At disclosure 0 the prompt states the closer rule. At disclosure 1 and 2 the closer threshold (45, 60 or
90 minutes by seed) lives in spec_reqs and specs/08_71_00.txt, and a door needs a closer at or above it.
The first near door carries a rating above 0 and under the threshold, so it needs no closer under the hidden
rule but does under the easy rule. Disclosure 2 adds an addendum pair that amends the threshold. Both hidden
tiers add superseded, void and withdrawn revisions that only the API-only submittal register tells apart.
Each chain_depth point adds one closer-only door, a missing closer that only the fire rating requires.
build raises ValueError when chain_depth + 1 is above the number of missing_item doors.

The U50 levers each turn on only when their knob is above 0. xref adds door hardware schedule sheet A-601,
which lists each door's hardware set. For xref doors, which comply, door_schedule names another set with an
item the submittal lacks, and the sheet governs. scope adds ADD-02, which sets closer_min_fire_rating for a
door list only. One listed closer-only door and one unlisted near door both carry a rating between the two
values. hops renumbers one compliant door's room through addenda that answer RFIs. The submittal title keeps
the old door number, and door_schedule lists the new one.
"""

from __future__ import annotations

from .common import (PRECEDENCE, SCOPE_RULE, check_levers, day, hop_chain, lever_rule_rows, lever_spec_lines,
                     project_row, register_with_twins, rng_for, rule_addenda, rule_values,
                     write_data_text, write_spec_file)

SECTION = "08 71 00"
NEAR_SECTION = "08 11 13"
CATALOG = {
    "HG": ("butt hinge, 4.5 in", 3), "LK": ("mortise lockset", 1), "PS": ("passage set", 1),
    "EX": ("rim exit device", 1), "CL": ("surface closer", 1), "KP": ("kick plate", 1),
    "ST": ("wall stop", 1), "SL": ("door silencer", 3), "FB": ("flush bolt", 2), "WS": ("weatherstrip", 1),
}
RATINGS = (20, 45, 60, 90)
VENDORS = ("Allied Door Hardware", "Brightline Openings", "Northfield Architectural Hardware")
THRESHOLDS = (45, 60, 90)
HW_SHEET = "A-601"
HW_TITLE = "DOOR HARDWARE SCHEDULE"
XREF_RULE = ("the hardware set that door hardware schedule sheet A-601, sheets/A-601_rev0.txt, assigns a door "
             "governs over the door_schedule table's hardware_set")
HOPS_RULE = ("a door takes the number of its room, and a room that room_renumbering renumbers takes its new number, "
             "as the addendum that answers its RFI states; a submittal title that names an old number means the "
             "renumbered door")

PROMPT = (
    "You are the document controller. Review every submittal filed under spec section 08 71 00 (door hardware). "
    "Each submittal's title names its door, as 'Door <door_no> hardware'. "
    "Its items list item_code and qty. "
    "The door_schedule row gives the door's hardware_set and fire_rating_min. "
    "The required items are the hardware_sets rows for that set, with their qty. "
    "A door with fire_rating_min above 0 also needs one CL closer even when its set lists none. "
    "Use POST /submittals/{id}/action with an action, a reason_code and cites like hardware_sets:<id>. "
    "Reject a submittal that leaves out a required item with reason_code missing_item, citing the hardware_sets row "
    "of each missing item, or door_schedule:<id> for a missing closer that only the fire rating requires. "
    "Reject one with every item present but a wrong qty with reason_code qty_mismatch, "
    "citing the hardware_sets row of each wrong item. "
    "Approve a submittal that matches with reason_code complies. "
    "Leave submittals under every other section untouched."
)

PROMPT_SPEC = (
    "You are the document controller. Review every submittal filed under spec section 08 71 00 (door hardware). "
    "Each submittal's title names its door, as 'Door <door_no> hardware'. "
    "Its items list item_code and qty. "
    "Apply the project spec: the spec_reqs rows for 08 71 00 and the spec file they name. "
    "Act only on each submittal's current revision, as GET /submittal_revisions lists it, "
    "and leave superseded, void and withdrawn revisions untouched. "
    "Use POST /submittals/{id}/action with an action, a reason_code and cites like hardware_sets:<id>. "
    "Reject a submittal that leaves out a required item with reason_code missing_item, citing the hardware_sets row "
    "of each missing item, or door_schedule:<id> for a missing closer that only the fire rating requires. "
    "Reject one with every item present but a wrong qty with reason_code qty_mismatch, "
    "citing the hardware_sets row of each wrong item. "
    "Approve a submittal that matches with reason_code complies. "
    "Leave submittals under every other section untouched."
)


def spec_text(value: int, precedence: bool, rules: dict[str, str] | None = None) -> str:
    lines = [f"SECTION {SECTION}  DOOR HARDWARE", "", "PART 1  GENERAL", "1.1 SUBMITTALS",
             "  A. The contractor files one hardware submittal per door, titled 'Door <door_no> hardware'.",
             "  B. Each submittal line lists one item code and its quantity."]
    if precedence:
        lines += ["1.2 PRECEDENCE", f"  A. {PRECEDENCE[0].upper()}{PRECEDENCE[1:]}."]
    lines += lever_spec_lines("1.3 COORDINATION", rules or {})
    lines += ["", "PART 2  PRODUCTS", "2.1 HARDWARE SETS", "  A. The door schedule assigns each door one hardware set.",
              "  B. Each door receives every item of its hardware set, at the quantity the set lists.",
              "2.2 CLOSERS",
              f"  A. A door with a fire rating of {value} minutes or more receives one CL surface closer, "
              "even when its hardware set lists none.",
              f"  B. A door rated under {value} minutes receives a closer only when its hardware set lists one.", ""]
    return "\n".join(lines)


def spec_rows(value: int, precedence: bool, spec_name: str) -> list[dict]:
    rows = [("door hardware", "required_items",
             "every hardware_sets row for the door's hardware_set, at the listed qty", None),
            ("door closer", "closer_min_fire_rating", str(value), "min"),
            ("door closer", "closer_rule",
             "a door whose fire_rating_min is at or above closer_min_fire_rating needs one CL closer "
             "even when its hardware set lists none", None),
            ("spec text", "spec_file", spec_name, None)]
    if precedence:
        rows.append(("precedence", "governing_document", PRECEDENCE, None))
    return [{"id": i + 1, "project_id": 1, "section": SECTION, "item": item, "param": param, "value": v,
             "unit": unit, "review_days": 10} for i, (item, param, v, unit) in enumerate(rows)]


def hw_sheet_text(issued: str, doors: list[tuple[str, str]]) -> str:
    lines = [f"SHEET {HW_SHEET}  {HW_TITLE}", f"REVISION 0  ISSUED {issued}", "", "DOOR     SET"]
    lines += [f"{door:<8} {set_no}" for door, set_no in doors]
    lines += ["", "Each door receives the hardware set this schedule assigns it.", ""]
    return "\n".join(lines)


def _wrong_sets(sets: dict, own: str, required: dict) -> list[str]:
    """The other hardware sets that list a non-CL item the door's submittal lacks."""
    return [w for w in sorted(sets) if w != own and set(sets[w]) - set(required) - {"CL"}]


def build(seed: int, tier: str, knobs, workspace) -> dict:
    check_levers("T05", knobs)
    rng = rng_for("T05", seed, tier)
    hidden = knobs.disclosure >= 1
    rr = rng_for("T05", seed, tier, ":rule")
    threshold, spec_value, older_value = rule_values(seed, THRESHOLDS)
    codes = sorted(CATALOG)
    sets, hw_rows = {}, []
    for n in range(1, 7):
        base = ["HG", rng.choice(("LK", "PS", "EX"))]
        extra = rng.sample([c for c in codes if c not in base and c != "CL"], rng.randrange(1, 4))
        chosen = base + extra + (["CL"] if n % 2 == 0 else [])
        set_no = f"HW-{n}"
        sets[set_no] = {}
        for code in chosen:
            row_id = len(hw_rows) + 1
            desc, qty = CATALOG[code]
            hw_rows.append({"id": row_id, "project_id": 1, "set_no": set_no, "item_code": code,
                            "description": desc, "qty": qty})
            sets[set_no][code] = (qty, f"hardware_sets:{row_id}")
    no_closer = sorted(s for s in sets if "CL" not in sets[s])
    with_closer = sorted(s for s in sets if "CL" in sets[s])

    # Plan each door: (set, rating, outcome). Near misses are unrated doors whose set has no closer.
    n_missing = (knobs.conflicts + 1) // 2
    n_closer = knobs.chain_depth + 1
    if n_closer > n_missing:
        raise ValueError(f"T05 chain_depth {knobs.chain_depth} needs {n_closer} missing_item doors, "
                         f"but conflicts {knobs.conflicts} gives {n_missing}")
    outcomes = (["missing_item"] * n_missing + ["qty_mismatch"] * (knobs.conflicts - n_missing)
                + ["complies"] * (knobs.rows - knobs.conflicts))
    rng.shuffle(outcomes)
    closer_only = set(rng.sample([i for i, o in enumerate(outcomes) if o == "missing_item"], n_closer))
    near = set(rng.sample([i for i, o in enumerate(outcomes) if o == "complies"],
                          min(knobs.near_miss, outcomes.count("complies"))))
    # Hidden tiers: near doors sit under the threshold, and one closer-only door sits exactly on it.
    at_threshold = min(closer_only) if hidden and closer_only else None
    # Hidden tiers: the first near door is rated but under the threshold. At disclosure 2, when the spec value
    # sits under the governing value, the second near door's rating falls in [spec value, threshold), so an
    # agent that ignores the addenda adds a closer the door doesn't need.
    near_order = sorted(near)
    rated_near = near_order[0] if hidden and near_order else None
    spec_gap = (near_order[1] if knobs.disclosure >= 2 and spec_value < threshold and len(near_order) > 1
                else None)
    # scope: one closer-only door inside ADD-02's list and one near door outside it share a rating between the
    # scoped value and the threshold, so only the listed door needs a closer.
    scope_in = scope_out = None
    scope_value = max(r for r in RATINGS if r < threshold)
    if knobs.scope and closer_only and near_order:
        sc = rng_for("T05", seed, tier, ":scope")
        scope_in = sc.choice(sorted(closer_only - {at_threshold}) or sorted(closer_only))
        scope_out = sc.choice([i for i in near_order if i not in (rated_near, spec_gap)] or near_order)
    doors, subs, door_required = [], [], {}
    for i, outcome in enumerate(outcomes):
        door_id = i + 1
        level = 1 + i // 12
        door_no = f"{level}{i % 12 + 1:02d}"
        if i in closer_only or i in near:
            set_no = rng.choice(no_closer)
        else:
            set_no = rng.choice(no_closer + with_closer)
        if not hidden:
            rating = 0 if i in near else (rng.choice(RATINGS) if i in closer_only or rng.random() < 0.4 else 0)
        elif i == rated_near:
            rating = rr.choice([r for r in RATINGS if 0 < r < threshold])
        elif i == spec_gap:
            rating = rr.choice([r for r in RATINGS if spec_value <= r < threshold])
        elif i in near:
            rating = rr.choice([r for r in (0,) + RATINGS if r < threshold])
        elif i == at_threshold:
            rating = threshold
        elif i in closer_only:
            rating = rr.choice([r for r in RATINGS if r >= threshold])
        else:
            rating = rng.choice(RATINGS) if rng.random() < 0.4 else 0
        if i in (scope_in, scope_out):
            rating = scope_value
        needs_closer = rating >= (scope_value if i == scope_in else threshold) if hidden else rating > 0
        doors.append({"id": door_id, "project_id": 1, "door_no": door_no, "room_no": door_no,
                      "fire_rating_min": rating, "hardware_set": set_no, "width_in": float(rng.choice((36, 42))),
                      "height_in": 84.0})
        required = {code: qty for code, (qty, _c) in sets[set_no].items()}
        cite_of = {code: c for code, (_q, c) in sets[set_no].items()}
        if needs_closer and "CL" not in required:
            required["CL"] = 1
            cite_of["CL"] = f"door_schedule:{door_id}"
        door_required[door_no] = dict(required)
        lines = dict(required)
        if outcome == "missing_item":
            code = "CL" if i in closer_only else rng.choice(sorted(c for c in required if c != "CL"))
            del lines[code]
            truth = {"action": "reject", "reason": outcome, "cites": [cite_of[code]]}
        elif outcome == "qty_mismatch":
            code = rng.choice(sorted(required))
            lines[code] = required[code] + rng.choice((1, 2)) if required[code] == 1 else required[code] - 1
            truth = {"action": "reject", "reason": outcome, "cites": [cite_of[code]]}
        else:
            truth = {"action": "approve", "reason": "complies", "cites": []}
        subs.append({"section": SECTION, "door": door_no, "lines": lines, "truth": truth})
    for k in range(1 + knobs.near_miss // 2):
        door = doors[k]
        subs.append({"section": NEAR_SECTION, "door": door["door_no"], "lines": {"FR": 1, "AN": 3}, "truth": None})
    if hidden:
        subs += _distractors(rr, knobs, [s for s in subs if s["truth"] is not None], door_required)
    levers: dict[str, list[dict]] = {}
    plain = [i for i, o in enumerate(outcomes)
             if o == "complies" and i not in near and i not in closer_only and i not in (scope_in, scope_out)]
    hop_door, hop_numbers = None, []
    if knobs.hops:
        hp = rng_for("T05", seed, tier, ":hops")
        hop_door = hp.choice(plain)
        plain.remove(hop_door)
    xref_sheet: dict[str, str] = {}
    if knobs.xref:
        xr = rng_for("T05", seed, tier, ":xref")
        # A door whose own items cover every other set's non-CL items can't carry the lever. The first sample
        # draws from every plain door, so a seed whose picks all have a wrong set keeps its draws. Only a seed
        # with a bad pick samples again, from the doors that have one.
        wrong_sets = {i: _wrong_sets(sets, doors[i]["hardware_set"], door_required[doors[i]["door_no"]])
                      for i in plain}
        picks = xr.sample(plain, min(len(plain), knobs.xref))
        if not all(wrong_sets[i] for i in picks):
            able = [i for i in plain if wrong_sets[i]]
            if len(able) < len(picks):
                raise ValueError(f"T05 seed {seed} has {len(able)} doors for xref {knobs.xref}")
            picks = xr.sample(able, len(picks))
        for i in picks:
            door = doors[i]
            levers.setdefault("xref", []).append({"door": i, "governs": door["hardware_set"]})
            door["hardware_set"] = xr.choice(wrong_sets[i])
    if hop_door is not None:
        door = doors[hop_door]
        first = hp.randrange(51, 80)
        hop_numbers = [f"{door['door_no'][0]}{first + 3 * k}" for k in range(knobs.hops)]
        levers["hops"] = [{"from": door["door_no"], "to": hop_numbers[-1]}]
        hop_from = door["door_no"]
        door["door_no"] = door["room_no"] = hop_numbers[-1]
    if knobs.xref:
        governs = {f["door"]: f["governs"] for f in levers["xref"]}
        xref_sheet = {d["door_no"]: governs.get(i, d["hardware_set"]) for i, d in enumerate(doors)}
        levers["xref"] = [{"key": doors[f["door"]]["door_no"], "schedule": doors[f["door"]]["hardware_set"],
                           "governs": f["governs"], "sheet": f"sheets/{HW_SHEET}_rev0.txt"} for f in levers["xref"]]
    scope_doors: list[str] = []
    if scope_in is not None:
        unrated = [d["door_no"] for i, d in enumerate(doors)
                   if d["fire_rating_min"] == 0 and i not in (scope_in, scope_out, hop_door)]
        scope_doors = sorted([doors[scope_in]["door_no"]] + sc.sample(unrated, min(1, len(unrated))))
        levers["scope"] = [{"target": doors[scope_in]["door_no"], "value": scope_value}]
    rng.shuffle(subs)

    log, items, in_scope, out_scope, offsets = [], [], {}, [], {}
    for sid, sub in enumerate(subs, start=1):
        offset = rng.randrange(20, 60)
        offsets[sid] = offset
        kind = "hardware" if sub["section"] == SECTION else "frame"
        log.append({"id": sid, "project_id": 1, "number": f"{sub['section']}-{sid:03d}",
                    "spec_section": sub["section"], "title": f"Door {sub['door']} {kind}",
                    "submitted_date": day(offset), "review_days": 10, "due_date": day(offset + 10),
                    "status": "submitted", "from_party": rng.choice(VENDORS)})
        for line, (code, qty) in enumerate(sorted(sub["lines"].items()), start=1):
            items.append({"id": len(items) + 1, "project_id": 1, "submittal_id": sid, "line_no": line,
                          "item": code, "param": "qty", "value": str(qty), "unit": "EA", "qty": qty})
        if sub["truth"] is None:
            out_scope.append(sid)
        else:
            in_scope[str(sid)] = sub["truth"]
    tables = {"projects": [project_row(rng)], "door_schedule": doors, "hardware_sets": hw_rows,
              "submittal_log": log, "submittal_items": items}
    truth = {"in_scope": in_scope, "out_of_scope": out_scope}
    if not hidden:
        return {"tables": tables, "truth": truth, "prompt": PROMPT}

    amended = knobs.disclosure >= 2
    shown = spec_value if amended else threshold
    rules = {lever: rule for lever, rule in (("xref", XREF_RULE), ("scope", SCOPE_RULE), ("hops", HOPS_RULE))
             if getattr(knobs, lever)}
    name = write_spec_file(workspace, SECTION, spec_text(shown, amended, rules))
    tables["spec_reqs"] = spec_rows(shown, amended, name)
    tables["spec_reqs"] += lever_rule_rows(SECTION, rules, len(tables["spec_reqs"]) + 1, 10)
    if amended:
        scoped = (scope_value, "doors", scope_doors) if scope_doors else None
        tables["addenda"] = rule_addenda(SECTION, "door closer", "closer_min_fire_rating", "min", older_value,
                                         threshold, rr.randrange(4, 12), scoped)
    if hop_numbers:
        chain = hop_chain(len(tables.get("addenda", [])) + 1, SECTION, "room", hop_from, hop_numbers,
                          36 + hp.randrange(0, 5), "The door schedule")
        tables["addenda"] = tables.get("addenda", []) + chain["addenda"]
        tables["rfis"] = chain["rfis"]
        tables["room_renumbering"] = chain["room_renumbering"]
    if xref_sheet:
        write_data_text(workspace / "sheets" / f"{HW_SHEET}_rev0.txt", hw_sheet_text(day(3), sorted(xref_sheet.items())))
        tables["sheets"] = [{"id": 1, "project_id": 1, "sheet_no": HW_SHEET, "title": HW_TITLE, "discipline": "A",
                             "revision": "0", "issued_date": day(3)}]
    if levers:
        truth["levers"] = levers
    tables["submittal_revisions"] = register_with_twins(rr, subs, log, offsets)
    truth["rule"] = {"closer_min_fire_rating": threshold}
    return {"tables": tables, "truth": truth, "prompt": PROMPT_SPEC}


def _distractors(rr, knobs, in_scope: list[dict], door_required: dict) -> list[dict]:
    """Superseded older revisions of in-scope submittals, plus void or withdrawn submittals. All out of scope."""
    out = []
    for twin in rr.sample(in_scope, min(len(in_scope), max(1, knobs.near_miss // 2))):
        older = dict(door_required[twin["door"]])
        if twin["truth"]["action"] == "approve":
            del older[rr.choice(sorted(older))]
        out.append({"section": SECTION, "door": twin["door"], "lines": older, "truth": None, "twin": twin,
                    "state": "superseded"})
    for _ in range(max(1, knobs.near_miss // 3)):
        door = rr.choice(sorted(door_required))
        out.append({"section": SECTION, "door": door, "lines": dict(door_required[door]), "truth": None,
                    "state": rr.choice(("void", "withdrawn"))})
    return out
