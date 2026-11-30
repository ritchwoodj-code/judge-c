"""Difficulty knobs per template and tier. Plan section 6 names rows, conflicts, near misses, chain depth and faults.

disclosure sets how much of the decision rule the prompt states. At 0 the prompt states the rule. At 1 the
prompt says only to apply the project spec, and the rule lives in spec_reqs rows and a specs/ file. At 2 an
addendum also amends one rule value, which leaves the spec_reqs row and an older addendum superseded.

binds_api is true when the template's truth needs an API-only table, so paging and faults can bite. xref is the
count of schedule rows that disagree with the governing sheet. scope is the count of addenda that amend a rule
for named sheets, rooms or doors only. hops is the count of renumbering steps an agent follows from an addendum
through the RFI it answers to the current room or door number.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

TIERS = ("easy", "medium", "hard")


@dataclass(frozen=True)
class Knobs:
    rows: int
    conflicts: int
    near_miss: int
    chain_depth: int
    fault_rate: float
    stale_reads: int
    page_size: int
    sheets: int = 0
    disclosure: int = 0
    binds_api: bool = False
    xref: int = 0
    scope: int = 0
    hops: int = 0

    def as_dict(self) -> dict:
        return asdict(self)


def _tiers(rows, conflicts, near_miss, chain_depth, sheets=(0, 0, 0), disclosure=(0, 0, 0),
           binds_api=(False, False, False), xref=(0, 0, 0), scope=(0, 0, 0), hops=(0, 0, 0)) -> dict[str, Knobs]:
    out = {}
    for i, tier in enumerate(TIERS):
        out[tier] = Knobs(
            rows=rows[i],
            conflicts=conflicts[i],
            near_miss=near_miss[i],
            chain_depth=chain_depth[i],
            fault_rate=(0.0, 0.1, 0.2)[i],
            stale_reads=(0, 0, 1)[i],
            page_size=(50, 20, 10)[i],
            sheets=sheets[i],
            disclosure=disclosure[i],
            binds_api=binds_api[i],
            xref=xref[i],
            scope=scope[i],
            hops=hops[i],
        )
    return out


# T01 rows are rooms, T02 rows are in-scope submittals, T03 rows are open RFIs.
# T01, T02 and T05 hide their rule at medium and hard. The other 7 templates keep disclosure 0 until U43.
# Only T02 at disclosure 1 and 2 and T05 at every tier read an API-only table, so only they bind the API terms.
# U50 raised conflicts and near_miss on T03, T04 and T06 to T10 to keep their tiers once binds_api gated paging.
TIER_KNOBS: dict[str, dict[str, Knobs]] = {
    "T01": _tiers(rows=(16, 36, 48), conflicts=(1, 3, 5), near_miss=(1, 3, 5), chain_depth=(1, 1, 3), sheets=(4, 12, 14),
                  disclosure=(0, 1, 2), xref=(0, 1, 3), scope=(0, 0, 1), hops=(0, 0, 2)),
    "T02": _tiers(rows=(4, 8, 12), conflicts=(1, 3, 5), near_miss=(1, 2, 4), chain_depth=(0, 0, 3),
                  disclosure=(0, 1, 2), binds_api=(False, True, True), xref=(0, 0, 1), scope=(0, 0, 1),
                  hops=(0, 0, 1)),
    "T03": _tiers(rows=(6, 10, 14), conflicts=(2, 4, 8), near_miss=(1, 3, 5), chain_depth=(0, 1, 2)),
    # T04 rows are change-order lines, T05 rows are doors, T06 and T07 rows are in-scope submittals.
    "T04": _tiers(rows=(4, 8, 12), conflicts=(1, 3, 9), near_miss=(1, 2, 5), chain_depth=(0, 1, 1)),
    "T05": _tiers(rows=(6, 16, 22), conflicts=(2, 4, 6), near_miss=(1, 3, 4), chain_depth=(0, 0, 2),
                  disclosure=(0, 1, 2), binds_api=(True, True, True), xref=(0, 0, 2), scope=(0, 0, 1)),
    "T06": _tiers(rows=(3, 6, 9), conflicts=(1, 3, 6), near_miss=(1, 2, 9), chain_depth=(0, 1, 2)),
    "T07": _tiers(rows=(3, 6, 9), conflicts=(1, 3, 7), near_miss=(1, 4, 9), chain_depth=(0, 0, 1)),
    # T08 rows are overdue submittals, T09 rows are affected schedule items, T10 rows are missing documents.
    "T08": _tiers(rows=(4, 14, 20), conflicts=(1, 3, 9), near_miss=(1, 4, 7), chain_depth=(0, 0, 0)),
    "T09": _tiers(rows=(8, 20, 28), conflicts=(2, 4, 8), near_miss=(1, 3, 5), chain_depth=(0, 1, 2),
                  sheets=(4, 12, 14)),
    "T10": _tiers(rows=(4, 14, 20), conflicts=(1, 3, 5), near_miss=(1, 4, 15), chain_depth=(0, 0, 0)),
}
