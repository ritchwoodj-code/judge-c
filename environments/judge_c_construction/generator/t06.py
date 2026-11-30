"""T06: review elevator submittals against spec 14 21 00, where the latest addendum overrides spec values."""

from __future__ import annotations

from .common import day, project_row, rng_for

SECTION = "14 21 00"
NEAR_SECTION = "14 24 00"
ITEMS = ("passenger elevator", "service elevator", "stretcher elevator")
POOLS = {
    "capacity_lb": tuple(str(n * 500) for n in range(5, 11)),
    "speed_fpm": ("100", "150", "200", "250", "350", "500"),
    "door_width_in": ("36", "38", "40", "42", "48"),
    "cab_height_in": ("96", "100", "102", "108", "120"),
}
UNITS = {"capacity_lb": "lb", "speed_fpm": "fpm", "door_width_in": "in", "cab_height_in": "in"}
OTHER_ADDENDA = (("08 71 00", "hinge", "finish", "US26D"), ("09 51 13", "ceiling tile", "nrc", "0.70"),
                 ("26 51 00", "LED troffer", "cct", "35K"))
VENDORS = ("Summit Vertical Transport", "Apex Lift Systems", "Meridian Elevator Co.")

PROMPT = (
    "You are the document controller. Review every submittal filed under spec section 14 21 00. "
    "Each submittal's items give an elevator type, a param and a value. "
    "The governing value for a type and param is the latest addenda row for section 14 21 00 with that item "
    "and param, by issued_date, or the spec_reqs row when no addendum changes it. "
    "Addenda rows for any other section never apply to 14 21 00. "
    "Use POST /submittals/{id}/action with an action, a reason_code and cites like spec_reqs:<id> or addenda:<id>. "
    "Reject a submittal that shows a value an addendum has since replaced with reason_code superseded_by_addendum, "
    "citing the latest addenda row for that param. "
    "Reject one with any other value that differs from the governing value with reason_code param_mismatch, "
    "citing the governing row of each such param. "
    "Approve a submittal that matches every governing value with reason_code complies. "
    "Leave submittals under every other section untouched."
)


def build(seed: int, tier: str, knobs, workspace) -> dict:
    rng = rng_for("T06", seed, tier)
    spec_rows, gov, history = [], {}, {}

    def add_spec(section, item, param, value):
        row_id = len(spec_rows) + 1
        spec_rows.append({"id": row_id, "project_id": 1, "section": section, "item": item, "param": param,
                          "value": value, "unit": UNITS[param], "review_days": 14})
        return row_id

    for item in ITEMS:
        for param, pool in POOLS.items():
            value = rng.choice(pool)
            gov[(item, param)] = (value, f"spec_reqs:{add_spec(SECTION, item, param, value)}")
            history[(item, param)] = []
    near = {}
    for item in ITEMS[:2]:
        for param, pool in POOLS.items():
            near[(item, param)] = rng.choice(pool)
            add_spec(NEAR_SECTION, item, param, near[(item, param)])

    # Override chains: every overridden key gets one addendum change, and the first ones get chain_depth more.
    keys = sorted(gov)
    rng.shuffle(keys)
    over = keys[:max(knobs.conflicts + 1, 3)]
    depth = {k: 1 + (knobs.chain_depth if i < max(1, len(over) // 2) else 0) for i, k in enumerate(over)}
    rounds = 1 + knobs.chain_depth
    events: list[list[tuple]] = [[] for _ in range(rounds + 1)]
    chain = {key: [gov[key][0]] for key in over}
    for r in range(rounds):
        for key in over:
            if depth[key] > r:
                chain[key].append(rng.choice([v for v in POOLS[key[1]] if v not in chain[key]]))
                events[r].append((SECTION, key[0], key[1], chain[key][-1]))
    # Distractor rows: the near section with the same item names, and unrelated sections.
    for i in range(knobs.near_miss):
        item, param = rng.choice(sorted(near))
        value = rng.choice([v for v in POOLS[param] if v != gov[(item, param)][0]])
        events[rng.randrange(rounds + 1)].append((NEAR_SECTION, item, param, value))
    for section, item, param, value in OTHER_ADDENDA[:1 + knobs.chain_depth]:
        events[rng.randrange(rounds + 1)].append((section, item, param, value))
    addenda = []
    for r, batch in enumerate(events):
        if not batch:
            continue
        number = f"ADD-{len({a['number'] for a in addenda}) + 1:02d}"
        issued = day(10 + 9 * r)
        for section, item, param, value in batch:
            row_id = len(addenda) + 1
            addenda.append({"id": row_id, "project_id": 1, "number": number, "issued_date": issued,
                            "section": section, "item": item, "param": param, "value": value,
                            "unit": UNITS.get(param), "answers_rfi": None,
                            "text": f"Section {section}, {item}: change {param} to {value}."})
            if section == SECTION:
                history[(item, param)].append(gov[(item, param)])
                gov[(item, param)] = (value, f"addenda:{row_id}")

    n_sup = (knobs.conflicts + 1) // 2
    outcomes = (["superseded_by_addendum"] * n_sup + ["param_mismatch"] * (knobs.conflicts - n_sup)
                + ["complies"] * (knobs.rows - knobs.conflicts))
    rng.shuffle(outcomes)
    subs, older = [], {}
    for outcome in outcomes:
        if outcome == "superseded_by_addendum":
            key = rng.choice(over)
            item = key[0]
        else:
            item = rng.choice(ITEMS)
        values = {p: gov[(item, p)][0] for p in POOLS}
        if outcome == "superseded_by_addendum":
            old_value, old_cite = rng.choice(history[key])
            values[key[1]] = old_value
            truth = {"action": "reject", "reason": outcome, "cites": [gov[key][1]]}
            extra = old_cite
        elif outcome == "param_mismatch":
            param = rng.choice(sorted(POOLS))
            key = (item, param)
            seen = {gov[key][0]} | {v for v, _c in history[key]}
            values[param] = rng.choice([v for v in POOLS[param] if v not in seen])
            truth = {"action": "reject", "reason": outcome, "cites": [gov[key][1]]}
            extra = None
        else:
            truth = {"action": "approve", "reason": "complies", "cites": []}
            extra = None
        subs.append({"section": SECTION, "item": item, "values": values, "truth": truth, "older": extra})
    for _ in range(1 + knobs.near_miss // 2):
        item = rng.choice(ITEMS[:2])
        subs.append({"section": NEAR_SECTION, "item": item, "values": {p: near[(item, p)] for p in POOLS},
                     "truth": None, "older": None})
    rng.shuffle(subs)

    log, items, in_scope, out_scope = [], [], {}, []
    for sid, sub in enumerate(subs, start=1):
        offset = rng.randrange(40, 70)
        log.append({"id": sid, "project_id": 1, "number": f"{sub['section']}-{sid:03d}",
                    "spec_section": sub["section"], "title": f"{sub['item']} shop drawings",
                    "submitted_date": day(offset), "review_days": 14, "due_date": day(offset + 14),
                    "status": "submitted", "from_party": rng.choice(VENDORS)})
        for line, (p, v) in enumerate(sub["values"].items(), start=1):
            items.append({"id": len(items) + 1, "project_id": 1, "submittal_id": sid, "line_no": line,
                          "item": sub["item"], "param": p, "value": v, "unit": UNITS[p], "qty": 1})
        if sub["truth"] is None:
            out_scope.append(sid)
        else:
            in_scope[str(sid)] = sub["truth"]
            if sub["older"]:
                older[str(sid)] = sub["older"]
    tables = {"projects": [project_row(rng)], "spec_reqs": spec_rows, "addenda": addenda,
              "submittal_log": log, "submittal_items": items}
    truth = {"in_scope": in_scope, "out_of_scope": out_scope, "older_cites": older}
    return {"tables": tables, "truth": truth, "prompt": PROMPT}
