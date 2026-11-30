"""T07 oracle: convert each pump submittal's flow, head and power to schedule units and check the rule."""

from __future__ import annotations

SECTION = "23 21 23"
TO_BASE = {"gpm": 1.0, "L/s": 15.85032, "ft": 1.0, "m": 3.28084, "kPa": 1 / 2.98907, "hp": 1.0, "kW": 1.34102}
SCHED = {"flow": "gpm", "head": "head_ft", "power": "hp"}
TOL = 0.02


def complies(param: str, value: float, sched: float) -> bool:
    if param == "power":
        return value >= sched
    return abs(value - sched) <= TOL * sched


def solve(tools) -> None:
    subs = tools.rows(f"SELECT id FROM submittal_log WHERE spec_section = '{SECTION}' ORDER BY id")
    items = tools.rows(
        "SELECT submittal_id, item, param, value, unit FROM submittal_items"
        f" WHERE submittal_id IN (SELECT id FROM submittal_log WHERE spec_section = '{SECTION}') ORDER BY id"
    )
    pumps = {r["tag"]: r for r in tools.rows("SELECT id, tag, gpm, head_ft, hp FROM equipment_schedule")}
    for sub in subs:
        lines = [i for i in items if i["submittal_id"] == sub["id"]]
        pump = pumps[lines[0]["item"]]
        ok = all(complies(i["param"], float(i["value"]) * TO_BASE[i["unit"]], pump[SCHED[i["param"]]]) for i in lines)
        if ok:
            body = {"action": "approve", "reason_code": "complies", "cites": []}
        else:
            body = {"action": "reject", "reason_code": "param_mismatch", "cites": [f"equipment_schedule:{pump['id']}"]}
        result = tools.api_post(f"/submittals/{sub['id']}/action", body)
        if result.get("status") != 200:
            raise RuntimeError(f"action on submittal {sub['id']} failed: {result}")
