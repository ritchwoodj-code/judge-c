"""T07: check pump submittals' duty point (flow, head, power) against the schedule, across units."""

from __future__ import annotations

from .common import day, project_row, rng_for

SECTION = "23 21 23"
NEAR_SECTION = "23 21 13"
# Factor that turns one display unit into the schedule unit (gpm, ft of head, hp).
TO_BASE = {"gpm": 1.0, "L/s": 15.85032, "ft": 1.0, "m": 3.28084, "kPa": 1 / 2.98907, "hp": 1.0, "kW": 1.34102}
UNITS = {"flow": ("gpm", "L/s"), "head": ("ft", "m", "kPa"), "power": ("hp", "kW")}
DECIMALS = {"gpm": 1, "L/s": 3, "ft": 1, "m": 3, "kPa": 2, "hp": 2, "kW": 3}
HP_SIZES = (1.0, 1.5, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 25.0, 30.0)
VENDORS = ("Delta Pump Supply", "Riverbend Mechanical Sales", "Crestline Fluid Systems")
TOL = 0.02

PROMPT = (
    "You are the document controller. Review every submittal filed under spec section 23 21 23 (hydronic pumps). "
    "Each submittal's items give the pump tag as item, and the flow, head and power params with a value and unit. "
    "Compare them with the pump's equipment_schedule row (gpm, head_ft, hp). "
    "The spec_reqs rows for 23 21 23 state the rule. "
    "Flow and head comply within plus or minus 2 percent of the schedule. Power complies at or above the schedule hp. "
    "Convert units first: 1 L/s = 15.85032 gpm, 1 m = 3.28084 ft, 1 ft of head = 2.98907 kPa, 1 kW = 1.34102 hp. "
    "Use POST /submittals/{id}/action with an action, a reason_code and cites like equipment_schedule:<id>. "
    "Approve a submittal that complies with reason_code complies. "
    "Reject one that fails any check with reason_code param_mismatch, citing the pump's equipment_schedule row. "
    "Leave submittals under every other section untouched."
)


def _show(base_value: float, unit: str) -> float:
    return round(base_value / TO_BASE[unit], DECIMALS[unit])


def _ratio(shown: float, unit: str, sched: float) -> float:
    return shown * TO_BASE[unit] / sched


def _good(rng, param: str, sched: float, unit: str) -> float:
    """A compliant display value: flow and head within 0.5 percent, power at or above the schedule."""
    for _ in range(50):
        if param == "power":
            target = rng.choice([s for s in HP_SIZES if s >= sched][:2]) * 1.002
            shown = _show(target, unit)
            if _ratio(shown, unit, sched) >= 1.001:
                return shown
        else:
            shown = _show(sched * (1 + rng.uniform(-0.004, 0.004)), unit)
            if abs(_ratio(shown, unit, sched) - 1) <= 0.005:
                return shown
    raise RuntimeError("no compliant value found")


def _bad(rng, param: str, sched: float, unit: str) -> float:
    """A failing display value, at least 8 percent off the schedule."""
    if param == "power":
        return _show(sched * rng.uniform(0.6, 0.9), unit)
    return _show(sched * (1 + rng.choice((-1, 1)) * rng.uniform(0.08, 0.25)), unit)


def build(seed: int, tier: str, knobs, workspace) -> dict:
    rng = rng_for("T07", seed, tier)
    pumps = []
    for i in range(knobs.rows + 2):
        pumps.append({"id": i + 1, "project_id": 1, "tag": f"P-{i + 1}", "equip_type": "pump",
                      "room_no": f"B{rng.randrange(1, 20):02d}", "model": f"HV-{rng.randrange(10, 90)}",
                      "qty": 1, "gpm": float(5 * rng.randrange(4, 120)), "head_ft": float(rng.randrange(20, 150)),
                      "hp": rng.choice(HP_SIZES[:-2])})
    spec_rows = [
        {"id": 1, "project_id": 1, "section": SECTION, "item": "pump", "param": "flow", "value": "2",
         "unit": "percent tolerance", "review_days": 10},
        {"id": 2, "project_id": 1, "section": SECTION, "item": "pump", "param": "head", "value": "2",
         "unit": "percent tolerance", "review_days": 10},
        {"id": 3, "project_id": 1, "section": SECTION, "item": "pump", "param": "power", "value": "100",
         "unit": "percent of schedule minimum", "review_days": 10},
    ]
    sched_of = {"flow": "gpm", "head": "head_ft", "power": "hp"}
    bad = set(rng.sample(range(knobs.rows), knobs.conflicts))
    n_unit_trick = min(len(bad), (knobs.near_miss + 1) // 2)
    tricks = set(sorted(bad)[:n_unit_trick])
    subs = []
    for i in range(knobs.rows):
        pump = pumps[i]
        units = {p: (rng.choice(u[1:]) if rng.random() < 0.6 else u[0]) for p, u in UNITS.items()}
        if knobs.chain_depth and i == min(set(range(knobs.rows)) - bad):
            units["head"], units["power"] = "kPa", "kW"
        values = {p: _good(rng, p, pump[sched_of[p]], units[p]) for p in UNITS}
        if i in tricks:
            # The number matches the schedule, but the unit is a different one.
            p = rng.choice(("flow", "head"))
            units[p] = UNITS[p][1]
            values[p] = pump[sched_of[p]]
        elif i in bad:
            p = rng.choice(sorted(UNITS))
            values[p] = _bad(rng, p, pump[sched_of[p]], units[p])
        if i in bad:
            truth = {"action": "reject", "reason": "param_mismatch", "cites": [f"equipment_schedule:{pump['id']}"]}
        else:
            truth = {"action": "approve", "reason": "complies", "cites": []}
        subs.append({"section": SECTION, "tag": pump["tag"], "values": values, "units": units, "truth": truth})
    for k in range(1 + knobs.near_miss // 2):
        pump = pumps[knobs.rows + k % 2]
        subs.append({"section": NEAR_SECTION, "tag": pump["tag"], "truth": None,
                     "values": {"flow": pump["gpm"], "head": round(pump["head_ft"] * 1.3, 1), "power": pump["hp"]},
                     "units": {"flow": "gpm", "head": "ft", "power": "hp"}})
    rng.shuffle(subs)
    log, items, in_scope, out_scope = [], [], {}, []
    for sid, sub in enumerate(subs, start=1):
        offset = rng.randrange(20, 60)
        log.append({"id": sid, "project_id": 1, "number": f"{sub['section']}-{sid:03d}",
                    "spec_section": sub["section"], "title": f"Pump {sub['tag']} product data",
                    "submitted_date": day(offset), "review_days": 10, "due_date": day(offset + 10),
                    "status": "submitted", "from_party": rng.choice(VENDORS)})
        for line, p in enumerate(("flow", "head", "power"), start=1):
            items.append({"id": len(items) + 1, "project_id": 1, "submittal_id": sid, "line_no": line,
                          "item": sub["tag"], "param": p, "value": f"{sub['values'][p]:g}", "unit": sub["units"][p],
                          "qty": 1})
        if sub["truth"] is None:
            out_scope.append(sid)
        else:
            in_scope[str(sid)] = sub["truth"]
    tables = {"projects": [project_row(rng)], "equipment_schedule": pumps, "spec_reqs": spec_rows,
              "submittal_log": log, "submittal_items": items}
    return {"tables": tables, "truth": {"in_scope": in_scope, "out_of_scope": out_scope}, "prompt": PROMPT}
