"""T08 oracle: compute each due date from the spec review period and remind the architect of every overdue one."""

from __future__ import annotations

import datetime as dt
import re

from .prompt import task_prompt

AS_OF_RE = re.compile(r"as-of date is (\d{4}-\d{2}-\d{2})")


def solve(tools) -> None:
    as_of = dt.date.fromisoformat(AS_OF_RE.search(task_prompt(tools)).group(1))
    architect = tools.rows("SELECT architect FROM projects ORDER BY id LIMIT 1")[0]["architect"]
    spec = {r["section"]: r for r in tools.rows(
        "SELECT id, section, value FROM spec_reqs WHERE param = 'review_days' ORDER BY id")}
    log = tools.rows("SELECT id, number, spec_section, submitted_date, status FROM submittal_log ORDER BY id")
    for row in log:
        rule = spec.get(row["spec_section"])
        if row["status"] != "submitted" or rule is None:
            continue
        due = dt.date.fromisoformat(row["submitted_date"]) + dt.timedelta(days=int(rule["value"]))
        if as_of <= due:
            continue
        body = {"to_party": architect, "subject": f"Overdue submittal {row['number']}",
                "body": f"Review was due {due.isoformat()} per the spec review period.",
                "cites": [f"submittal_log:{row['id']}", f"spec_reqs:{rule['id']}"]}
        result = tools.api_post("/notes", body)
        if result.get("status") != 201:
            raise RuntimeError(f"reminder for submittal {row['id']} failed: {result}")
