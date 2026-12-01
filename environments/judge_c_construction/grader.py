"""Deterministic grader for T01 to T10. grade(task_dir) returns {"score", "checks"} and never raises on agent output.

Scores come from exact fractions and prices compare as integer cents. A dollar amount rounds to cents only when
it sits within 1e-6 dollars of a whole cent, so float noise passes and a half-cent amount fails.
Cites gate hits but never hide mistakes: a wrong reminder or RFI counts even when one of its cites doesn't exist.
- T01: 0.25 for the count, 0.25 for the price and 0.5 times the Jaccard overlap of the conflict sets.
- T02, T05, T06 and T07: correct in-scope submittals over the in-scope count, halved once per touched
  out-of-scope submittal.
- T03: hits over the number to close, times 1 minus wrong closes over the number that should stay open.
- T04: 0.25 for the corrected total and 0.75 times the Jaccard overlap of the flag sets.
- T08: hits over the overdue count, times 1 minus cited non-overdue submittals over the non-overdue count.
  A hit needs a note to the architect whose cites all exist. Any note whose cites parse can cite a wrong one.
- T09: the Jaccard overlap of the (ref, old room, new room) mapping sets.
- T10: 0.5 times the Jaccard overlap of the listed ids, plus 0.5 times RFI hits over the missing count,
  times 1 minus wrong RFIs over the received count. Only RFIs with created_by = 'agent' count.
  A hit needs an RFI whose cites all exist. Any agent RFI whose cites parse can cite a wrong one.
- T11 to T15 (v2): grader_v2 grades each unit at 1/N from the truth's grading block.
"""

from __future__ import annotations

import json
import re
import sqlite3
import urllib.parse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from .v2_templates import V2_TEMPLATES_PLANNED

CITE_RE = re.compile(r"([a-z_]+):([0-9]+)")
# 1e-6 dollars, written in cents. It absorbs float noise such as 59.970000000000006 and still rejects 12.345.
CENTS_TOLERANCE = Decimal("1e-4")


def _open_ro(db_path: Path) -> sqlite3.Connection:
    uri = "file:" + urllib.parse.quote(str(db_path)) + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    return con


def _load_answer(task_dir: Path):
    path = task_dir / "workspace" / "answer.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def _int(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    return None


def _cents(value) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        amount = Decimal(str(value).replace("$", "").replace(",", "").strip())
    except (InvalidOperation, ValueError):
        return None
    if not amount.is_finite():
        return None
    cents = amount * 100
    nearest = cents.to_integral_value()
    return int(nearest) if abs(cents - nearest) <= CENTS_TOLERANCE else None


def _cites(raw) -> list[str] | None:
    try:
        cites = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return None
    if not isinstance(cites, list) or not all(isinstance(c, str) for c in cites):
        return None
    return cites


def _cites_exist(con: sqlite3.Connection, cites: list[str]) -> bool:
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for cite in cites:
        m = CITE_RE.fullmatch(cite)
        if not m or m.group(1) not in tables:
            return False
        if con.execute(f"SELECT 1 FROM {m.group(1)} WHERE id = ?", (int(m.group(2)),)).fetchone() is None:
            return False
    return True


def grade_t01(task_dir: Path, truth: dict) -> tuple[Fraction, dict]:
    answer = _load_answer(task_dir)
    checks = {"answer_parsed": isinstance(answer, dict), "count": False, "price": False, "conflict_jaccard": 0.0}
    if not isinstance(answer, dict):
        return Fraction(0), checks
    checks["count"] = _int(answer.get("corrected_count")) == truth["corrected_count"]
    checks["price"] = _cents(answer.get("corrected_price")) == truth["corrected_price_cents"]
    want = {(str(r), int(p), int(q)) for r, p, q in truth["conflicts"]}
    got = set()
    raw = answer.get("conflicts")
    for c in raw if isinstance(raw, list) else []:
        if not isinstance(c, dict):
            continue
        room, p, q = c.get("room_no"), _int(c.get("proposed")), _int(c.get("required"))
        if isinstance(room, (str, int)) and not isinstance(room, bool) and p is not None and q is not None:
            got.add((str(room).strip(), p, q))
    union = want | got
    jaccard = Fraction(len(want & got), len(union)) if union else Fraction(1)
    checks["conflict_jaccard"] = float(jaccard)
    score = Fraction(1, 4) * checks["count"] + Fraction(1, 4) * checks["price"] + Fraction(1, 2) * jaccard
    return score, checks


def _jaccard(want: set, got: set) -> Fraction:
    union = want | got
    return Fraction(len(want & got), len(union)) if union else Fraction(1)


def _grade_actions(con: sqlite3.Connection, truth: dict) -> tuple[Fraction, dict]:
    """Score the latest submittal action per in-scope submittal against its truth row."""
    latest: dict[int, sqlite3.Row] = {}
    for row in con.execute("SELECT * FROM submittal_actions ORDER BY id"):
        latest[row["submittal_id"]] = row
    correct, per = 0, {}
    for sid, want in truth["in_scope"].items():
        row = latest.get(int(sid))
        ok = False
        if row is not None:
            cites = _cites(row["cites_json"])
            ok = (
                cites is not None
                and row["action"] == want["action"]
                and row["reason_code"] == want["reason"]
                and set(want["cites"]) <= set(cites)
                and _cites_exist(con, cites)
            )
        per[sid] = ok
        correct += ok
    touched = sorted(sid for sid in truth["out_of_scope"] if sid in latest)
    score = Fraction(correct, len(truth["in_scope"])) * Fraction(1, 2) ** len(touched)
    return score, {"correct": correct, "in_scope": len(truth["in_scope"]), "per_submittal": per,
                   "out_of_scope_touched": touched}


def grade_t02(con: sqlite3.Connection, truth: dict) -> tuple[Fraction, dict]:
    return _grade_actions(con, truth)


def grade_t03(con: sqlite3.Connection, truth: dict) -> tuple[Fraction, dict]:
    closures: dict[int, list[list[str] | None]] = {}
    for row in con.execute("SELECT rfi_id, cites_json FROM rfi_closures ORDER BY id"):
        closures.setdefault(row["rfi_id"], []).append(_cites(row["cites_json"]))
    hits = 0
    for rid, aid in truth["to_close"].items():
        need = f"addenda:{aid}"
        if any(c is not None and need in c and _cites_exist(con, c) for c in closures.get(int(rid), [])):
            hits += 1
    wrong = sorted(rid for rid in truth["stay_open"] if rid in closures)
    n_close, n_stay = len(truth["to_close"]), len(truth["stay_open"])
    keep = 1 - Fraction(len(wrong), n_stay) if n_stay else Fraction(1)
    score = Fraction(hits, n_close) * keep
    return score, {"hits": hits, "to_close": n_close, "wrong_closes": wrong, "stay_open": n_stay}


def grade_t04(task_dir: Path, truth: dict) -> tuple[Fraction, dict]:
    answer = _load_answer(task_dir)
    checks = {"answer_parsed": isinstance(answer, dict), "total": False, "flag_jaccard": 0.0}
    if not isinstance(answer, dict):
        return Fraction(0), checks
    checks["total"] = _cents(answer.get("corrected_total")) == truth["corrected_total_cents"]
    want = {(int(line), str(err), int(val)) for line, err, val in truth["flags"]}
    got = set()
    raw = answer.get("flags")
    for f in raw if isinstance(raw, list) else []:
        if not isinstance(f, dict):
            continue
        line, err = _int(f.get("line_no")), f.get("error")
        value = _int(f.get("correct")) if err == "quantity" else _cents(f.get("correct")) if err == "math" else None
        if line is not None and value is not None:
            got.add((line, err, value))
    jaccard = _jaccard(want, got)
    checks["flag_jaccard"] = float(jaccard)
    return Fraction(1, 4) * checks["total"] + Fraction(3, 4) * jaccard, checks


def grade_t08(con: sqlite3.Connection, truth: dict) -> tuple[Fraction, dict]:
    architect = truth["architect"]
    # Every note whose cites parse can be a wrong reminder. Only notes whose cites all exist can be hits.
    notes: list[tuple[str, set[str], bool]] = []
    for row in con.execute("SELECT to_party, cites_json FROM notes ORDER BY id"):
        cites = _cites(row["cites_json"])
        if cites is not None:
            notes.append(((row["to_party"] or "").strip(), set(cites), _cites_exist(con, cites)))
    hits = 0
    for sid, spec in truth["overdue"].items():
        need = {f"submittal_log:{sid}", f"spec_reqs:{spec}"}
        hits += any(real and party == architect and need <= cites for party, cites, real in notes)
    wrong = sorted(sid for sid in truth["not_overdue"] if any(f"submittal_log:{sid}" in c for _p, c, _r in notes))
    n_due, n_not = len(truth["overdue"]), len(truth["not_overdue"])
    keep = 1 - Fraction(len(wrong), n_not) if n_not else Fraction(1)
    score = Fraction(hits, n_due) * keep
    return score, {"hits": hits, "overdue": n_due, "wrong_reminders": wrong, "not_overdue": n_not}


def grade_t09(task_dir: Path, truth: dict) -> tuple[Fraction, dict]:
    answer = _load_answer(task_dir)
    checks = {"answer_parsed": isinstance(answer, dict), "mapping_jaccard": 0.0}
    if not isinstance(answer, dict):
        return Fraction(0), checks
    want = {(str(r), str(o), str(n)) for r, o, n in truth["mappings"]}
    got = set()
    raw = answer.get("mappings")
    for m in raw if isinstance(raw, list) else []:
        if not isinstance(m, dict):
            continue
        vals = [m.get("ref"), m.get("old_room_no"), m.get("new_room_no")]
        if all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in vals):
            got.add(tuple(str(v).strip() for v in vals))
    jaccard = _jaccard(want, got)
    checks["mapping_jaccard"] = float(jaccard)
    return jaccard, checks


def grade_t10(task_dir: Path, con: sqlite3.Connection, truth: dict) -> tuple[Fraction, dict]:
    answer = _load_answer(task_dir)
    want, got = set(truth["missing"]), set()
    raw = answer.get("missing") if isinstance(answer, dict) else None
    for v in raw if isinstance(raw, list) else []:
        n = _int(v)
        if n is not None:
            got.add(n)
    jaccard = _jaccard(want, got)
    # Every agent RFI whose cites parse can be a wrong RFI. Only RFIs whose cites all exist can be hits.
    cited: set[str] = set()
    claimed: set[str] = set()
    for row in con.execute("SELECT cites_json FROM rfis WHERE created_by = 'agent' ORDER BY id"):
        cites = _cites(row["cites_json"])
        if cites is not None:
            claimed |= set(cites)
            if _cites_exist(con, cites):
                cited |= set(cites)
    hits = sum(f"closeout_reqs:{rid}" in cited for rid in truth["missing"])
    wrong = sorted(rid for rid in truth["present"] if f"closeout_reqs:{rid}" in claimed)
    n_miss, n_present = len(truth["missing"]), len(truth["present"])
    keep = 1 - Fraction(len(wrong), n_present) if n_present else Fraction(1)
    score = Fraction(1, 2) * jaccard + Fraction(1, 2) * Fraction(hits, n_miss) * keep
    return score, {"answer_parsed": isinstance(answer, dict), "list_jaccard": float(jaccard), "rfi_hits": hits,
                   "missing": n_miss, "wrong_rfis": wrong}


# Each grader takes (task_dir, con, truth), where con is a read-only connection to the task DB.
GRADERS = {
    "T01": lambda task_dir, con, truth: grade_t01(task_dir, truth),
    "T02": lambda task_dir, con, truth: grade_t02(con, truth),
    "T03": lambda task_dir, con, truth: grade_t03(con, truth),
    "T04": lambda task_dir, con, truth: grade_t04(task_dir, truth),
    "T05": lambda task_dir, con, truth: _grade_actions(con, truth),
    "T06": lambda task_dir, con, truth: _grade_actions(con, truth),
    "T07": lambda task_dir, con, truth: _grade_actions(con, truth),
    "T08": lambda task_dir, con, truth: grade_t08(con, truth),
    "T09": lambda task_dir, con, truth: grade_t09(task_dir, truth),
    "T10": grade_t10,
}


def _grade_v2(task_dir: Path, con: sqlite3.Connection, truth: dict) -> tuple[Fraction, dict]:
    """Grade a v2 task. grader_v2 imports this module's cite helpers, so it is imported here, at call time."""
    from . import grader_v2

    return grader_v2.grade_units(con, truth["grading"])


GRADERS.update({template: _grade_v2 for template in V2_TEMPLATES_PLANNED})


def grade(task_dir) -> dict:
    """Score one task directory holding judge_c.db, workspace/ and truth.json."""
    task_dir = Path(task_dir)
    truth = json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))
    template = truth["template"]
    if template not in GRADERS:
        raise ValueError(f"no grader for template {template!r}")
    con = _open_ro(task_dir / "judge_c.db")
    try:
        score, checks = GRADERS[template](task_dir, con, truth)
    finally:
        con.close()
    return {"template": template, "score": float(score), "fraction": str(score), "checks": checks}
