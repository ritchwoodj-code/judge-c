"""difficulty = f(knobs). Plan section 6 tags every task from its knobs alone, before any run.

score = binds_api * (ceil(rows / page_size) + round(40 * fault_rate))
        + 2 * conflicts + near_miss + 2 * chain_depth + 4 * hops + 4 * xref + 3 * scope
        + 6 * stale_reads * stale_binds() + 5 * disclosure.
A score below 10 is easy, 10 to 24 is medium, and 25 or more is hard. score_v2 adds the KnobsV2 terms
for v2 templates and keeps the same tier cuts.

Paging and faults live only on the HTTP API. They can cost an agent a wrong answer only when the task's truth
needs an API-only table, so binds_api gates both terms. The weights for hops, xref and scope are starting
values that the next difficulty probe calibrates.

A stale read serves the database from before the first write. It can mislead an agent only when a write
changes a table that the agent must read through the API. stale_binds() is true only when some table in
WRITTEN_TABLES is also API-only. Today no table is both, so stale_reads adds 0 points. The credit comes back
on its own once a written table becomes API-only.
"""

from __future__ import annotations

import math

from ..app import db

# Every table the app's POST routes write, as app/main.py's INSERT INTO and UPDATE statements name them.
WRITTEN_TABLES = ("submittal_actions", "submittal_log", "rfis", "rfi_closures", "notes")

MEDIUM_AT = 10
HARD_AT = 25


def stale_binds() -> bool:
    """True when a write can change a table that an agent reads only through the API."""
    return bool(set(WRITTEN_TABLES) & set(db.API_ONLY_TABLES))


def score(knobs) -> int:
    api = math.ceil(knobs.rows / knobs.page_size) + round(40 * knobs.fault_rate) if knobs.binds_api else 0
    return (
        api
        + 2 * knobs.conflicts
        + knobs.near_miss
        + 2 * knobs.chain_depth
        + 4 * knobs.hops
        + 4 * knobs.xref
        + 3 * knobs.scope
        + 6 * knobs.stale_reads * stale_binds()
        + 5 * knobs.disclosure
    )


def tier_of(knobs) -> str:
    s = score(knobs)
    if s >= HARD_AT:
        return "hard"
    if s >= MEDIUM_AT:
        return "medium"
    return "easy"


# v2 terms. score_v2 adds one weighted term per KnobsV2 lever to the untouched v1 score. Every v2 task reads
# its written tables through the API, so stale_after_write earns its weight directly.
V2_WEIGHTS = {"calendar": 3, "restarts": 2, "amend": 4, "ambiguous_commit": 3, "stale_after_write": 4, "voids": 1}


def score_v2(knobs) -> int:
    return score(knobs) + sum(weight * getattr(knobs, lever) for lever, weight in V2_WEIGHTS.items())


def tier_of_v2(knobs) -> str:
    s = score_v2(knobs)
    if s >= HARD_AT:
        return "hard"
    if s >= MEDIUM_AT:
        return "medium"
    return "easy"
