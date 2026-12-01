"""v2 difficulty knobs. KnobsV2 adds the write-contract and review-clock levers to the untouched v1 Knobs.

calendar sets the day counting: 1 puts calendar days on half the sections, rounded down, and 2 on about 40%,
with working days and listed holidays everywhere else. Each template declares only the tiers it ships.
restarts is the count of submittals whose clock restarts at a later revision in submittal_revisions.
amend is the count of sections an addendum amends from its effective date.
ambiguous_commit is the count of writes that commit and then answer 500.
stale_after_write is the count of writes after which the next list read serves the pre-write rows.
voids is the count of notes seeded in the log, each of which the agent must void.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..v2_templates import V2_TEMPLATES_BUILT
from .knobs import TIERS, Knobs


@dataclass(frozen=True)
class KnobsV2(Knobs):
    calendar: int = 0
    restarts: int = 0
    amend: int = 0
    ambiguous_commit: int = 0
    stale_after_write: int = 0
    voids: int = 0


def _tiers_v2(tiers, rows, near_miss, calendar, restarts, amend, ambiguous_commit, stale_after_write,
              voids) -> dict[str, KnobsV2]:
    """Knobs for the listed tiers only. Each lever tuple runs parallel to tiers; fault_rate and page_size follow
    the tier as in v1."""
    out = {}
    for i, tier in enumerate(tiers):
        t = TIERS.index(tier)
        out[tier] = KnobsV2(
            rows=rows[i], conflicts=0, near_miss=near_miss[i], chain_depth=0, fault_rate=(0.0, 0.1, 0.2)[t],
            stale_reads=0, page_size=(50, 20, 10)[t], binds_api=True, calendar=calendar[i], restarts=restarts[i],
            amend=amend[i], ambiguous_commit=ambiguous_commit[i], stale_after_write=stale_after_write[i],
            voids=voids[i],
        )
    return out


# The built v2 templates, from the one declaration in v2_templates.py.
V2_TEMPLATES = V2_TEMPLATES_BUILT

# T11 rows are submittals in the log. T11 ships medium and hard only. Every v2 task binds the API, since its
# written tables are API-only.
TIER_KNOBS_V2: dict[str, dict[str, KnobsV2]] = {
    "T11": _tiers_v2(("medium", "hard"), rows=(16, 16), near_miss=(2, 4), calendar=(1, 2), restarts=(2, 4),
                     amend=(1, 2), ambiguous_commit=(1, 2), stale_after_write=(0, 2), voids=(3, 3)),
}
