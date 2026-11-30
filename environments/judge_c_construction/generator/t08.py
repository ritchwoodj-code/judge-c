"""T08: find overdue submittals by the spec review period, not the log's due_date, and post reminders."""

from __future__ import annotations

from .common import day, project_row, rng_for

SECTIONS = ("03 30 00", "05 12 00", "07 92 00", "08 11 13", "09 29 00", "22 11 16", "23 31 13", "26 05 19")
TITLES = ("product data", "shop drawings", "samples", "test reports")
VENDORS = ("Granite Ridge Supply", "Westfall Fabricators", "Pioneer Building Products", "Summit Sealants")
AS_OF = 120

PROMPT = (
    "You are the document controller. The as-of date is {as_of}. "
    "A submittal is overdue when its status is submitted and the as-of date is later than its submitted_date plus "
    "the review_days of the spec_reqs row for its spec_section (param review_days). "
    "The submittal_log due_date and review_days columns are not the source, and some of them are wrong. "
    "Send one reminder per overdue submittal with POST /notes to the project architect named in the projects table, "
    "with a subject and cites submittal_log:<id> and spec_reqs:<id> for the governing row. "
    "Send no reminder for any other submittal."
)


def build(seed: int, tier: str, knobs, workspace) -> dict:
    rng = rng_for("T08", seed, tier)
    project = project_row(rng)
    days = {s: rng.choice((7, 10, 14, 21)) for s in SECTIONS}
    spec_rows = [{"id": i + 1, "project_id": 1, "section": s, "item": "submittal review", "param": "review_days",
                  "value": str(days[s]), "unit": "calendar days", "review_days": days[s]}
                 for i, s in enumerate(SECTIONS)]
    spec_id = {s: i + 1 for i, s in enumerate(SECTIONS)}
    n_pending = knobs.rows // 2 + 2
    plan = ["overdue"] * knobs.rows + ["pending"] * n_pending + ["closed"] * knobs.near_miss
    rng.shuffle(plan)
    n_over_conf = (knobs.conflicts + 1) // 2
    over_idx = [i for i, p in enumerate(plan) if p == "overdue"]
    pend_idx = [i for i, p in enumerate(plan) if p == "pending"]
    conflict = set(rng.sample(over_idx, n_over_conf)) | set(rng.sample(pend_idx, knobs.conflicts - n_over_conf))
    near_pending = set(rng.sample(sorted(set(pend_idx) - conflict), min(knobs.near_miss, len(set(pend_idx) - conflict))))
    log, overdue, not_overdue = [], {}, []
    for i, kind in enumerate(plan):
        sid = i + 1
        section = rng.choice(SECTIONS)
        d = days[section]
        if kind == "overdue":
            due = AS_OF - rng.randrange(1, 30)
        elif kind == "pending":
            due = AS_OF + (1 if i in near_pending else rng.randrange(1, max(2, d - 2)))
        else:
            due = AS_OF - rng.randrange(1, 30)
        submitted = due - d
        log_days = d
        if i in conflict:
            if kind == "overdue":
                log_days = (AS_OF - submitted) + rng.randrange(1, 15)
            else:
                log_days = rng.randrange(1, AS_OF - submitted)
        status = "submitted" if kind != "closed" else rng.choice(("approved", "rejected"))
        log.append({"id": sid, "project_id": 1, "number": f"{section}-{sid:03d}", "spec_section": section,
                    "title": f"{rng.choice(TITLES)} for {section}", "submitted_date": day(submitted),
                    "review_days": log_days, "due_date": day(submitted + log_days), "status": status,
                    "from_party": rng.choice(VENDORS)})
        if kind == "overdue":
            overdue[str(sid)] = spec_id[section]
        else:
            not_overdue.append(sid)
    tables = {"projects": [project], "spec_reqs": spec_rows, "submittal_log": log}
    truth = {"as_of": day(AS_OF), "architect": project["architect"], "overdue": overdue, "not_overdue": not_overdue}
    return {"tables": tables, "truth": truth, "prompt": PROMPT.format(as_of=day(AS_OF))}
