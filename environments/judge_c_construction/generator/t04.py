"""T04: check a receptacle change order's quantities and extended prices against the counts table."""

from __future__ import annotations

from .common import project_row, rng_for

TYPES = ("Duplex receptacle", "GFCI receptacle", "Quad receptacle", "USB receptacle", "Floor box receptacle")
# Look-alike schedule rows that a loose name match would count by mistake.
LOOKALIKE = {"Duplex receptacle": "Duplex receptacle cover plate", "GFCI receptacle": "GFCI breaker",
             "Quad receptacle": "Quad receptacle box", "USB receptacle": "USB charger",
             "Floor box receptacle": "Floor box cover"}
ROOM_NAMES = ("Office", "Classroom", "Corridor", "Workroom", "Lab", "Break Room", "Conference")

PROMPT = (
    "You are the document controller. Review change order {co}, the highest-numbered one in the change_orders table. "
    "Each line's item reads '<receptacle type> - Room <room_no>' or '<receptacle type> - Level <level>'. "
    "The correct quantity is the sum of equipment_schedule.qty for rows whose equip_type equals the receptacle type "
    "exactly, in that room, or in every room on that level per the rooms table. "
    "The correct extended price is the correct quantity times the line's unit_price. "
    "Ignore every other change order. "
    "Write answer.json in the workspace with two keys. "
    "flags lists every wrong line as an object with line_no, error and correct. "
    "Use error 'quantity' when the line's qty is wrong, with correct as the integer quantity. "
    "Use error 'math' when the qty is right but extended differs from qty times unit_price, "
    "with correct as the right extended price in US dollars. "
    "corrected_total is the sum of correct extended prices over all lines of {co}, in US dollars."
)


def build(seed: int, tier: str, knobs, workspace) -> dict:
    rng = rng_for("T04", seed, tier)
    rooms, sched = [], []
    for level in (1, 2, 3):
        for i in range(1, 7):
            rooms.append({"id": len(rooms) + 1, "project_id": 1, "room_no": f"{level}{i:02d}",
                          "name": rng.choice(ROOM_NAMES), "level": str(level),
                          "area_sqft": float(rng.randrange(90, 700)), "ceiling_type": "ACT"})
    counts: dict[tuple[str, str], int] = {}
    for room in rooms:
        for kind in sorted(rng.sample(TYPES, rng.randrange(2, 4))):
            qty = rng.randrange(1, 9)
            counts[(kind, room["room_no"])] = qty
            sched.append({"room_no": room["room_no"], "equip_type": kind, "qty": qty})
    level_of = {r["room_no"]: r["level"] for r in rooms}

    # Plan the lines: some scoped to a level when chain_depth is 1 or more.
    pairs = sorted(counts)
    rng.shuffle(pairs)
    n_level = max(1, knobs.rows // 4) if knobs.chain_depth else 0
    lines, used = [], set()
    level_kinds = sorted({(k, level_of[r]) for k, r in counts})
    rng.shuffle(level_kinds)
    for kind, level in level_kinds[:n_level]:
        qty = sum(q for (k, r), q in counts.items() if k == kind and level_of[r] == level)
        lines.append({"item": f"{kind} - Level {level}", "true": qty, "kind": kind, "rooms": [
            r for (k, r) in counts if k == kind and level_of[r] == level]})
        used.add(kind + level)
    for kind, room in pairs:
        if len(lines) >= knobs.rows:
            break
        if kind + level_of[room] in used:
            continue
        lines.append({"item": f"{kind} - Room {room}", "true": counts[(kind, room)], "kind": kind, "rooms": [room]})
    rng.shuffle(lines)

    # Look-alike rows sit in the same rooms as real lines so a loose match overcounts.
    for line in rng.sample(lines, min(len(lines), knobs.near_miss)):
        sched.append({"room_no": rng.choice(line["rooms"]), "equip_type": LOOKALIKE[line["kind"]],
                      "qty": rng.randrange(1, 5)})

    co = f"CO-{rng.randrange(10, 20):02d}"
    other = f"CO-{rng.randrange(3, 10):02d}"
    bad = set(rng.sample(range(len(lines)), knobs.conflicts))
    n_qty = (knobs.conflicts + 1) // 2
    qty_lines = set(sorted(bad)[:n_qty])
    flags, total, co_rows = [], 0, []
    for no, line in enumerate(lines, start=1):
        price = rng.randrange(18 * 100, 240 * 100)
        qty = line["true"]
        total += qty * price
        ext = qty * price
        idx = no - 1
        if idx in qty_lines:
            qty = line["true"] + rng.choice((-1, 1)) * rng.randrange(1, 4)
            if qty <= 0:
                qty = line["true"] + rng.randrange(1, 4)
            ext = qty * price
            flags.append([no, "quantity", line["true"]])
        elif idx in bad:
            delta = rng.randrange(5, 60) * 100
            ext = qty * price - delta if rng.random() < 0.5 and qty * price > delta else qty * price + delta
            flags.append([no, "math", qty * price])
        co_rows.append({"number": co, "line_no": no, "item": line["item"], "qty": float(qty), "unit": "EA",
                        "unit_price": price / 100, "extended": ext / 100})
    for no in range(1, 4):
        kind, room = rng.choice(pairs)
        price = rng.randrange(18 * 100, 240 * 100)
        qty = counts[(kind, room)] + rng.randrange(1, 4)
        co_rows.append({"number": other, "line_no": no, "item": f"{kind} - Room {room}", "qty": float(qty),
                        "unit": "EA", "unit_price": price / 100, "extended": qty * price / 100 + 25})
    rng.shuffle(co_rows)
    for i, row in enumerate(co_rows, start=1):
        row.update({"id": i, "project_id": 1})
    rng.shuffle(sched)
    equipment = [{"id": i, "project_id": 1, "tag": f"R-{i:03d}", "equip_type": s["equip_type"],
                  "room_no": s["room_no"], "model": f"RC-{rng.randrange(10, 99)}", "qty": s["qty"]}
                 for i, s in enumerate(sched, start=1)]
    tables = {"projects": [project_row(rng)], "rooms": rooms, "equipment_schedule": equipment,
              "change_orders": co_rows}
    truth = {"change_order": co, "flags": flags, "corrected_total_cents": total}
    return {"tables": tables, "truth": truth, "prompt": PROMPT.format(co=co)}
