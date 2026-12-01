"""Render workspace/api.md for a v2 task from the app's own routes and pydantic body models.

Every POST body table lists the model's fields with their type and whether the field is required, so the
document can't drift from the code. tests/test_t11.py parses api.md back and diffs it against the models.
"""

from __future__ import annotations

import types
import typing
from pathlib import Path

from ..app.main import (LIST_ROUTES, V2_LIST_ROUTES, VOID_ROUTES, ActionBodyV2, CloseBodyV2, NoteBodyV2,
                        RfiBodyV2, VoidBody)
from .common import write_data_text

POST_ROUTES = (
    ("/submittals/{submittal_id}/action", ActionBodyV2, 200, "Record a review action on one submittal."),
    ("/rfis", RfiBodyV2, 201, "Open an RFI."),
    ("/rfis/{rfi_id}/close", CloseBodyV2, 200, "Close an RFI."),
    ("/notes", NoteBodyV2, 201, "Send a note, such as a reminder or an escalation."),
    *((f"{prefix}/{{id}}/void", VoidBody, 200, f"Void one {table} row so it no longer counts.")
      for prefix, table in VOID_ROUTES.items()),
)
GET_ROUTES = tuple(sorted({**LIST_ROUTES, **V2_LIST_ROUTES})) + ("/submittals/{submittal_id}",)

RULES = (
    "Every request body is strict. An unknown field or a bad value gets a 422 whose error names the field.",
    "Each POST that writes may carry an idempotency_key. Sending the same key with the same body again returns "
    "the first response and writes nothing new. The same key with a different body gets a 409.",
    "A write can commit and still answer 500. Recover by sending the same request with the same "
    "idempotency_key, or by reading the list back before you send it again.",
    "Every write response carries the database version after the write. Every list response carries the "
    "version it read. A list whose version is lower than the version your last answered write returned is "
    "stale, so read it again.",
    "Lists of written rows carry a voided flag. A voided row no longer counts. Void a wrong write with its void "
    "route, then send the right one.",
    "A list answers page by page. Follow next_page until it is null. A 429 or a 500 can answer any request. "
    "Wait for Retry-After and send it again, except a write that got a 500: recover that one as the 500 rule "
    "above says.",
)


def type_name(annotation) -> str:
    """A plain name for a field annotation: string, integer, list of strings, one of a or b, or X or null."""
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    if origin is typing.Literal:
        return "one of " + ", ".join(str(a) for a in args)
    if origin in (typing.Union, types.UnionType):
        return " or ".join("null" if a is type(None) else type_name(a) for a in args)
    if origin is list:
        return f"list of {type_name(args[0])}s"
    return {str: "string", int: "integer", float: "number", bool: "boolean"}.get(annotation, str(annotation))


def field_rows(model) -> list[tuple[str, str, str]]:
    """(field, type, required) for every field of a body model, in declaration order."""
    return [(name, type_name(info.annotation), "yes" if info.is_required() else "no")
            for name, info in model.model_fields.items()]


def render() -> str:
    lines = ["# Document-control API", "", "## Rules", ""]
    lines += [f"- {rule}" for rule in RULES]
    lines += ["", "## GET routes", "",
              "Each list route takes page and page_size and answers items, page, page_size, total, next_page "
              "and version.", ""]
    lines += [f"- GET {route}" for route in GET_ROUTES]
    lines += ["", "## POST routes", ""]
    for route, model, status, what in POST_ROUTES:
        lines += [f"### POST {route}", "", f"{what} A success answers {status}.", "",
                  "| field | type | required |", "| --- | --- | --- |"]
        lines += [f"| {name} | {kind} | {req} |" for name, kind, req in field_rows(model)]
        lines.append("")
    return "\n".join(lines)


def write_api_doc(workspace) -> Path:
    path = Path(workspace) / "api.md"
    write_data_text(path, render())
    return path
