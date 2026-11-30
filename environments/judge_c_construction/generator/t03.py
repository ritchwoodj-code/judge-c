"""T03: close the open RFIs an addendum answers, cite the latest answering row, and leave the rest open."""

from __future__ import annotations

from .common import day, project_row, rng_for

SUBJECTS = (
    "Corridor soffit framing", "Roof drain overflow height", "Stair 2 handrail extension", "Door 114 frame depth",
    "Exam room sink rough-in", "Duct conflict at grid C/4", "Slab edge at curtain wall", "Electrical room clearance",
    "Fire damper access", "Toilet partition anchors", "Window sill flashing", "Elevator pit sump size",
    "Ceiling height in lobby", "Lab casework blocking", "Sprinkler head layout", "Exterior lighting circuit",
    "Masonry control joints", "Mechanical pad thickness", "Data closet ventilation", "Accessible ramp slope",
)
ANSWERS = (
    "Provide 5/8 in Type X gypsum board on both faces of the soffit.",
    "Set the overflow drain inlet 2 in above the primary drain.",
    "Extend the handrail 12 in beyond the top riser per the detail.",
    "Use a 5-3/4 in frame depth to match the wall assembly.",
    "Rough in the sink at 34 in to the rim for accessibility.",
    "Offset the duct 6 in north; the structure stays as drawn.",
    "Hold the slab edge 1 in back from the curtain wall line.",
    "Provide 42 in clearance in front of the panelboards.",
    "Add a 24 x 24 access door below each fire damper.",
    "Anchor the partitions to the overhead steel at 24 in spacing.",
    "Install a sill pan with end dams under every window.",
    "Size the sump at 24 x 24 x 24 in with a grate.",
)
GENERAL = (
    ("09 29 00", "gypsum board", "thickness", "5/8", "in", "Revise gypsum board thickness at corridors to 5/8 in."),
    ("08 71 00", "door closer", "finish", "US26D", None, "Revise door closer finish to satin chrome."),
    ("22 42 13", "lavatory", "mounting_height", "34", "in", "Revise lavatory rim height to 34 in."),
)
PROMPT = (
    "You are the document controller. Triage the open RFIs against the issued addenda. "
    "An addendum row answers an RFI through its answers_rfi column or through text such as 'Response to RFI-012'. "
    "When several addendum rows answer the same RFI, the latest addendum supersedes the earlier ones. "
    "Close each open RFI that an addendum answers with POST /rfis/{id}/close, citing the latest answering row "
    "as addenda:<id>. Leave every other RFI open."
)
NEAR_KINDS = ("twin_number", "remains_open", "passing_mention", "closed_answered")


def build(seed: int, tier: str, knobs, workspace) -> dict:
    rng = rng_for("T03", seed, tier)
    used: set[int] = set()

    def fresh(lo: int = 1, hi: int = 150) -> int:
        while True:
            n = rng.randrange(lo, hi)
            if n not in used and n % 100 >= 10:
                used.add(n)
                return n

    n_close = knobs.conflicts
    n_stay = knobs.rows - knobs.conflicts
    order = list(NEAR_KINDS)
    rng.shuffle(order)
    near_kinds = [order[i % len(order)] for i in range(knobs.near_miss)]

    # Each RFI record: number, status, role. Twin pairs read like RFI-014 next to RFI-104.
    records = []
    stay_numbers = []
    for kind in near_kinds:
        if kind == "twin_number":
            while True:
                a, b = rng.randrange(1, 10), rng.randrange(1, 10)
                stay, twin = 10 * a + b, 100 * a + b
                if stay not in used and twin not in used:
                    used.update((stay, twin))
                    break
            records.append({"n": stay, "status": "open", "role": "stay", "near": kind, "twin": twin})
            records.append({"n": twin, "status": "closed", "role": "closed", "near": "twin_target"})
            stay_numbers.append(stay)
        elif kind == "closed_answered":
            records.append({"n": fresh(), "status": "closed", "role": "closed", "near": kind})
        else:
            n = fresh()
            records.append({"n": n, "status": "open", "role": "stay", "near": kind})
            stay_numbers.append(n)
    while len(stay_numbers) < n_stay:
        n = fresh()
        records.append({"n": n, "status": "open", "role": "stay", "near": None})
        stay_numbers.append(n)
    for _ in range(n_close):
        records.append({"n": fresh(), "status": "open", "role": "close", "near": None})
    for _ in range(2):
        records.append({"n": fresh(), "status": "closed", "role": "closed", "near": None})
    rng.shuffle(records)

    rfis = []
    for rid, rec in enumerate(records, start=1):
        rec["id"] = rid
        opened = rng.randrange(0, 30)
        rfis.append({"id": rid, "project_id": 1, "number": f"RFI-{rec['n']:03d}", "subject": rng.choice(SUBJECTS),
                     "question": "Please confirm the intended condition; the drawings and specs disagree.",
                     "status": rec["status"], "opened_date": day(opened),
                     "closed_date": day(opened + 9) if rec["status"] == "closed" else None,
                     "cites_json": None, "created_by": "contractor"})

    n_add = 3 + knobs.chain_depth
    rows_by_add: list[list[dict]] = [[] for _ in range(n_add)]

    def answer_row(number: str, prior: str | None) -> dict:
        body = rng.choice(ANSWERS)
        if prior is None and rng.random() < 0.5:
            return {"answers_rfi": number, "text": body, "key": number}
        lead = f"Response to {number}" + (f", superseding the response in {prior}" if prior else "")
        return {"answers_rfi": None, "text": f"{lead}: {body}", "key": number}

    close_recs = [r for r in records if r["role"] == "close"]
    chained = close_recs[: knobs.chain_depth if knobs.chain_depth else 0]
    for rec in close_recs:
        number = f"RFI-{rec['n']:03d}"
        if rec in chained:
            start = rng.randrange(0, n_add - knobs.chain_depth)
            prior = None
            for k in range(start, start + knobs.chain_depth + 1):
                rows_by_add[k].append(answer_row(number, prior))
                prior = f"ADD-{k + 1:02d}"
        else:
            rows_by_add[rng.randrange(0, n_add)].append(answer_row(number, None))
    for rec in records:
        number = f"RFI-{rec['n']:03d}"
        k = rng.randrange(0, n_add)
        if rec["near"] == "twin_number":
            rows_by_add[k].append(answer_row(f"RFI-{rec['twin']:03d}", None))
        elif rec["near"] == "closed_answered":
            rows_by_add[k].append(answer_row(number, None))
        elif rec["near"] == "remains_open":
            rows_by_add[k].append({"answers_rfi": None, "key": None,
                                   "text": f"{number} remains open, response to follow in a later addendum."})
        elif rec["near"] == "passing_mention":
            rows_by_add[k].append({"answers_rfi": None, "key": None,
                                   "text": f"Clarify detail 5/A-501 as noted; see {number} for background."})
    for section, item, param, value, unit, text in rng.sample(GENERAL, 2):
        rows_by_add[rng.randrange(0, n_add)].append(
            {"answers_rfi": None, "key": None, "text": text, "section": section, "item": item, "param": param,
             "value": value, "unit": unit})

    addenda, latest, history = [], {}, {}
    for k, rows in enumerate(rows_by_add):
        rng.shuffle(rows)
        for row in rows:
            aid = len(addenda) + 1
            addenda.append({"id": aid, "project_id": 1, "number": f"ADD-{k + 1:02d}", "issued_date": day(40 + 14 * k),
                            "section": row.get("section"), "item": row.get("item"), "param": row.get("param"),
                            "value": row.get("value"), "unit": row.get("unit"), "answers_rfi": row["answers_rfi"],
                            "text": row["text"]})
            if row["key"]:
                history.setdefault(row["key"], []).append(aid)
                latest[row["key"]] = aid

    to_close = {str(r["id"]): latest[f"RFI-{r['n']:03d}"] for r in close_recs}
    superseded = {str(r["id"]): history[f"RFI-{r['n']:03d}"][:-1] for r in chained}
    stay_open = sorted(r["id"] for r in records if r["role"] == "stay")
    tables = {"projects": [project_row(rng)], "rfis": rfis, "addenda": addenda}
    truth = {"to_close": to_close, "stay_open": stay_open, "superseded": superseded}
    return {"tables": tables, "truth": truth, "prompt": PROMPT}
