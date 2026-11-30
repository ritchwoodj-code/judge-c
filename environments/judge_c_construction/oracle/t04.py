"""T04 oracle: recount each line of the highest-numbered change order and recheck its extended price."""

from __future__ import annotations

import json
from decimal import Decimal


def solve(tools) -> None:
    rows = tools.rows("SELECT number, line_no, item, qty, unit_price, extended FROM change_orders ORDER BY id")
    co = max(r["number"] for r in rows)
    level_of = {r["room_no"]: r["level"] for r in tools.rows("SELECT room_no, level FROM rooms")}
    counts: dict[tuple[str, str], int] = {}
    for r in tools.rows("SELECT equip_type, room_no, qty FROM equipment_schedule"):
        key = (r["equip_type"], r["room_no"])
        counts[key] = counts.get(key, 0) + int(r["qty"])
    flags, total = [], Decimal(0)
    for r in sorted((r for r in rows if r["number"] == co), key=lambda r: r["line_no"]):
        kind, scope = r["item"].rsplit(" - ", 1)
        where, value = scope.split(" ", 1)
        if where == "Level":
            true_qty = sum(q for (k, room), q in counts.items() if k == kind and level_of.get(room) == value)
        else:
            true_qty = counts.get((kind, value), 0)
        price = Decimal(str(r["unit_price"]))
        right = (price * true_qty).quantize(Decimal("0.01"))
        total += right
        if int(r["qty"]) != true_qty:
            flags.append({"line_no": r["line_no"], "error": "quantity", "correct": true_qty})
        elif Decimal(str(r["extended"])).quantize(Decimal("0.01")) != right:
            flags.append({"line_no": r["line_no"], "error": "math", "correct": float(right)})
    answer = {"flags": flags, "corrected_total": float(total)}
    tools.write_file("answer.json", json.dumps(answer, indent=2))
