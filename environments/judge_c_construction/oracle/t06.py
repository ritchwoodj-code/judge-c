"""T06 oracle: resolve the governing value per elevator param from spec and addenda, then act on each submittal."""

from __future__ import annotations

SECTION = "14 21 00"


def solve(tools) -> None:
    subs = tools.rows(f"SELECT id FROM submittal_log WHERE spec_section = '{SECTION}' ORDER BY id")
    items = tools.rows(
        "SELECT submittal_id, item, param, value FROM submittal_items"
        f" WHERE submittal_id IN (SELECT id FROM submittal_log WHERE spec_section = '{SECTION}') ORDER BY id"
    )
    gov: dict[tuple, tuple[str, str]] = {}
    older: dict[tuple, set[str]] = {}
    for r in tools.rows(f"SELECT id, item, param, value FROM spec_reqs WHERE section = '{SECTION}' ORDER BY id"):
        gov[(r["item"], r["param"])] = (r["value"], f"spec_reqs:{r['id']}")
    addenda = tools.rows(f"SELECT id, number, issued_date, item, param, value FROM addenda WHERE section = '{SECTION}'")
    for r in sorted(addenda, key=lambda r: (r["issued_date"], r["number"], r["id"])):
        key = (r["item"], r["param"])
        if key in gov:
            older.setdefault(key, set()).add(gov[key][0])
        gov[key] = (r["value"], f"addenda:{r['id']}")
    for sub in subs:
        superseded, mismatch = [], []
        for line in (i for i in items if i["submittal_id"] == sub["id"]):
            key = (line["item"], line["param"])
            if key not in gov or line["value"] == gov[key][0]:
                continue
            (superseded if line["value"] in older.get(key, set()) else mismatch).append(gov[key][1])
        if superseded:
            body = {"action": "reject", "reason_code": "superseded_by_addendum", "cites": superseded}
        elif mismatch:
            body = {"action": "reject", "reason_code": "param_mismatch", "cites": mismatch}
        else:
            body = {"action": "approve", "reason_code": "complies", "cites": []}
        result = tools.api_post(f"/submittals/{sub['id']}/action", body)
        if result.get("status") != 200:
            raise RuntimeError(f"action on submittal {sub['id']} failed: {result}")
