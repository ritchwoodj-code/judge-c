"""Shared generator helpers: the seeded RNG, synthetic names, dates and the one-transaction DB writer."""

from __future__ import annotations

import datetime as dt
import json
import random
import sqlite3
from pathlib import Path

from ..app import db
from .canary import CANARY, META_ROWS

BASE_DATE = dt.date(2026, 1, 5)

PROJECT_NAMES = (
    "Riverside Outpatient Clinic",
    "Maple Street Library Annex",
    "Harbor View Middle School",
    "Northgate Transit Center",
    "Cedar Hall Research Lab",
    "Lakeshore Community Center",
)
OWNERS = ("City of Fairhaven", "Westbrook School District", "County Health Authority", "Granite State University")
ARCHITECTS = ("Studio Arden Architects", "Linwood Design Group", "Halvorsen Partners")
CONTRACTORS = ("Blue Ridge Builders", "Keystone General Contracting", "Ironwood Construction")


def rng_for(template: str, seed: int, tier: str, salt: str = "") -> random.Random:
    """Every random draw comes from this string-seeded RNG, never from hash() or set order."""
    return random.Random(f"judge-c:{template}:{seed}:{tier}{salt}")


def day(offset: int) -> str:
    return (BASE_DATE + dt.timedelta(days=offset)).isoformat()


def project_row(rng: random.Random) -> dict:
    return {
        "id": 1,
        "project_id": 1,
        "name": rng.choice(PROJECT_NAMES),
        "number": f"P-{rng.randrange(100, 1000)}",
        "owner": rng.choice(OWNERS),
        "architect": rng.choice(ARCHITECTS),
        "contractor": rng.choice(CONTRACTORS),
    }


def write_db(path: Path, tables: dict[str, list[dict]]) -> None:
    """Build the schema and rows in memory, then copy the DB to disk with one backup call.

    A file DB commits each schema statement on its own, which costs about 1 s per task. The in-memory
    build costs a few ms. The meta table gets the canary and the generated-file marker.
    """
    unknown = set(tables) - set(db.PLAN_TABLES)
    if unknown:
        raise ValueError(f"unknown tables: {sorted(unknown)}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    mem = sqlite3.connect(":memory:")
    try:
        mem.executescript(db.SCHEMA_PATH.read_text(encoding="utf-8"))
        for table in db.PLAN_TABLES:
            for row in tables.get(table, []):
                cols = list(row)
                mem.execute(
                    f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                    [row[c] for c in cols],
                )
        mem.executemany("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", META_ROWS)
        mem.commit()
        disk = sqlite3.connect(path)
        try:
            mem.backup(disk)
        finally:
            disk.close()
    finally:
        mem.close()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def write_data_text(path: Path, text: str) -> None:
    """Write a workspace data file whose first line carries the canary and the marker."""
    write_text(path, f"# {CANARY}\n{text}")


def write_json(path: Path, data, canary: bool = True) -> None:
    """Write sorted JSON. The "_canary" key sorts ahead of every lowercase key, so it lands in the first bytes."""
    payload = {"_canary": CANARY, **data} if canary else data
    write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def fault_seed(template: str, seed: int, tier: str) -> int:
    return rng_for(template, seed, tier, ":faults").getrandbits(32)


# Rule records for disclosure 1 and 2 (T01, T02 and T05). The prompt then says only to apply the project spec.
PRECEDENCE = "an addendum governs over this section, and a later addendum governs over an earlier one"
REGISTER_STATES = ("current", "superseded", "void", "withdrawn")


def rule_values(seed: int, options: tuple) -> tuple:
    """Return (governing, spec, older addendum) values for a seed. Each draw is a different option.

    The governing value is options[seed % 3], so 3 consecutive seeds cover all 3 options. At disclosure 1
    only the governing value appears, in spec_reqs. At disclosure 2 spec_reqs states the spec value, an older
    addendum states the third value, and a newer addendum restores the governing value.
    """
    n = len(options)
    return options[seed % n], options[(seed + 1) % n], options[(seed + 2) % n]


def spec_file(section: str) -> str:
    return f"specs/{section.replace(' ', '_')}.txt"


def write_spec_file(workspace: Path, section: str, text: str) -> str:
    """Write the spec section text into the workspace and return its workspace path."""
    name = spec_file(section)
    write_data_text(Path(workspace) / name, text)
    return name


def rule_addenda(section: str, item: str, param: str, unit: str | None, older, governing, issued: int,
                 scope: tuple | None = None) -> list[dict]:
    """Two addenda on one rule value: ADD-01 sets the older value, and ADD-02 supersedes it with the governing one.

    scope is (value, kind, names) for the scope lever. Then ADD-02, issued between the pair, sets value for the
    listed sheets, rooms or doors only. ADD-03 supersedes ADD-01 with the governing value and says the listed
    targets keep ADD-02's value, so the latest unscoped addendum still carries the governing value.
    """
    tail = f" {unit}" if unit else ""
    if scope is not None:
        value, kind, names = scope
        return [
            {"id": 1, "project_id": 1, "number": "ADD-01", "issued_date": day(issued), "section": section,
             "item": item, "param": param, "value": str(older), "unit": unit, "answers_rfi": None,
             "text": f"ADD-01 changes {param} for {item} in section {section} to {older}{tail}."},
            scoped_addendum(2, section, item, param, unit, value, kind, names, issued + 7),
            {"id": 3, "project_id": 1, "number": "ADD-03", "issued_date": day(issued + 14), "section": section,
             "item": item, "param": param, "value": str(governing), "unit": unit, "answers_rfi": None,
             "text": (f"ADD-03 supersedes ADD-01 and changes {param} for {item} in section {section} to "
                      f"{governing}{tail}. The {kind} that ADD-02 lists keep the {param} that ADD-02 sets.")},
        ]
    return [
        {"id": 1, "project_id": 1, "number": "ADD-01", "issued_date": day(issued), "section": section, "item": item,
         "param": param, "value": str(older), "unit": unit, "answers_rfi": None,
         "text": f"ADD-01 changes {param} for {item} in section {section} to {older}{tail}."},
        {"id": 2, "project_id": 1, "number": "ADD-02", "issued_date": day(issued + 14), "section": section,
         "item": item, "param": param, "value": str(governing), "unit": unit, "answers_rfi": None,
         "text": f"ADD-02 supersedes ADD-01 and changes {param} for {item} in section {section} to {governing}{tail}."},
    ]


def register_rows(log: list[dict], state: dict[int, str], revision: dict[int, int],
                  supersedes: dict[int, int]) -> list[dict]:
    """One submittal_revisions row per submittal_log row. A submittal missing from state is current."""
    rows = []
    for sub in sorted(log, key=lambda r: (r["submitted_date"], r["id"])):
        sid = sub["id"]
        rows.append({"id": len(rows) + 1, "project_id": 1, "submittal_id": sid, "revision": revision.get(sid, 0),
                     "state": state.get(sid, "current"), "supersedes_id": supersedes.get(sid),
                     "issued_date": sub["submitted_date"]})
    return rows


def register_with_twins(rng: random.Random, subs: list[dict], log: list[dict], offsets: dict[int, int]) -> list[dict]:
    """Build the register for a log whose subs may carry "state" and "twin" keys.

    subs[i] became log row i + 1. A sub with "twin" is an older revision of that in-scope sub, so it takes the
    twin's number, a date 12 to 19 days before the twin's, and the superseded state. The twin becomes
    revision 1 and points back at it.
    """
    sid_of = {id(sub): sid for sid, sub in enumerate(subs, start=1)}
    state, revision, supersedes = {}, {}, {}
    for sid, sub in enumerate(subs, start=1):
        if "state" not in sub:
            continue
        state[sid] = sub["state"]
        if "twin" in sub:
            twin = sid_of[id(sub["twin"])]
            row, twin_row = log[sid - 1], log[twin - 1]
            offset = offsets[twin] - rng.randrange(12, 20)
            row.update({"number": twin_row["number"], "submitted_date": day(offset),
                        "due_date": day(offset + row["review_days"])})
            revision[twin] = 1
            supersedes[twin] = sid
    return register_rows(log, state, revision, supersedes)


# U50 levers. xref and hops need a spec file to state their precedence, so they need disclosure 1 or more.
# scope amends a rule that an addendum already amends, so it needs disclosure 2.
LEVER_MIN_DISCLOSURE = {"xref": 1, "hops": 1, "scope": 2}
SCOPE_RULE = ("an addendum with a scope amends its value only for the sheets, rooms or doors its scope lists, and "
              "that value holds for them over every unscoped addendum; every other sheet, room or door keeps the "
              "value that the spec and the unscoped addenda set")


def check_levers(template: str, knobs) -> None:
    """Raise ValueError when a lever is on but the task would carry no readable source for its rule."""
    for lever, least in LEVER_MIN_DISCLOSURE.items():
        if getattr(knobs, lever) > 0 and knobs.disclosure < least:
            raise ValueError(f"{template}: {lever} needs disclosure {least} or more, got {knobs.disclosure}")


def lever_rule_rows(section: str, rules: dict[str, str], first_id: int, review_days: int) -> list[dict]:
    """One spec_reqs precedence row per lever that is on, with param '<lever>_rule'."""
    return [{"id": first_id + i, "project_id": 1, "section": section, "item": "precedence", "param": f"{lever}_rule",
             "value": rule, "unit": None, "review_days": review_days}
            for i, (lever, rule) in enumerate(sorted(rules.items()))]


def lever_spec_lines(heading: str, rules: dict[str, str]) -> list[str]:
    """The spec file paragraph that states each lever's rule word for word, as its spec_reqs row does."""
    if not rules:
        return []
    ordered = [rule for _lever, rule in sorted(rules.items())]
    return [heading] + [f"  {chr(65 + i)}. Coordination rule: {rule}." for i, rule in enumerate(ordered)]


def scoped_addendum(add_id: int, section: str, item: str, param: str, unit: str | None, value, kind: str,
                    names: list[str], issued: int) -> dict:
    """ADD-0n amends one rule value for the listed sheets, rooms or doors only. kind is sheets, rooms or doors."""
    tail = f" {unit}" if unit else ""
    number = f"ADD-{add_id:02d}"
    listed = ", ".join(names)
    return {"id": add_id, "project_id": 1, "number": number, "issued_date": day(issued), "section": section,
            "item": item, "param": param, "value": str(value), "unit": unit, "answers_rfi": None,
            "scope": f"{kind}: {listed}",
            "text": (f"{number} changes {param} for {item} in section {section} to {value}{tail} for {kind} "
                     f"{listed} only. Every other one of the {kind} keeps the {param} the other addenda set.")}


def hop_chain(first_add: int, section: str, kind: str, start: str, numbers: list[str], issued: int,
              where: str) -> dict[str, list[dict]]:
    """Renumber start through each of numbers in turn. Each step is an RFI that an addendum answers.

    kind is 'room' or 'door'. where names the sheet or schedule that shows the final number. Returns addenda,
    rfis and room_renumbering rows. Each room_renumbering row points at the addendum that made the change.
    """
    adds, rfis, steps = [], [], []
    old = start
    for k, new in enumerate(numbers):
        add_id, rfi_no = first_add + k, f"RFI-{k + 1:03d}"
        opened = issued + 5 * k
        rfis.append({"id": k + 1, "project_id": 1, "number": rfi_no, "subject": f"{kind.title()} number for {kind} {old}",
                     "question": f"The {kind} schedules list {kind} {old}. Please confirm the current {kind} number.",
                     "status": "closed", "opened_date": day(opened), "closed_date": day(opened + 3),
                     "cites_json": None, "created_by": "contractor"})
        last = k == len(numbers) - 1
        tail = f" {where} shows {kind} {new}." if last else f" A later addendum may renumber {kind} {new} again."
        adds.append({"id": add_id, "project_id": 1, "number": f"ADD-{add_id:02d}", "issued_date": day(opened + 3),
                     "section": section, "item": f"{kind} number", "param": "renumbering",
                     "value": "room_renumbering", "unit": None, "answers_rfi": rfi_no,
                     "text": f"ADD-{add_id:02d} answers {rfi_no}: {kind} {old} is renumbered {new}.{tail}"})
        steps.append({"id": k + 1, "project_id": 1, "addendum_id": add_id, "old_room_no": old, "new_room_no": new})
        old = new
    return {"addenda": adds, "rfis": rfis, "room_renumbering": steps}
