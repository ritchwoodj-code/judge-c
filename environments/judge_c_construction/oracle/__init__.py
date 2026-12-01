"""Oracle solvers. solve(template, tools) works from the DB, the workspace and the API, never from truth.json."""

from __future__ import annotations

from dataclasses import dataclass

from . import t01, t02, t03, t04, t05, t06, t07, t08, t09, t10, t11
from .tools import Call, ToolClient

SOLVERS = {
    "T01": t01.solve, "T02": t02.solve, "T03": t03.solve, "T04": t04.solve, "T05": t05.solve,
    "T06": t06.solve, "T07": t07.solve, "T08": t08.solve, "T09": t09.solve, "T10": t10.solve,
    "T11": t11.solve,
}


@dataclass
class Trace:
    template: str
    calls: list[Call]

    @property
    def count(self) -> int:
        return len(self.calls)


def solve(template: str, tools: ToolClient) -> Trace:
    if template not in SOLVERS:
        raise ValueError(f"unknown template {template!r}")
    start = len(tools.calls)
    SOLVERS[template](tools)
    return Trace(template, tools.calls[start:])


__all__ = ["Trace", "ToolClient", "solve"]
