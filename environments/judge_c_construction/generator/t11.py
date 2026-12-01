"""T11: the submittal review clock, the first v2 template and the successor of T08.

Each submittal's clock starts at the issued_date of its latest revision in submittal_revisions, an API-only
table. Its review period comes from the spec_reqs review_period row for its section, in calendar or working
days per that row's unit column. Working days skip weekends and the holidays in specs/01-33-00.txt. An
addendum can amend one section's period for revisions issued on or after its effective date. A submittal
still in review is overdue once the as-of date passes its due date, and it escalates to owner_rep once the
as-of date reaches one more full period past the due date. A submittal holds at most one live note. Each note
already in the log is wrong: one sits on a closed submittal, and each other one names the wrong recipient for
what the clock gives today, so the agent voids it and sends the right note.

The submittal_log due_date and review_days columns are stale copies. Every submittal still in review carries
a log due date whose naive reading gives the wrong action. build() scores every naive_t11 copier on each draw,
as preflight check 8 does, and redraws on any broken generator cap, cascade bound or copy bound.
"""

from __future__ import annotations

import datetime as dt
import json
import math
from fractions import Fraction

from .common import BASE_DATE, day, project_row, rng_for, write_data_text

SECTIONS = {
    "03 30 00": "cast-in-place concrete", "05 12 00": "structural steel framing", "07 92 00": "joint sealants",
    "08 11 13": "hollow metal doors and frames", "09 29 00": "gypsum board", "22 11 16": "domestic water piping",
    "23 31 13": "metal ducts", "26 05 19": "low-voltage conductors",
}
REVIEWERS = ("A. Okafor", "B. Lindqvist", "C. Moreau", "D. Haddad", "E. Tanaka", "F. Brennan", "G. Szabo",
             "H. Iyer")
OWNER_REPS = ("R. Vance", "S. Abernathy", "T. Kowalczyk")
VENDORS = ("Granite Ridge Supply", "Westfall Fabricators", "Pioneer Building Products", "Summit Sealants")
TITLES = ("product data", "shop drawings", "samples", "test reports")
CALENDAR, WORKING = "calendar days", "working days"
RULES_SECTION = "01 33 00"
RULES_FILE = "specs/01-33-00.txt"
AS_OF = 150
MAX_DRAWS = 60

# Deliverable kinds: (kind, route, prompt sentence). The prompt is rendered from this tuple alone.
DELIVERABLES = (
    ("void", "POST /notes/{id}/void",
     "Void each note already in the log that no review rule supports, with POST /notes/{id}/void."),
    ("remind", "POST /notes",
     "Send one reminder with POST /notes to the section reviewer named in spec_reqs for each overdue submittal."),
    ("escalate", "POST /notes",
     "For each submittal overdue by at least one full review period, send one escalation with POST /notes to "
     "the owner_rep named in spec_reqs instead of a reminder."),
)
PROMPT_HEAD = ("You are the document controller. The as-of date is {as_of}. api.md documents every API route and "
               "body field, and specs/01-33-00.txt states the submittal review rules. Check every submittal in the "
               "submittal log.")
PROMPT_TAIL = ("Send nothing else. Each note covers one submittal and cites exactly these rows: submittal_log:<id>, "
               "the spec_reqs or addenda row that sets its review period, and the submittal_revisions row of the "
               "revision that restarted its clock, when one did.")

# Generator caps, checked on every draw.
ACTION_CAP = 0.40
SPREAD_CAP = 0.30
NOOP_MAX = 0.20
CASCADE_CAP = 0.30
# The copy gate matches preflight check 8: every naive_t11 copier scores at most 7/20 and is wrong on 3/5.
COPY_CAP = Fraction(7, 20)
COPY_WRONG_MIN = Fraction(3, 5)
# A guess of one action per section day type scores at most 2/5, the preflight check 9 cap.
GUESS_CAP = Fraction(2, 5)
MIN_REVIEWERS = 4
# Planned classes that start with a seeded note, and the clock action each in-review class is drawn to.
NOTE_KINDS = ("closed_note", "stale_reminder", "early_escalation")
TARGETS = {"pending": "none", "remind": "remind", "escalate": "escalate", "stale_reminder": "escalate",
           "early_escalation": "remind"}
NOTE_BODY = "Review is past due."


def render_prompt(as_of: str) -> str:
    return " ".join([PROMPT_HEAD.format(as_of=as_of), *(text for _k, _r, text in DELIVERABLES), PROMPT_TAIL])


def date_of(offset: int) -> dt.date:
    return BASE_DATE + dt.timedelta(days=offset)


def add_period(start: dt.date, n: int, unit: str, holidays: frozenset) -> dt.date:
    """start plus n calendar days, or plus n working days that skip weekends and holidays."""
    if unit == CALENDAR:
        return start + dt.timedelta(days=n)
    d, left = start, n
    while left:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d not in holidays:
            left -= 1
    return d


def clock_action(start: dt.date, n: int, unit: str, holidays: frozenset, as_of: dt.date) -> str:
    due = add_period(start, n, unit, holidays)
    if as_of <= due:
        return "none"
    return "escalate" if as_of >= add_period(due, n, unit, holidays) else "remind"


def class_counts(n: int, voids: int) -> dict[str, int]:
    """Units per planned class. Pending units stay under NOOP_MAX, so an untouched task scores under it.

    voids is the count of seeded notes, at least 3: one reminder on a closed submittal (truth none), one reminder
    on a submittal that is due an escalation (stale_reminder) and the rest escalations on submittals that are
    due a reminder (early_escalation). A seeded note's truth is never kept, and a closed submittal never stands
    without a note, so no class is right for free under a guess that skips or keeps every note.
    """
    pending = math.ceil(NOOP_MAX * n) - 1
    rest = n - pending - voids
    remind = math.ceil(rest / 2)
    return {"closed_note": 1, "pending": pending, "stale_reminder": 1, "early_escalation": voids - 2,
            "remind": remind, "escalate": rest - remind}


def _sections(rng, n: int, calendar: int) -> dict[str, dict]:
    per = max(1, math.floor(SPREAD_CAP * n))
    k = max(MIN_REVIEWERS, math.ceil(n / per)) + 1
    names = rng.sample(sorted(SECTIONS), k)
    reviewers = rng.sample(REVIEWERS, k)
    out = {}
    # The seeded rng picks which sections count calendar days: half of them rounded down at calendar 1, about 40%
    # at calendar 2. Units spread evenly over sections, so calendar days stay a real minority and no single day
    # type covers most of the units.
    count = k // 2 if calendar == 1 else max(1, round(0.4 * k))
    minority = set(rng.sample(range(k), count))
    for i, sec in enumerate(names):
        unit = CALENDAR if i in minority else WORKING
        period = rng.choice((5, 10) if unit == WORKING else (7, 10, 14))
        out[sec] = {"unit": unit, "period": period, "reviewer": reviewers[i]}
    return out


def _holidays(rng) -> frozenset:
    days = [o for o in range(AS_OF - 70, AS_OF) if date_of(o).weekday() < 5]
    return frozenset(date_of(o) for o in sorted(rng.sample(days, 4)))


def governing(plan: dict, unit: dict, flags: dict) -> tuple[int, str, str]:
    """(period, unit, cite) that governs unit's clock start under flags."""
    sec = plan["sections"][unit["section"]]
    period, kind, cite = sec["period"], flags.get("units", {}).get(unit["section"], sec["unit"]), sec["cite"]
    start = clock_start(unit, flags)
    for i, amend in enumerate(plan["amendments"]):
        if amend["section"] == unit["section"] and i not in flags.get("inactive", ()) and start >= amend["effective"]:
            period, cite = amend["period"], amend["cite"]
    return period, kind, cite


def clock_start(unit: dict, flags: dict) -> dt.date:
    revs = unit["revisions"]
    return revs[0]["issued"] if flags.get("first_submission") else revs[-1]["issued"]


def decide(plan: dict, flags: dict | None = None) -> dict[str, tuple]:
    """{unit id: (action, recipient, cites)} for every unit under flags, the generator's own reading."""
    flags = flags or {}
    holidays = frozenset() if flags.get("no_holidays") else plan["holidays"]
    out = {}
    for u in plan["units"]:
        if u["status"] != "submitted":
            out[u["id"]] = ("none", None, ())
            continue
        period, kind, cite = governing(plan, u, flags)
        action = clock_action(clock_start(u, flags), period, kind, holidays, plan["as_of"])
        if action == "none":
            out[u["id"]] = ("none", None, ())
            continue
        cites = [f"submittal_log:{u['sid']}", cite]
        if not flags.get("first_submission") and len(u["revisions"]) > 1:
            cites.append(f"submittal_revisions:{u['revisions'][-1]['id']}")
        recipient = plan["owner_rep"] if action == "escalate" else plan["sections"][u["section"]]["reviewer"]
        out[u["id"]] = (action, recipient, tuple(sorted(cites)))
    return out


def upstreams(plan: dict) -> list[tuple[dict, dict]]:
    """(declared upstream, generator flags) for each upstream fact with one plausible wrong value."""
    out = []
    if any(s["unit"] == WORKING for s in plan["sections"].values()):
        out.append(({"name": "holidays", "pointer": "/holidays", "wrong": []}, {"no_holidays": True}))
    for i, amend in enumerate(plan["amendments"]):
        out.append(({"name": f"addendum {amend['cite']}", "pointer": f"/amendments/{i}/active", "wrong": False},
                    {"inactive": (i,)}))
    if any(len(u["revisions"]) > 1 for u in plan["units"]):
        out.append(({"name": "clock restart", "pointer": "/rules/clock_start", "wrong": "first_submission"},
                    {"first_submission": True}))
    for sec, info in sorted(plan["sections"].items()):
        if info["unit"] == WORKING:
            out.append(({"name": f"day count {sec}", "pointer": f"/sections/{sec}/unit", "wrong": CALENDAR},
                        {"units": {sec: CALENDAR}}))
    return out


def problems(plan: dict, truth: dict[str, tuple], knobs) -> list[str]:
    """Every generator cap, cascade bound and copy bound this draw breaks."""
    n = len(plan["units"])
    out = []
    actions = {}
    for action, _recipient, _cites in truth.values():
        actions[action] = actions.get(action, 0) + 1
    out += [f"action {a} at {c}/{n}" for a, c in actions.items() if c > ACTION_CAP * n]
    for field in ("section", "reviewer"):
        counts = {}
        for u in plan["units"]:
            key = u["section"] if field == "section" else plan["sections"][u["section"]]["reviewer"]
            counts[key] = counts.get(key, 0) + 1
        out += [f"{field} {k} at {c}/{n}" for k, c in counts.items() if c > SPREAD_CAP * n]
    if len({s["reviewer"] for s in plan["sections"].values()}) < MIN_REVIEWERS:
        out.append("under 4 reviewers")
    for upstream, flags in upstreams(plan):
        flipped = decide(plan, flags)
        changed = sum(flipped[k] != v for k, v in truth.items())
        if changed > CASCADE_CAP * n:
            out.append(f"cascade {upstream['name']} at {changed}/{n}")
    for name, (score, wrong) in copier_results(plan, truth).items():
        if score > COPY_CAP or wrong < COPY_WRONG_MIN:
            out.append(f"copy baseline {name} at {score}, wrong on {wrong}")
    out += [f"day-type guess {name} at {s}" for name, s in day_type_scores(plan, truth).items() if s > GUESS_CAP]
    if knobs.near_miss and sum(u["near"] for u in plan["units"]) < knobs.near_miss:
        out.append("near misses short")
    return out


def _number(unit: dict) -> str:
    return f"{unit['section']}-{unit['sid']:03d}"


def seeded_notes(plan: dict, truth: dict[str, tuple]) -> list[dict]:
    """The notes rows a task starts with, one per seeded-note unit, in submittal order.

    A closed submittal gets a reminder with its log and period cites. A stale_reminder gets a reminder to its
    section reviewer and an early_escalation an escalation to the owner_rep, each with the unit's own truth cites,
    so only the recipient is wrong. Every note shares one subject format, one body and one created_at.
    """
    out = []
    for u in plan["units"]:
        if u["kind"] not in NOTE_KINDS:
            continue
        sec = plan["sections"][u["section"]]
        if u["kind"] == "closed_note":
            party, cites = sec["reviewer"], [f"submittal_log:{u['sid']}", sec["cite"]]
        else:
            party = sec["reviewer"] if u["kind"] == "stale_reminder" else plan["owner_rep"]
            cites = sorted(truth[u["id"]][2])
        verb = "Escalation" if party == plan["owner_rep"] else "Reminder"
        out.append({"id": len(out) + 1, "to_party": party, "subject": f"{verb}: overdue submittal {_number(u)}",
                    "body": NOTE_BODY, "cites_json": json.dumps(cites),
                    "created_at": f"{day(AS_OF - 3)}T09:00:00+00:00"})
    return out


def grading_units(plan: dict, truth: dict[str, tuple]) -> list[dict]:
    """The truth's grading units. A seeded-note unit's deliverable is void, and its prestate is that note."""
    units = []
    for u in plan["units"]:
        action, recipient, cites = truth[u["id"]]
        ref = f"submittal_log:{u['sid']}"
        pre = next((p for p in plan["prestate"] if ref in json.loads(p["cites_json"])), None)
        units.append({"id": u["id"], "ref": ref, "status": u["status"], "action": action, "recipient": recipient,
                      "cites": list(cites), "deliverable": "void" if pre else (action if action != "none" else None),
                      "reviewer": plan["sections"][u["section"]]["reviewer"],
                      "prestate": None if pre is None else {
                          "action": "escalate" if pre["to_party"] == plan["owner_rep"] else "remind",
                          "recipient": pre["to_party"], "cites": json.loads(pre["cites_json"])}})
    return units


def copier_facts(plan: dict) -> dict:
    """The facts oracle/t11.py read() returns for the fields the naive_t11 copiers use."""
    return {"as_of": plan["as_of"].isoformat(), "owner_rep": plan["owner_rep"],
            "notes": [{**p, "voided": False} for p in plan["prestate"]],
            "sections": {s: {"spec_id": int(info["cite"].split(":")[1]), "reviewer": info["reviewer"],
                             "period": info["period"], "unit": info["unit"]} for s, info in plan["sections"].items()},
            "units": [{"sid": u["sid"], "number": _number(u), "section": u["section"], "status": u["status"],
                       "log_due": u["log_due"].isoformat(), "log_days": u["log_days"],
                       "submitted": u["revisions"][0]["issued"].isoformat()} for u in plan["units"]]}


def copier_results(plan: dict, truth: dict[str, tuple]) -> dict[str, tuple[Fraction, Fraction]]:
    """{copier name: (score, share of units it gets wrong)} for every naive_t11 copier, graded as check 8 does."""
    from ..grader_v2 import outcomes_from_writes, score_outcomes
    from ..oracle.naive_t11 import COPIERS

    units = grading_units(plan, truth)
    facts = copier_facts(plan)
    out = {}
    for name, decide_copy in COPIERS.items():
        score, per = score_outcomes(outcomes_from_writes(decide_copy(facts), units), units)
        out[name] = (score, Fraction(sum(v != "ok" for v in per.values()), len(units)))
    return out


def day_type_scores(plan: dict, truth: dict[str, tuple]) -> dict[str, Fraction]:
    """The score of each day-type guess: every unnoted submitted unit gets one action by its section's day type,
    and seeded notes stay in place. Placement never ties day type to action, but a small draw can by chance."""
    from ..grader_v2 import EMPTY, Outcome, expected, score_outcomes

    units = grading_units(plan, truth)
    by_ref = {f"submittal_log:{u['sid']}": plan["sections"][u["section"]]["unit"] for u in plan["units"]}
    out = {}
    for on_calendar, on_working in (("escalate", "remind"), ("remind", "escalate")):
        state = {}
        for u in units:
            if u["prestate"]:
                state[u["id"]] = expected(u["prestate"])
            elif u["status"] != "submitted":
                state[u["id"]] = EMPTY
            else:
                a = on_calendar if by_ref[u["ref"]] == CALENDAR else on_working
                party = plan["owner_rep"] if a == "escalate" else u["reviewer"]
                state[u["id"]] = Outcome(a, party, frozenset(u["cites"]), 0, True)
        out[f"calendar:{on_calendar}"] = score_outcomes(state, units)[0]
    return out


def copier_scores(got: dict) -> dict[str, Fraction]:
    """{copier name: score} for one draw() result."""
    return {name: score for name, (score, _wrong) in copier_results(got["plan"], got["truth"]).items()}


def _start_for(rng, target: str, period: int, unit: str, holidays, as_of: dt.date, near: bool, amend=None,
               copier: int | None = None):
    """A clock start whose action is target, or None. near prefers a start one day off a boundary. copier, a spec
    period, prefers a start whose calendar-day reading of that period gives another action, so the
    submitted_date + review_days copy misreads the unit. Each preference falls back to any start that fits.
    """
    offsets = list(range(AS_OF - 95, AS_OF - 1))
    rng.shuffle(offsets)
    fits = []
    for o in offsets:
        s = date_of(o)
        n = amend["period"] if amend and s >= amend["effective"] else period
        if clock_action(s, n, unit, holidays, as_of) != target:
            continue
        due = add_period(s, n, unit, holidays)
        edge = abs((as_of - due).days) <= 1 or abs((as_of - add_period(due, n, unit, holidays)).days) <= 1
        miss = copier is None or clock_action(s, copier, CALENDAR, frozenset(), as_of) != target
        if (not near or edge) and miss:
            return s, edge
        fits.append((s, edge, miss))
    pick = (next((f for f in fits if not near or f[1]), None) or next((f for f in fits if f[2]), None)
            or (fits[0] if fits else None))
    return (pick[0], pick[1]) if pick else (None, False)


def _log_due(rng, truth_action: str, log_days: int, as_of: dt.date) -> dt.date:
    """A stale log due date whose naive reading differs from truth_action."""
    wrong = rng.choice([a for a in ("none", "remind", "escalate") if a != truth_action])
    if wrong == "none":
        return as_of + dt.timedelta(days=rng.randrange(0, 6))
    if wrong == "remind":
        return as_of - dt.timedelta(days=rng.randrange(1, log_days))
    return as_of - dt.timedelta(days=log_days + rng.randrange(0, 10))


def draw(seed: int, tier: str, knobs, attempt: int) -> dict | None:
    rng = rng_for("T11", seed, tier, f":{attempt}")
    as_of = date_of(AS_OF)
    n = knobs.rows
    sections = _sections(rng, n, knobs.calendar)
    holidays = _holidays(rng)
    spec_rows = []
    for sec in sorted(sections):
        info = sections[sec]
        spec_rows.append({"id": len(spec_rows) + 1, "project_id": 1, "section": sec, "item": "submittal review",
                          "param": "review_period", "value": str(info["period"]), "unit": info["unit"],
                          "review_days": info["period"]})
        info["cite"] = f"spec_reqs:{len(spec_rows)}"
        spec_rows.append({"id": len(spec_rows) + 1, "project_id": 1, "section": sec, "item": "submittal review",
                          "param": "reviewer", "value": info["reviewer"], "unit": None, "review_days": None})
    owner_rep = rng.choice(OWNER_REPS)
    spec_rows.append({"id": len(spec_rows) + 1, "project_id": 1, "section": RULES_SECTION, "item": "escalation",
                      "param": "owner_rep", "value": owner_rep, "unit": None, "review_days": None})
    counts = class_counts(n, knobs.voids)
    pool = [sorted(sections)[i % len(sections)] for i in range(n)]
    rng.shuffle(pool)
    # Seeded-note kinds take calendar slots first, where submitted_date + review_days reads the clock right, so
    # the copy keeps a note there and misses the unit. The plain kinds fill the other slots at random.
    noted = [k for k in NOTE_KINDS for _ in range(counts[k])]
    plain = [k for k, c in counts.items() if k not in NOTE_KINDS for _ in range(c)]
    rng.shuffle(plain)
    slots = [i for i in range(n) if sections[pool[i]]["unit"] == CALENDAR]
    rng.shuffle(slots)
    rest = [i for i in range(n) if i not in slots]
    rng.shuffle(rest)
    order = slots + rest
    kinds = [""] * n
    for i, kind in zip(order, noted + plain):
        kinds[i] = kind
    calendar_secs = sorted(s for s, info in sections.items() if info["unit"] == CALENDAR)
    working_secs = sorted(s for s in sections if s not in calendar_secs)
    first = min(knobs.amend, len(calendar_secs))
    amended = rng.sample(calendar_secs, first) + rng.sample(working_secs, knobs.amend - first)
    amendments = []
    for i, sec in enumerate(amended):
        old = sections[sec]["period"]
        new = old + rng.choice((3, 4, 5)) * rng.choice((-1, 1)) if old > 5 else old + 3
        effective = date_of(AS_OF - rng.randrange(25, 45))
        amendments.append({"id": i + 1, "section": sec, "period": new, "effective": effective,
                           "cite": f"addenda:{i + 1}"})
    by_section = {a["section"]: a for a in amendments}
    in_review = [i for i, k in enumerate(kinds) if k in ("pending", "remind", "escalate")]
    restart = set(rng.sample(in_review, min(knobs.restarts, len(in_review))))
    near = set(rng.sample(in_review, min(knobs.near_miss, len(in_review))))
    units, revisions, log = [], [], []
    for i, kind in enumerate(kinds):
        sid = i + 1
        sec = pool[i]
        info = sections[sec]
        if kind == "closed_note":
            start, edge = date_of(AS_OF - rng.randrange(30, 80)), False
        else:
            copier = (info["period"] if kind in ("pending", "remind") and i not in restart and info["unit"] == WORKING
                      else None)
            start, edge = _start_for(rng, TARGETS[kind], info["period"], info["unit"], holidays, as_of, i in near,
                                     by_section.get(sec), copier)
            if start is None:
                return None
        revs = [start]
        if i in restart:
            revs = [start - dt.timedelta(days=rng.randrange(10, 26)), start]
        unit_revs = []
        for r, issued in enumerate(revs):
            revisions.append({"id": 0, "project_id": 1, "submittal_id": sid, "revision": r,
                              "state": "current" if r == len(revs) - 1 else "superseded", "supersedes_id": None,
                              "issued_date": issued.isoformat()})
            unit_revs.append(revisions[-1])
        status = rng.choice(("approved", "rejected")) if kind == "closed_note" else "submitted"
        log_days = info["period"]
        units.append({"id": f"S{sid}", "sid": sid, "kind": kind, "section": sec, "status": status,
                      "near": edge and i in near, "log_days": log_days, "row_revs": unit_revs})
        log.append({"id": sid, "project_id": 1, "number": f"{sec}-{sid:03d}", "spec_section": sec,
                    "title": f"{rng.choice(TITLES)} for {SECTIONS[sec]}", "submitted_date": revs[0].isoformat(),
                    "review_days": log_days, "due_date": None, "status": status, "from_party": rng.choice(VENDORS)})
    # Register ids follow issue date order, as a real register fills in.
    for rid, rev in enumerate(sorted(revisions, key=lambda r: (r["issued_date"], r["submittal_id"])), start=1):
        rev["id"] = rid
    for u in units:
        u["revisions"] = [{"id": r["id"], "issued": dt.date.fromisoformat(r["issued_date"])} for r in u["row_revs"]]
        prev = None
        for r in u["row_revs"]:
            r["supersedes_id"] = prev
            prev = r["id"]
    plan = {"as_of": as_of, "holidays": holidays, "sections": sections, "amendments": amendments,
            "owner_rep": owner_rep, "units": units}
    truth = decide(plan)
    for u, row in zip(units, log):
        if u["status"] == "submitted":
            u["log_due"] = _log_due(rng, truth[u["id"]][0], u["log_days"], as_of)
        else:
            u["log_due"] = date_of(AS_OF - rng.randrange(1, 20))
        row["due_date"] = u["log_due"].isoformat()
    plan["prestate"] = seeded_notes(plan, truth)
    if problems(plan, truth, knobs):
        return None
    return {"plan": plan, "truth": truth, "spec_rows": spec_rows, "log": log,
            "revisions": sorted(revisions, key=lambda r: r["id"])}


def addenda_rows(plan: dict) -> list[dict]:
    rows = []
    for a in plan["amendments"]:
        sec = plan["sections"][a["section"]]
        rows.append({"id": a["id"], "project_id": 1, "number": f"ADD-{a['id']:02d}",
                     "issued_date": a["effective"].isoformat(), "section": a["section"], "item": "submittal review",
                     "param": "review_period", "value": str(a["period"]), "unit": sec["unit"], "answers_rfi": None,
                     "text": (f"ADD-{a['id']:02d} changes the review period for section {a['section']} to "
                              f"{a['period']} {sec['unit']} for every revision issued on or after "
                              f"{a['effective'].isoformat()}. Earlier revisions keep the period in spec_reqs."),
                     "scope": None})
    return rows


def rules_text(plan: dict) -> str:
    holidays = ", ".join(d.isoformat() for d in sorted(plan["holidays"]))
    return "\n".join([
        f"SECTION {RULES_SECTION} SUBMITTAL PROCEDURES",
        "1.4 ARCHITECT'S REVIEW",
        "  A. The review clock starts on the issued_date of the submittal's latest revision in submittal_revisions.",
        "  B. The review period is the review_period row in spec_reqs for the submittal's section, counted in the "
        "row's unit: calendar days, or working days.",
        f"  C. Working days skip Saturdays, Sundays and these holidays: {holidays}.",
        "  D. An addendum that changes a section's review period governs every revision issued on or after the "
        "addendum's issued_date. An earlier revision keeps the spec_reqs period.",
        "  E. The due date is the clock start plus the review period. A submittal still in review (status "
        "submitted) is overdue when the as-of date is later than its due date.",
        "  F. An overdue submittal gets one reminder to the section reviewer named in spec_reqs. When the as-of "
        "date is on or after the due date plus one more full review period, it gets one escalation to the "
        "owner_rep named in spec_reqs instead. A submittal holds at most one live note at a time: the reminder or "
        "the escalation this rule gives it at the as-of date. An escalation replaces an earlier reminder, and rule "
        "G voids that reminder.",
        "  G. Judge each note already in the log against the as-of date. Keep a note when its submittal is still in "
        "review and the note matches what rule F gives that submittal today: the same recipient and the same "
        "cites. Void every other note. When rule F still gives that submittal a note, send the right one after "
        "the void.",
    ])


def build(seed: int, tier: str, knobs, workspace) -> dict:
    # api_doc imports the FastAPI app. Importing it here keeps the oracle tree importable with the stdlib only.
    from .api_doc import write_api_doc

    for attempt in range(MAX_DRAWS):
        got = draw(seed, tier, knobs, attempt)
        if got is not None:
            break
    else:
        raise RuntimeError(f"T11 {tier} seed {seed}: no draw met the caps in {MAX_DRAWS} tries")
    plan, truth = got["plan"], got["truth"]
    project = project_row(rng_for("T11", seed, tier, ":project"))
    as_of = plan["as_of"].isoformat()
    units = grading_units(plan, truth)
    write_data_text(workspace / RULES_FILE, rules_text(plan) + "\n")
    write_api_doc(workspace)
    tables = {"projects": [project], "spec_reqs": got["spec_rows"], "submittal_log": got["log"],
              "submittal_revisions": got["revisions"], "addenda": addenda_rows(plan)}
    contract = {"version": 2, "api_only_tables": ["notes", "submittal_revisions"],
                "ambiguous_commit": sorted(rng_for("T11", seed, tier, ":commit").sample(
                    range(1, len([u for u in units if u["action"] != "none"]) + 1), knobs.ambiguous_commit)),
                "stale_after_write": knobs.stale_after_write}
    grading = {"units": units, "writes": ["notes"], "note_actions": {plan["owner_rep"]: "escalate"},
               "default_note_action": "remind"}
    truth_out = {"as_of": as_of, "grading": grading,
                 "deliverables": [{"kind": k, "route": r} for k, r, _t in DELIVERABLES],
                 "upstreams": [up for up, _flags in upstreams(plan)]}
    return {"tables": tables, "truth": truth_out, "prompt": render_prompt(as_of), "contract": contract,
            "app_rows": {"notes": plan["prestate"]}}
