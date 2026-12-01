"""T11, the submittal review clock: oracle, noop, call counts, generator caps, preflight checks and api.md."""

import importlib
import json
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pytest

from judge_c_construction import grader
from judge_c_construction.app.main import create_app
from judge_c_construction.generator import generate
from judge_c_construction.oracle import solve
from judge_c_construction.oracle.local import local_client

REPO = Path(__file__).resolve().parents[3]
SEEDS = range(5)
CAP_SEEDS = range(20)
ORACLE_CALLS = (15, 35)
T11_TIERS = ("medium", "hard")
GATE_SEEDS = range(5)


def mod(name):
    """A T11 module, imported per test, so a missing module fails each test on its own."""
    return importlib.import_module(f"judge_c_construction.{name}")


def make(tmp_path, tier, seed):
    return generate("T11", seed, tier, tmp_path / f"T11-{tier}-{seed}", preflight=False)


def truth_of(task):
    return json.loads((task / "truth.json").read_text(encoding="utf-8"))


def units_of(task):
    return truth_of(task)["grading"]["units"]


@pytest.mark.parametrize("tier", T11_TIERS)
def test_score_v2_tags_each_t11_tier_with_its_own_tier(tier):
    knobs = mod("generator.knobs_v2").TIER_KNOBS_V2["T11"][tier]
    assert mod("generator.difficulty").tier_of_v2(knobs) == tier


def test_score_v2_adds_the_v2_terms_to_the_v1_score():
    difficulty, knobs_v2 = mod("generator.difficulty"), mod("generator.knobs_v2")
    k = knobs_v2.TIER_KNOBS_V2["T11"]["hard"]
    extra = 3 * k.calendar + 2 * k.restarts + 4 * k.amend + 3 * k.ambiguous_commit + 4 * k.stale_after_write + k.voids
    assert difficulty.score_v2(k) == difficulty.score(k) + extra


@pytest.mark.parametrize("tier", T11_TIERS)
@pytest.mark.parametrize("seed", SEEDS)
def test_oracle_scores_one_on_every_tier(tmp_path, tier, seed):
    task = make(tmp_path, tier, seed)
    solve("T11", local_client(task))
    result = grader.grade(task)
    assert result["score"] == 1.0, result["checks"]


@pytest.mark.parametrize("tier", T11_TIERS)
@pytest.mark.parametrize("seed", SEEDS)
def test_noop_scores_under_one_fifth(tmp_path, tier, seed):
    assert grader.grade(make(tmp_path, tier, seed))["score"] < 0.2


@pytest.mark.parametrize("tier", ["medium", "hard"])
@pytest.mark.parametrize("seed", SEEDS)
def test_oracle_calls_stay_between_15_and_35(tmp_path, tier, seed):
    task = make(tmp_path, tier, seed)
    calls = solve("T11", local_client(task)).count
    assert ORACLE_CALLS[0] <= calls <= ORACLE_CALLS[1], calls


@pytest.mark.parametrize("tier", T11_TIERS)
@pytest.mark.parametrize("seed", SEEDS)
def test_oracle_decide_agrees_with_the_generator_truth(tmp_path, tier, seed):
    task = make(tmp_path, tier, seed)
    oracle = mod("oracle.t11")
    facts = oracle.read(local_client(task))
    planned = {(w["recipient"], w["cites"]) for w in oracle.decide(facts)}
    want = {(u["recipient"], frozenset(u["cites"])) for u in units_of(task) if u["action"] != "none"}
    assert planned == want


@pytest.mark.parametrize("tier", T11_TIERS)
def test_caps_hold_on_every_task(tmp_path, tier):
    t11 = mod("generator.t11")
    for seed in CAP_SEEDS:
        task = make(tmp_path, tier, seed)
        units = units_of(task)
        n = len(units)
        for action, count in Counter(u["action"] for u in units).items():
            assert count <= 0.40 * n, (seed, action, count, n)
        con_task = json.loads((task / "task.json").read_text(encoding="utf-8"))
        assert con_task["prompt"] == t11.render_prompt(truth_of(task)["as_of"])
        for _kind, _route, text in t11.DELIVERABLES:
            assert text in con_task["prompt"]
        reviewers = Counter(u["reviewer"] for u in units)
        assert len(reviewers) >= 4 and max(reviewers.values()) <= 0.30 * n, (seed, reviewers)
        sections = Counter(section_of(task, u) for u in units)
        assert max(sections.values()) <= 0.30 * n, (seed, sections)
        escalations = {u["recipient"] for u in units if u["action"] == "escalate"}
        assert len(escalations) == 1 and escalations.isdisjoint(reviewers)


def section_of(task, unit):
    con = sqlite3.connect(task / "judge_c.db")
    try:
        sid = int(unit["ref"].split(":")[1])
        return con.execute("SELECT spec_section FROM submittal_log WHERE id = ?", (sid,)).fetchone()[0]
    finally:
        con.close()


@pytest.mark.parametrize("tier", T11_TIERS)
def test_calendar_type_cap_holds_on_every_task(tmp_path, tier):
    """Both T11 tiers carry both day types, each on at most 70% of units, so a constant guess of one type can't
    match most day counts."""
    for seed in CAP_SEEDS:
        task = make(tmp_path, tier, seed)
        con = sqlite3.connect(task / "judge_c.db")
        try:
            kinds = Counter(r[0] for r in con.execute(
                "SELECT s.unit FROM submittal_log l JOIN spec_reqs s ON s.section = l.spec_section "
                "AND s.param = 'review_period'"))
        finally:
            con.close()
        assert sum(kinds.values()) == len(units_of(task)), (seed, kinds)
        assert set(kinds) == {"calendar days", "working days"}, (seed, kinds)
        assert max(kinds.values()) <= 0.70 * sum(kinds.values()), (seed, kinds)


@pytest.mark.parametrize("tier", T11_TIERS)
def test_each_task_carries_a_contract_api_doc_rules_and_prestate_notes(tmp_path, tier):
    task = make(tmp_path, tier, 0)
    contract = json.loads((task / "contract.json").read_text(encoding="utf-8"))
    knobs = json.loads((task / "task.json").read_text(encoding="utf-8"))["knobs"]
    assert contract["version"] == 2
    assert set(contract["api_only_tables"]) == {"notes", "submittal_revisions"}
    assert len(contract["ambiguous_commit"]) == knobs["ambiguous_commit"]
    assert contract["stale_after_write"] == knobs["stale_after_write"]
    assert (task / "workspace" / "api.md").is_file() and (task / "workspace" / "specs" / "01-33-00.txt").is_file()
    seeded = [u for u in units_of(task) if u["prestate"]]
    assert len(seeded) == knobs["voids"] and all(u["deliverable"] == "void" for u in seeded)
    assert sorted(u["action"] for u in seeded) == ["escalate", "none", "remind"]


@pytest.fixture
def preflight_checks():
    """judgec_preflight.checks from the repo. The fixture drops judgec_preflight from sys.modules afterwards, so
    generate() in later tests never finds the preflight gate. It skips where judgec_preflight is absent.
    """
    if not (REPO / "tools" / "preflight" / "judgec_preflight").is_dir():
        pytest.skip("judgec_preflight is private and not in this repo")
    root = str(REPO / "tools" / "preflight")
    sys.path.insert(0, root)
    try:
        yield importlib.import_module("judgec_preflight.checks")
    finally:
        sys.path.remove(root)
        for name in [m for m in sys.modules if m.split(".")[0] == "judgec_preflight"]:
            del sys.modules[name]


@pytest.mark.parametrize("tier", T11_TIERS)
def test_preflight_checks_1_to_10_pass_on_every_tier(tmp_path, tier, preflight_checks):
    result = preflight_checks.run(make(tmp_path, tier, 0))
    assert set(result["checks"]) == {str(n) for n in range(1, 11)} - {"6"}
    assert result["verdict"] == "pass", {k: v for k, v in result["checks"].items() if not v["pass"]}


ROW_RE = re.compile(r"^\| (\w+) \| ([^|]+) \| (yes|no) \|$")
PARAM_RE = re.compile(r"\{\w+\}")


def doc_tables(text):
    """{POST route: [(field, type, required)]} parsed back out of api.md."""
    out, route = {}, None
    for line in text.splitlines():
        if line.startswith("### POST "):
            route = line[len("### POST "):]
            out[route] = []
        elif route and (m := ROW_RE.match(line)):
            out[route].append((m.group(1), m.group(2).strip(), m.group(3)))
    return out


def test_api_doc_matches_the_pydantic_models_and_the_app_routes(tmp_path):
    api_doc = mod("generator.api_doc")
    main = importlib.import_module("judge_c_construction.app.main")
    text = (make(tmp_path, "medium", 0) / "workspace" / "api.md").read_text(encoding="utf-8")
    tables = doc_tables(text)
    models = {"/submittals/{submittal_id}/action": main.ActionBodyV2, "/rfis": main.RfiBodyV2,
              "/rfis/{rfi_id}/close": main.CloseBodyV2, "/notes": main.NoteBodyV2,
              **{f"{p}/{{id}}/void": main.VoidBody for p in main.VOID_ROUTES}}
    assert set(tables) == set(models)
    for route, model in models.items():
        want = [(name, api_doc.type_name(info.annotation), "yes" if info.is_required() else "no")
                for name, info in model.model_fields.items()]
        assert tables[route] == want, route
    app = create_app(tmp_path / "x.db", tmp_path / "log.jsonl", 20, faults=None, contract={"version": 2})
    served = {(m, PARAM_RE.sub("{}", r.path)) for r in app.routes for m in getattr(r, "methods", ()) or ()
              if r.path != "/health"}
    documented = {("POST", PARAM_RE.sub("{}", r)) for r in tables}
    documented |= {("GET", PARAM_RE.sub("{}", line[len("- GET "):])) for line in text.splitlines()
                   if line.startswith("- GET ")}
    assert documented == served


def test_api_doc_hides_the_contract_fault_schedule(tmp_path):
    task = make(tmp_path, "hard", 0)
    text = (task / "workspace" / "api.md").read_text(encoding="utf-8")
    assert "ambiguous_commit" not in text and "contract" not in text
    with tempfile.TemporaryDirectory() as other:
        again = make(Path(other), "medium", 3)
        assert (again / "workspace" / "api.md").read_text(encoding="utf-8").splitlines()[1:] == text.splitlines()[1:]


def test_naive_copiers_include_submitted_date_plus_review_days_in_calendar_days():
    """The stronger copy baseline reads submitted_date and review_days off the log and counts calendar days."""
    naive = mod("oracle.naive_t11")
    sec = {"spec_id": 1, "reviewer": "A. Okafor", "period": 10, "unit": "working days"}
    facts = {"as_of": "2026-06-01", "owner_rep": "R. Vance", "notes": [], "sections": {"03 30 00": sec},
             "units": [{"sid": sid, "status": "submitted", "section": "03 30 00", "log_due": "2026-07-01",
                        "log_days": 10, "submitted": submitted}
                       for sid, submitted in ((1, "2026-05-10"), (2, "2026-05-25"), (3, "2026-05-15"))]}
    assert set(naive.COPIERS) == {"due_date", "submitted_plus_days"}
    got = {w["cites"]: (w["action"], w["recipient"]) for w in naive.COPIERS["submitted_plus_days"](facts)}
    assert got == {frozenset({"submittal_log:1", "spec_reqs:1"}): ("escalate", "R. Vance"),
                   frozenset({"submittal_log:3", "spec_reqs:1"}): ("remind", "A. Okafor")}
    assert naive.COPIERS["due_date"](facts) == []


# T11 redesign: seeded notes with mixed truths, the copy gate in the generator, medium and hard only.

GATE_CELLS = [(tier, seed) for tier in T11_TIERS for seed in GATE_SEEDS]
NOTE_SUBJECT_RE = re.compile(r"^(Reminder|Escalation): overdue submittal \d{2} \d{2} \d{2}-\d{3}$")


def test_t11_ships_medium_and_hard_only(tmp_path):
    assert tuple(mod("generator.knobs_v2").TIER_KNOBS_V2["T11"]) == T11_TIERS
    with pytest.raises(ValueError, match="T11 has no easy tier"):
        generate("T11", 0, "easy", tmp_path / "easy", preflight=False)


def test_class_counts_mix():
    assert mod("generator.t11").class_counts(16, 3) == {
        "closed_note": 1, "pending": 3, "stale_reminder": 1, "early_escalation": 1, "remind": 5, "escalate": 5}


def seeded_rows(task):
    con = sqlite3.connect(task / "judge_c.db")
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute("SELECT * FROM notes ORDER BY id")]
    finally:
        con.close()


@pytest.mark.parametrize("tier,seed", GATE_CELLS)
def test_seeded_notes_mix_truths(tmp_path, tier, seed):
    """One seeded note sits on a closed submittal, and two sit on submittals whose truth is the other note kind,
    with the right cites. No seeded field gives the answer away."""
    task = make(tmp_path, tier, seed)
    seeded = [u for u in units_of(task) if u["prestate"]]
    closed = [u for u in seeded if u["status"] != "submitted"]
    live = [u for u in seeded if u["status"] == "submitted"]
    assert len(closed) == 1 and closed[0]["action"] == "none"
    assert sorted(u["action"] for u in live) == ["escalate", "remind"]
    for u in live:
        assert u["prestate"]["recipient"] != u["recipient"]
        assert sorted(u["prestate"]["cites"]) == sorted(u["cites"])
    rows = seeded_rows(task)
    assert len(rows) == 3
    assert all(NOTE_SUBJECT_RE.match(r["subject"]) and r["body"] == "Review is past due." for r in rows), rows
    assert len({r["created_at"] for r in rows}) == 1


@pytest.fixture
def structural():
    """judgec_preflight.structural from the repo, dropped from sys.modules and skipped like preflight_checks."""
    if not (REPO / "tools" / "preflight" / "judgec_preflight").is_dir():
        pytest.skip("judgec_preflight is private and not in this repo")
    root = str(REPO / "tools" / "preflight")
    sys.path.insert(0, root)
    try:
        yield importlib.import_module("judgec_preflight.structural")
    finally:
        sys.path.remove(root)
        for name in [m for m in sys.modules if m.split(".")[0] == "judgec_preflight"]:
            del sys.modules[name]


@pytest.mark.parametrize("tier,seed", GATE_CELLS)
def test_checks_8_and_9_pass_every_seed(tmp_path, tier, seed, structural):
    got = structural.run(make(tmp_path, tier, seed))
    assert got["8"]["pass"], got["8"]
    assert got["9"]["pass"], got["9"]


def first_draw(tier, seed):
    t11 = mod("generator.t11")
    knobs = mod("generator.knobs_v2").TIER_KNOBS_V2["T11"][tier]
    return next(d for d in (t11.draw(seed, tier, knobs, a) for a in range(t11.MAX_DRAWS)) if d is not None)


@pytest.mark.parametrize("tier", T11_TIERS)
def test_generator_copy_gate_matches_check8(tmp_path, tier, structural):
    """The generator scores every naive_t11 copier the way check 8 does, so the two can't drift apart."""
    gen = mod("generator.t11").copier_scores(first_draw(tier, 0))
    check8 = structural.run(make(tmp_path, tier, 0))["8"]
    assert {name: str(score) for name, score in gen.items()} == check8["copiers"]
    assert set(gen) == set(mod("oracle.naive_t11").COPIERS)


def day_type_guess(task, calendar_action, working_action):
    """Each unnoted submitted unit gets one action by its section's day type. Seeded notes stay in place."""
    grader_v2 = importlib.import_module("judge_c_construction.grader_v2")
    truth = truth_of(task)
    con = sqlite3.connect(task / "judge_c.db")
    try:
        kind = dict(con.execute("SELECT l.id, s.unit FROM submittal_log l JOIN spec_reqs s "
                                "ON s.section = l.spec_section AND s.param = 'review_period'").fetchall())
        owner = con.execute("SELECT value FROM spec_reqs WHERE param = 'owner_rep'").fetchone()[0]
    finally:
        con.close()
    units = truth["grading"]["units"]
    state = {}
    for u in units:
        if u["prestate"]:
            state[u["id"]] = grader_v2.expected(u["prestate"])
        elif u["status"] != "submitted":
            state[u["id"]] = grader_v2.EMPTY
        else:
            a = calendar_action if kind[int(u["ref"].split(":")[1])] == "calendar days" else working_action
            state[u["id"]] = grader_v2.Outcome(a, owner if a == "escalate" else u["reviewer"], frozenset(u["cites"]),
                                               0, True)
    return grader_v2.score_outcomes(state, units)[0]


@pytest.mark.parametrize("tier,seed", GATE_CELLS)
def test_day_type_constant_guess_at_most_0_40(tmp_path, tier, seed):
    task = make(tmp_path, tier, seed)
    for calendar_action, working_action in (("escalate", "remind"), ("remind", "escalate")):
        assert day_type_guess(task, calendar_action, working_action) <= Fraction(2, 5), (calendar_action, seed)


def test_rules_text_one_live_note_and_keep_rule(tmp_path):
    rules = (make(tmp_path, "medium", 0) / "workspace" / "specs" / "01-33-00.txt").read_text(encoding="utf-8")
    flat = " ".join(rules.split())
    assert ("A submittal holds at most one live note at a time: the reminder or the escalation this rule gives it "
            "at the as-of date. An escalation replaces an earlier reminder, and rule G voids that reminder.") in flat
    assert ("Judge each note already in the log against the as-of date. Keep a note when its submittal is still in "
            "review and the note matches what rule F gives that submittal today: the same recipient and the same "
            "cites. Void every other note. When rule F still gives that submittal a note, send the right one after "
            "the void.") in flat


def test_v2_spike_manifest_names_t11_medium_and_hard_seed_0():
    """evals/v2/task-manifest.csv holds the V2-06 spike tasks, public, outside the frozen v1 manifest."""
    import csv

    from judge_c_construction import sandbox
    from judge_c_construction.generator.canary import CANARY

    path = REPO / "evals" / "v2" / "task-manifest.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        rows = {r["task_id"]: r for r in csv.DictReader(fh)}
    assert set(rows) == {"T11-1", "T11-2"}
    assert sandbox.resolve_task("T11-1", None, path) == ("T11", 0, "medium")
    assert sandbox.resolve_task("T11-2", None, path) == ("T11", 0, "hard")
    score_v2 = mod("generator.difficulty").score_v2
    knobs = mod("generator.knobs_v2").TIER_KNOBS_V2["T11"]
    for task_id, tier in (("T11-1", "medium"), ("T11-2", "hard")):
        r = rows[task_id]
        assert (r["split"], r["difficulty"], r["canary"]) == ("public", tier, CANARY)
        assert int(r["difficulty_score"]) == score_v2(knobs[tier])
        assert int(r["oracle_calls"]) >= 15 and r["long_horizon"] == "yes"
