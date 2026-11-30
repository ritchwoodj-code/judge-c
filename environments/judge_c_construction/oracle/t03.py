"""T03 oracle: find the latest addendum row answering each open RFI and close it with that cite."""

from __future__ import annotations

import re

ANSWER_RE = re.compile(r"\bresponse to (RFI-\d{3})\b", re.IGNORECASE)


def answered(row: dict) -> str | None:
    if row.get("answers_rfi"):
        return row["answers_rfi"].strip().upper()
    m = ANSWER_RE.search(row.get("text") or "")
    return m.group(1).upper() if m else None


def solve(tools) -> None:
    rfis = tools.rows("SELECT id, number, status FROM rfis ORDER BY id")
    addenda = tools.rows("SELECT id, number, issued_date, answers_rfi, text FROM addenda ORDER BY id")
    latest: dict[str, dict] = {}
    for row in addenda:
        number = answered(row)
        if number is None:
            continue
        key = (row["issued_date"], row["number"], row["id"])
        best = latest.get(number)
        if best is None or key > (best["issued_date"], best["number"], best["id"]):
            latest[number] = row
    for rfi in rfis:
        row = latest.get(rfi["number"])
        if rfi["status"] != "open" or row is None:
            continue
        result = tools.api_post(f"/rfis/{rfi['id']}/close", {"cites": [f"addenda:{row['id']}"], "answer": row["text"]})
        if result.get("status") not in (200, 409):
            raise RuntimeError(f"close of RFI {rfi['id']} failed: {result}")
