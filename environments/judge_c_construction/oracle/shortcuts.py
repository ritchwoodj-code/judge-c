"""Named shortcut oracles: each solves a lever template with one lever's hook swapped for a wrong reading.

no_xref trusts the schedule over the governing sheet. global_addendum applies every scoped addendum to every
target, as if its scope said nothing. no_hop ignores room_renumbering. Each must score below 1.0 wherever its
lever is on, which shows that the lever binds the answer.
"""

from __future__ import annotations

from typing import Callable

from . import t01, t02, t05
from .tools import ToolClient

LEVER_SOLVERS = {"T01": t01.solve, "T02": t02.solve, "T05": t05.solve}


def _global_addendum(gov: dict, addenda: list[dict], target: str) -> dict:
    """Apply every scoped addendum in issue order, whatever target its scope lists."""
    out = dict(gov)
    for a in sorted((a for a in addenda if a.get("scope")), key=lambda r: (r["issued_date"] or "", r["id"])):
        out[(a["section"], a["item"], a["param"])] = a["value"]
    return out


def _schedule_only(key: str, schedule, sheet: dict):
    """Keep the schedule's value and skip the governing sheet."""
    return schedule


def _no_hop(room: str, rows: list[dict]) -> str:
    """Keep the room or door number as written and skip room_renumbering."""
    return room


HOOKS: dict[str, dict[str, Callable]] = {
    "no_xref": {"drawn": _schedule_only},
    "global_addendum": {"apply_scope": _global_addendum},
    "no_hop": {"renumber": _no_hop},
}
LEVERS = {"no_xref": "xref", "global_addendum": "scope", "no_hop": "hops"}


def _shortcut(name: str) -> Callable[[str, ToolClient], None]:
    def run(template: str, tools: ToolClient) -> None:
        if template not in LEVER_SOLVERS:
            raise ValueError(f"shortcut {name} has no solver for template {template!r}")
        LEVER_SOLVERS[template](tools, **HOOKS[name])

    run.__name__ = name
    return run


SHORTCUT_ORACLES: dict[str, Callable[[str, ToolClient], None]] = {name: _shortcut(name) for name in HOOKS}

__all__ = ["HOOKS", "LEVERS", "SHORTCUT_ORACLES"]
