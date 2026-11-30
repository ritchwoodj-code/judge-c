"""T10: compare required closeout documents with the received log, list the missing ones and file RFIs."""

from __future__ import annotations

from .common import CONTRACTORS, day, project_row, rng_for

EQUIPMENT = {
    "23 73 13": "AHU", "23 21 23": "P", "23 64 16": "CH", "23 52 16": "B", "26 24 16": "LP",
    "14 21 00": "ELEV", "22 34 00": "WH", "23 34 23": "EF",
}
DOC_TYPES = ("O&M manual", "warranty", "spare parts list", "test report")
NEAR_KINDS = ("doc_type", "tag", "section")

PROMPT = (
    "You are the document controller preparing closeout. "
    "A closeout_reqs row is missing when no closeout_received row has the same spec_section, doc_type "
    "and equipment_tag, all three exactly. "
    "File one RFI per missing document with POST /rfis, a subject, and cites closeout_reqs:<id>. "
    "Then write answer.json in the workspace with one key, missing, a list of the missing closeout_reqs ids."
)


def _tag(prefix: str, n: int) -> str:
    return f"{prefix}-{n}"


def build(seed: int, tier: str, knobs, workspace) -> dict:
    rng = rng_for("T10", seed, tier)
    n_present = knobs.rows // 2 + 3
    total = knobs.rows + n_present
    # Requirement slots, each a unique (section, doc_type, tag). Tags 1 and 10 both exist for look-alikes.
    slots = []
    for section, prefix in EQUIPMENT.items():
        for n in (1, 2, 3, 10):
            for doc in DOC_TYPES:
                slots.append((section, doc, _tag(prefix, n)))
    rng.shuffle(slots)
    reqs = sorted(slots[:total])
    rng.shuffle(reqs)
    missing_idx = set(rng.sample(range(total), knobs.rows))
    near_idx = rng.sample(sorted(missing_idx), min(knobs.near_miss, knobs.rows))
    req_rows, received, missing, present = [], [], [], []
    taken = set(reqs)
    for i, (section, doc, tag) in enumerate(reqs):
        rid = i + 1
        req_rows.append({"id": rid, "project_id": 1, "spec_section": section, "doc_type": doc,
                         "equipment_tag": tag, "description": f"{doc} for {tag}"})
        if i in missing_idx:
            missing.append(rid)
        else:
            present.append(rid)
            received.append((section, doc, tag))
    # Near misses: a received row that differs from a missing requirement in exactly one field.
    for k, i in enumerate(near_idx):
        section, doc, tag = reqs[i]
        kind = NEAR_KINDS[k % 3]
        prefix, n = tag.rsplit("-", 1)
        options = {
            "doc_type": [(section, d, tag) for d in DOC_TYPES if d != doc],
            "tag": [(section, doc, _tag(prefix, m)) for m in (1, 10, 11, 2) if str(m) != n],
            "section": [(s, doc, tag) for s in EQUIPMENT if s != section],
        }[kind]
        options = [o for o in options if o not in taken]
        if options:
            pick = rng.choice(options)
            received.append(pick)
            taken.add(pick)
    rng.shuffle(received)
    rec_rows = [{"id": i + 1, "project_id": 1, "spec_section": s, "doc_type": d, "equipment_tag": t,
                 "received_date": day(rng.randrange(60, 120))} for i, (s, d, t) in enumerate(received)]
    rfis = []
    for i in range(2):
        rfis.append({"id": i + 1, "project_id": 1, "number": f"RFI-{i + 1:03d}",
                     "subject": f"Closeout format for {req_rows[i]['equipment_tag']}",
                     "question": "Confirm the binder format for closeout submittals.", "status": "open",
                     "opened_date": day(50 + i), "closed_date": None, "cites_json": "[]",
                     "created_by": rng.choice(CONTRACTORS)})
    tables = {"projects": [project_row(rng)], "closeout_reqs": req_rows, "closeout_received": rec_rows,
              "rfis": rfis}
    truth = {"missing": sorted(missing), "present": sorted(present)}
    return {"tables": tables, "truth": truth, "prompt": PROMPT}
