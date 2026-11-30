"""U42 difficulty levers on T01, T02 and T05: rule disclosure, API-only live tables and judgment distractors.

Each test maps to one U42 done criterion. D2 checks the prompts, D3 the per-seed rule values, D4 the shared
API-only refusal, D5 the oracle's paging and fault retries, D6 the difficulty bands and D7 the superseded
revisions that sit out of scope. The U49 tests close the U42 review findings. sql_query reads only the export
tables, the hidden rule changes an outcome on every seed, every chain_depth point changes the data, and
stale_reads earns credit only when a write can change an API-only read. The U50 tests gate paging and fault
points on binds_api, cut the chain_depth weight to 2 and check the xref, scope and hops levers on T01, T02, T05.
"""

import dataclasses
import importlib.util
import inspect
import json
import math
import re
import sqlite3
import sys
from pathlib import Path
from unittest import mock

import pytest

from judge_c_construction import grader, tools_core
from judge_c_construction.app import db
from judge_c_construction.app.main import LIST_ROUTES
from judge_c_construction.app import main as app_main
from judge_c_construction.generator import BUILDERS, generate
from judge_c_construction.generator import difficulty
from judge_c_construction.generator.knobs import TIER_KNOBS, TIERS
from judge_c_construction.oracle import solve
from judge_c_construction.oracle import tools as oracle_tools
from judge_c_construction.oracle.local import local_client
from judge_c_construction.oracle import t01 as oracle_t01
from judge_c_construction.oracle import t02 as oracle_t02
from judge_c_construction.oracle import t05 as oracle_t05
from judge_c_construction.oracle.manifest import TEMPLATES, slots
from judge_c_construction.oracle.shortcuts import SHORTCUT_ORACLES

_WALL = Path(__file__).resolve().parents[3] / "validation" / "sql_wall.py"
_spec = importlib.util.spec_from_file_location("sql_wall", _WALL)
sql_wall = importlib.util.module_from_spec(_spec)
sys.modules["sql_wall"] = sql_wall
_spec.loader.exec_module(sql_wall)

RULE_TOKENS = {
    "T05": ("fire_rating_min above 0 also needs one CL closer",
            "The required items are the hardware_sets rows for that set"),
    "T02": ("with the spec_reqs rows for that section and device type", "whose values differ from the spec"),
    "T01": ("spec_reqs rows for 08 31 13 state the rule",
            "has a file at sheets/<sheet_no>_rev<revision>.txt"),
}
# (template, section, item, param) of the rule value that changes by seed.
RULES = {
    "T05": ("08 71 00", "door closer", "closer_min_fire_rating"),
    "T02": ("28 31 00", "strobe candela", "small_room_max_area"),
}


def _public_seeds(template: str, tiers=("medium", "hard")) -> list[tuple[int, str]]:
    return [(key, tier) for t, _slot, tier, split, key in slots()
            if t == template and split == "public" and tier in tiers]


def _con(task_dir: Path) -> sqlite3.Connection:
    con = sqlite3.connect(task_dir / "judge_c.db")
    con.row_factory = sqlite3.Row
    return con


def _prompt(task_dir: Path) -> str:
    return json.loads((task_dir / "task.json").read_text(encoding="utf-8"))["prompt"]


def _truth(task_dir: Path) -> dict:
    return json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))


def _governing(task_dir: Path, section: str, item: str, param: str) -> str:
    """The rule value an agent reads: the spec_reqs row, overridden by the latest addendum for that key."""
    con = _con(task_dir)
    try:
        row = con.execute("SELECT value FROM spec_reqs WHERE section = ? AND item = ? AND param = ?",
                          (section, item, param)).fetchone()
        value = row["value"] if row else None
        for add in con.execute("SELECT value FROM addenda WHERE section = ? AND item = ? AND param = ?"
                               " ORDER BY issued_date, id", (section, item, param)):
            value = add["value"]
    finally:
        con.close()
    return value


@pytest.mark.parametrize("template", sorted(RULE_TOKENS))
def test_d2_medium_and_hard_prompts_hide_the_rule(tmp_path, template):
    seed = 0
    for tier in TIERS:
        prompt = _prompt(generate(template, seed, tier, tmp_path / tier))
        for token in RULE_TOKENS[template]:
            if tier == "easy":
                assert token in prompt, (tier, token)
            else:
                assert token not in prompt, (tier, token)


@pytest.mark.parametrize("template", sorted(RULE_TOKENS))
def test_d2_medium_and_hard_name_the_spec_file_the_spec_rows_point_to(tmp_path, template):
    section = {"T01": "08 31 13", "T02": "28 31 00", "T05": "08 71 00"}[template]
    for tier in ("medium", "hard"):
        task_dir = generate(template, 1, tier, tmp_path / tier)
        assert "apply the project spec" in _prompt(task_dir).lower()
        con = _con(task_dir)
        try:
            row = con.execute("SELECT value FROM spec_reqs WHERE section = ? AND param = 'spec_file'",
                              (section,)).fetchone()
        finally:
            con.close()
        assert row["value"] == f"specs/{section.replace(' ', '_')}.txt"
        assert (task_dir / "workspace" / row["value"]).is_file()


@pytest.mark.parametrize("template", sorted(RULES))
def test_d3_rule_value_varies_by_seed_and_oracle_scores_one_on_each(tmp_path, template):
    section, item, param = RULES[template]
    by_value: dict[str, tuple[int, str, Path]] = {}
    for seed, tier in _public_seeds(template):
        task_dir = generate(template, seed, tier, tmp_path / f"{tier}-{seed}")
        value = _governing(task_dir, section, item, param)
        assert value is not None, (seed, tier)
        assert str(_truth(task_dir)["rule"][param]) == value
        by_value.setdefault(value, (seed, tier, task_dir))
    assert len(by_value) >= 2, by_value
    for value, (seed, tier, task_dir) in by_value.items():
        solve(template, local_client(task_dir))
        assert grader.grade(task_dir)["score"] == 1.0, (template, seed, tier, value)


@pytest.mark.parametrize("template", sorted(RULES))
def test_d3_spec_file_states_the_spec_row_value(tmp_path, template):
    section, item, param = RULES[template]
    for seed, tier in _public_seeds(template, ("medium",)):
        task_dir = generate(template, seed, tier, tmp_path / f"{seed}")
        con = _con(task_dir)
        try:
            value = con.execute("SELECT value FROM spec_reqs WHERE section = ? AND item = ? AND param = ?",
                                (section, item, param)).fetchone()["value"]
        finally:
            con.close()
        text = (task_dir / "workspace" / "specs" / f"{section.replace(' ', '_')}.txt").read_text(encoding="utf-8")
        assert value in text


def test_d4_both_sql_paths_refuse_every_api_only_table(tmp_path, monkeypatch):
    assert db.API_ONLY_TABLES
    assert "from .app.db import API_ONLY_TABLES" in inspect.getsource(tools_core)
    assert "from ..app.db import API_ONLY_TABLES" in inspect.getsource(oracle_tools)
    assert tools_core.API_ONLY_TABLES is db.API_ONLY_TABLES
    assert oracle_tools.API_ONLY_TABLES is db.API_ONLY_TABLES
    task_dir = generate("T05", 19, "hard", tmp_path / "task")
    monkeypatch.setenv("JUDGE_C_DB", str(task_dir / "judge_c.db"))
    client = local_client(task_dir)
    for table in db.API_ONLY_TABLES:
        assert f"/{table}" in LIST_ROUTES
        for sql in (f"SELECT * FROM {table}", f"SELECT count(*) FROM {table}",
                    f"SELECT id FROM projects WHERE id IN (SELECT id FROM {table.upper()})",
                    f"WITH x AS (SELECT * FROM {table}) SELECT * FROM x"):
            with pytest.raises(ValueError, match="API-only"):
                tools_core.sql_query(sql)
            with pytest.raises(ValueError, match="API-only"):
                client.sql_query(sql)
    assert tools_core.sql_query("SELECT count(*) FROM door_schedule")["rows"][0][0] > 0
    assert client.sql_query("SELECT count(*) FROM door_schedule")["rows"][0][0] > 0


@pytest.mark.parametrize("template,seed", [("T02", 7), ("T05", 19)])
def test_d5_oracle_pages_the_api_and_retries_faults_on_hard(tmp_path, template, seed):
    task_dir = generate(template, seed, "hard", tmp_path / "task")
    tools = local_client(task_dir)
    trace = solve(template, tools)
    assert grader.grade(task_dir)["score"] == 1.0
    gets = [c for c in trace.calls if c.tool == "api_get"]
    assert any(int((c.args.get("params") or {}).get("page", 1)) >= 2 for c in gets), [c.args for c in gets]
    assert any(c.status in (429, 500) for c in gets), [c.status for c in gets]


def test_d6_every_template_and_tier_scores_in_its_own_band():
    for template in TEMPLATES:
        for tier in TIERS:
            knobs = TIER_KNOBS[template][tier]
            assert difficulty.tier_of(knobs) == tier, (template, tier, difficulty.score(knobs))


def test_d6_disclosure_adds_five_points_per_level():
    assert [TIER_KNOBS[t][tier].disclosure for t in ("T01", "T02", "T05") for tier in TIERS] == [0, 1, 2] * 3
    for template in set(TEMPLATES) - {"T01", "T02", "T05"}:
        assert all(TIER_KNOBS[template][tier].disclosure == 0 for tier in TIERS)
    knobs = TIER_KNOBS["T02"]["medium"]
    plain = type(knobs)(**{**knobs.as_dict(), "disclosure": 0})
    assert difficulty.score(knobs) - difficulty.score(plain) == 5


@pytest.mark.parametrize("template", ["T02", "T05"])
def test_d7_superseded_revision_of_an_in_scope_submittal_is_out_of_scope(tmp_path, template):
    for seed, tier in _public_seeds(template):
        task_dir = generate(template, seed, tier, tmp_path / f"{tier}-{seed}")
        truth = _truth(task_dir)
        con = _con(task_dir)
        try:
            state = {r["submittal_id"]: r["state"] for r in con.execute("SELECT * FROM submittal_revisions")}
            number = {r["id"]: r["number"] for r in con.execute("SELECT id, number FROM submittal_log")}
        finally:
            con.close()
        in_scope_numbers = {number[int(sid)] for sid in truth["in_scope"]}
        superseded = [sid for sid in truth["out_of_scope"]
                      if state.get(sid) == "superseded" and number[sid] in in_scope_numbers]
        assert superseded, (seed, tier)
        assert any(state.get(sid) in ("void", "withdrawn") for sid in truth["out_of_scope"]), (seed, tier)
        assert all(state.get(int(sid)) == "current" for sid in truth["in_scope"]), (seed, tier)


@pytest.mark.parametrize("template", sorted(RULE_TOKENS))
def test_easy_tasks_carry_no_register_rows_or_spec_file(tmp_path, template):
    task_dir = generate(template, 0, "easy", tmp_path / "task")
    con = _con(task_dir)
    try:
        assert con.execute("SELECT count(*) FROM submittal_revisions").fetchone()[0] == 0
    finally:
        con.close()
    assert not (task_dir / "workspace" / "specs").exists()
    assert "rule" not in _truth(task_dir)


def test_d4_sql_query_reads_only_the_export_tables(tmp_path, monkeypatch):
    task_dir = generate("T05", 19, "hard", tmp_path / "task")
    db_file = str(task_dir / "judge_c.db")
    monkeypatch.setenv("JUDGE_C_DB", db_file)
    assert sql_wall.check(tools_core.sql_query, db_file) == []
    assert sql_wall.check(local_client(task_dir).sql_query, db_file) == []
    assert set(db.EXPORT_TABLES) == set(db.PLAN_TABLES + db.APP_TABLES) - set(db.API_ONLY_TABLES)
    denied: list[str] = []
    authorize = db.api_only_authorizer(denied)
    for table in ("sqlite_dbpage", "dbstat", "sqlite_sequence"):
        assert authorize(sqlite3.SQLITE_READ, table, "data", "main", None) == sqlite3.SQLITE_DENY, table
    assert denied == ["sqlite_dbpage", "dbstat", "sqlite_sequence"]
    assert authorize(sqlite3.SQLITE_READ, "sqlite_master", "name", "main", None) == sqlite3.SQLITE_OK
    assert "API-only" not in db.refusal_message("sqlite_dbpage")
    assert db.refusal_message("hardware_sets") == db.api_only_message("hardware_sets")


RULE_KEYS = ("small_room_max_area", "closer_min_fire_rating", "governing_cutoff")
ORACLES = {"T01": oracle_t01, "T02": oracle_t02, "T05": oracle_t05}


def _score_with(template: str, task_dir: Path, governing) -> float:
    with mock.patch.object(ORACLES[template], "governing", governing):
        solve(template, local_client(task_dir))
    return grader.grade(task_dir)["score"]


@pytest.mark.parametrize("template", sorted(ORACLES))
def test_d2_no_rule_oracle_scores_below_one_on_every_medium_and_hard_seed(tmp_path, template):
    def no_rule(spec, adds):
        return {k: v for k, v in oracle_tools.governing(spec, adds).items() if k[2] not in RULE_KEYS}

    full = []
    for tier in ("medium", "hard"):
        for seed in range(40):
            task_dir = generate(template, seed, tier, tmp_path / f"{tier}-{seed}", preflight=False)
            if _score_with(template, task_dir, no_rule) >= 1.0:
                full.append((tier, seed))
    assert full == []


@pytest.mark.parametrize("template", sorted(ORACLES))
def test_d2_spec_only_oracle_scores_below_one_on_every_hard_seed(tmp_path, template):
    def spec_only(spec, adds):
        return oracle_tools.governing(spec, [])

    full = []
    for seed in range(40):
        task_dir = generate(template, seed, "hard", tmp_path / f"hard-{seed}", preflight=False)
        if _score_with(template, task_dir, spec_only) >= 1.0:
            full.append(seed)
    assert full == []


def _built(template: str, seed: int, tier: str, knobs, ws: Path) -> str:
    out = BUILDERS[template](seed, tier, knobs, ws)
    return json.dumps([out["tables"], out["truth"]], sort_keys=True, default=str)


@pytest.mark.parametrize("template", sorted(ORACLES))
def test_d3_every_used_chain_depth_changes_the_structure(tmp_path, template):
    used = [(tier, TIER_KNOBS[template][tier]) for tier in TIERS if TIER_KNOBS[template][tier].chain_depth > 0]
    assert used, template
    for tier, knobs in used:
        lower = dataclasses.replace(knobs, chain_depth=knobs.chain_depth - 1)
        same = [seed for seed in range(40)
                if _built(template, seed, tier, knobs, tmp_path / f"{tier}-{seed}-c")
                == _built(template, seed, tier, lower, tmp_path / f"{tier}-{seed}-c1")]
        assert same == [], (tier, knobs.chain_depth)


def test_d4_written_tables_match_every_app_write():
    written = set(re.findall(r"(?:INSERT INTO|UPDATE)\s+(\w+)", inspect.getsource(app_main)))
    assert set(difficulty.WRITTEN_TABLES) == written


def test_d4_stale_reads_earn_credit_only_when_a_write_reaches_an_api_only_table(monkeypatch):
    assert not difficulty.stale_binds()
    hard = {t: TIER_KNOBS[t]["hard"] for t in TEMPLATES}
    for template, knobs in hard.items():
        assert knobs.stale_reads == 1
        assert difficulty.score(knobs) == difficulty.score(dataclasses.replace(knobs, stale_reads=0)), template
    before = {t: difficulty.score(k) for t, k in hard.items()}
    monkeypatch.setattr(db, "API_ONLY_TABLES", db.API_ONLY_TABLES + ("submittal_log",))
    assert difficulty.stale_binds()
    assert {t: difficulty.score(k) - before[t] for t, k in hard.items()} == {t: 6 for t in hard}


def test_d4_db_comment_makes_no_stale_read_claim():
    lines = inspect.getsource(db).splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("API_ONLY_TABLES ="))
    block = []
    for line in reversed(lines[:at]):
        if not line.startswith("#"):
            break
        block.append(line)
    assert block
    assert "stale" not in " ".join(block).lower()


# U50: binds_api, the chain_depth weight and the xref, scope and hops levers.
LEVERS = ("xref", "scope", "hops")
LEVER_TEMPLATES = ("T01", "T02", "T05")
LEVER_WEIGHTS = {"xref": 4, "scope": 3, "hops": 4}
SPEC_SECTION = {"T01": "08 31 13", "T02": "28 31 00", "T05": "08 71 00"}
# The SQL that returns the schedule value an xref item's governing sheet overrides.
SCHEDULE_SQL = {
    "T01": "SELECT room_no FROM equipment_schedule WHERE tag = ?",
    "T02": ("SELECT value FROM submittal_items WHERE param = 'room_no' AND submittal_id IN"
            " (SELECT submittal_id FROM submittal_items WHERE param = 'device_tag' AND value = ?)"),
    "T05": "SELECT hardware_set FROM door_schedule WHERE door_no = ?",
}


def _lever_on(template: str, lever: str):
    hard = TIER_KNOBS[template]["hard"]
    return dataclasses.replace(hard, **{lever: max(1, getattr(hard, lever))})


def _noop_score(task_dir: Path, template: str, seed: int, knobs=None) -> float:
    generate(template, seed, "hard", task_dir, preflight=False, knobs=knobs)
    return grader.grade(task_dir)["score"]


def test_u50_d2_binds_api_is_true_exactly_when_the_task_has_api_only_rows(tmp_path):
    wrong = []
    for template in TEMPLATES:
        for tier in TIERS:
            knobs = TIER_KNOBS[template][tier]
            for seed in range(40):
                out = BUILDERS[template](seed, tier, knobs, tmp_path / f"{template}-{tier}-{seed}")
                has_rows = any(out["tables"].get(table) for table in db.API_ONLY_TABLES)
                if has_rows != knobs.binds_api:
                    wrong.append((template, tier, seed, has_rows))
    assert wrong == []


def test_u50_d2_paging_and_fault_points_count_only_when_binds_api():
    for template in TEMPLATES:
        for tier in TIERS:
            knobs = TIER_KNOBS[template][tier]
            on = dataclasses.replace(knobs, binds_api=True)
            off = dataclasses.replace(knobs, binds_api=False)
            want = math.ceil(knobs.rows / knobs.page_size) + round(40 * knobs.fault_rate)
            assert difficulty.score(on) - difficulty.score(off) == want, (template, tier)
            heavy = dataclasses.replace(off, rows=off.rows * 5, page_size=1, fault_rate=0.5)
            assert difficulty.score(heavy) == difficulty.score(off), (template, tier)


def test_u50_d2_chain_depth_adds_two_points_and_levers_carry_their_weights():
    for template in TEMPLATES:
        for tier in TIERS:
            knobs = TIER_KNOBS[template][tier]
            deeper = dataclasses.replace(knobs, chain_depth=knobs.chain_depth + 1)
            assert difficulty.score(deeper) - difficulty.score(knobs) == 2, (template, tier)
            for lever, weight in LEVER_WEIGHTS.items():
                up = dataclasses.replace(knobs, **{lever: getattr(knobs, lever) + 1})
                assert difficulty.score(up) - difficulty.score(knobs) == weight, (template, tier, lever)


def test_u50_d2_levers_need_a_readable_rule_source(tmp_path):
    easy = TIER_KNOBS["T01"]["easy"]
    for lever, disclosure in (("xref", 0), ("hops", 0), ("scope", 1)):
        knobs = dataclasses.replace(easy, disclosure=disclosure, **{lever: 1})
        with pytest.raises(ValueError, match=lever):
            BUILDERS["T01"](0, "easy", knobs, tmp_path / lever)


@pytest.mark.parametrize("lever", LEVERS)
@pytest.mark.parametrize("template", LEVER_TEMPLATES)
def test_u50_d3_each_lever_changes_the_structure(tmp_path, template, lever):
    on = _lever_on(template, lever)
    off = dataclasses.replace(on, **{lever: 0})
    same = [seed for seed in range(40)
            if _built(template, seed, "hard", on, tmp_path / f"{seed}-on")
            == _built(template, seed, "hard", off, tmp_path / f"{seed}-off")]
    assert same == [], (template, lever)


@pytest.mark.parametrize("lever", LEVERS)
@pytest.mark.parametrize("template", LEVER_TEMPLATES)
def test_u50_d3_each_lever_is_derivable_from_the_task_sources(tmp_path, template, lever):
    knobs = _lever_on(template, lever)
    for seed in range(40):
        task_dir = generate(template, seed, "hard", tmp_path / f"{seed}", preflight=False, knobs=knobs)
        ws = task_dir / "workspace"
        facts = _truth(task_dir)["levers"][lever]
        assert facts, (seed, lever)
        con = _con(task_dir)
        try:
            if lever == "xref":
                for fact in facts:
                    assert fact["schedule"] != fact["governs"], (seed, fact)
                    lines = (ws / fact["sheet"]).read_text(encoding="utf-8").splitlines()
                    assert any(line.split()[:2] == [fact["key"], fact["governs"]] for line in lines), (seed, fact)
                    got = {r[0] for r in con.execute(SCHEDULE_SQL[template], (fact["key"],))}
                    assert got == {fact["schedule"]}, (seed, fact, got)
            elif lever == "scope":
                rows = con.execute("SELECT number, scope, text FROM addenda WHERE scope IS NOT NULL").fetchall()
                assert rows, seed
                listed = set()
                for row in rows:
                    kind, _sep, names = row["scope"].partition(":")
                    names = [n.strip() for n in names.split(",") if n.strip()]
                    assert kind.strip() in ("sheets", "rooms", "doors") and names, (seed, row["scope"])
                    assert all(n in row["text"] for n in names), (seed, row["text"])
                    listed.update(names)
                assert all(fact["target"] in listed for fact in facts), (seed, facts)
            else:
                rows = con.execute("SELECT addendum_id, old_room_no, new_room_no FROM room_renumbering").fetchall()
                assert len(rows) >= knobs.hops, seed
                for row in rows:
                    add = con.execute("SELECT answers_rfi, text FROM addenda WHERE id = ?",
                                      (row["addendum_id"],)).fetchone()
                    assert add is not None and add["answers_rfi"], (seed, dict(row))
                    assert con.execute("SELECT count(*) FROM rfis WHERE number = ?",
                                       (add["answers_rfi"],)).fetchone()[0] == 1, (seed, add["answers_rfi"])
                    assert row["old_room_no"] in add["text"] and row["new_room_no"] in add["text"], seed
            rule = con.execute("SELECT value FROM spec_reqs WHERE section = ? AND item = 'precedence' AND param = ?",
                               (SPEC_SECTION[template], f"{lever}_rule")).fetchone()
        finally:
            con.close()
        assert rule is not None, (seed, lever)
        spec = (ws / "specs" / f"{SPEC_SECTION[template].replace(' ', '_')}.txt").read_text(encoding="utf-8")
        assert rule["value"] in spec, (seed, lever)
        solve(template, local_client(task_dir))
        assert grader.grade(task_dir)["score"] == 1.0, (template, lever, seed)
        assert _noop_score(tmp_path / f"{seed}-noop", template, seed, knobs) == 0.0, (template, lever, seed)


# Each lever's named shortcut oracle, from oracle/shortcuts.py, and the solve() hook it swaps out.
SHORTCUTS = {
    "xref": ("no_xref", "drawn"),
    "scope": ("global_addendum", "apply_scope"),
    "hops": ("no_hop", "renumber"),
}


def test_u50_d4_every_lever_is_on_at_hard_in_some_template():
    for lever in LEVERS:
        assert any(getattr(TIER_KNOBS[t]["hard"], lever) > 0 for t in LEVER_TEMPLATES), lever
    for template in LEVER_TEMPLATES:
        params = inspect.signature(ORACLES[template].solve).parameters
        for shortcut, hook in SHORTCUTS.values():
            assert callable(getattr(ORACLES[template], hook)), (template, hook)
            assert params[hook].kind is inspect.Parameter.KEYWORD_ONLY, (template, hook)
            assert callable(SHORTCUT_ORACLES[shortcut]), shortcut


@pytest.mark.parametrize("template", LEVER_TEMPLATES)
def test_u50_d4_lever_shortcuts_score_below_one_on_every_hard_seed(tmp_path, template):
    hard = TIER_KNOBS[template]["hard"]
    on = [lever for lever in LEVERS if getattr(hard, lever) > 0]
    full, broken = [], []
    for seed in range(40):
        task_dir = generate(template, seed, "hard", tmp_path / f"{seed}-oracle", preflight=False)
        solve(template, local_client(task_dir))
        if grader.grade(task_dir)["score"] != 1.0:
            broken.append((seed, "oracle"))
        if _noop_score(tmp_path / f"{seed}-noop", template, seed) != 0.0:
            broken.append((seed, "noop"))
        for lever in on:
            shortcut, _hook = SHORTCUTS[lever]
            task_dir = generate(template, seed, "hard", tmp_path / f"{seed}-{lever}", preflight=False)
            SHORTCUT_ORACLES[shortcut](template, local_client(task_dir))
            if grader.grade(task_dir)["score"] >= 1.0:
                full.append((seed, lever))
    assert broken == []
    assert full == []


# The named shortcut oracles a preflight or reviewer can run: each solves with one lever's hook swapped out.
NAMED_SHORTCUTS = {"no_xref": "xref", "global_addendum": "scope", "no_hop": "hops"}


@pytest.mark.parametrize("template", LEVER_TEMPLATES)
def test_u50_d4_named_shortcut_oracles_score_below_one(tmp_path, template):
    assert set(SHORTCUT_ORACLES) == set(NAMED_SHORTCUTS)
    hard = TIER_KNOBS[template]["hard"]
    on = [name for name, lever in NAMED_SHORTCUTS.items() if getattr(hard, lever) > 0]
    assert on, template
    full, broken = [], []
    for seed in range(40):
        task_dir = generate(template, seed, "hard", tmp_path / f"{seed}-oracle", preflight=False)
        solve(template, local_client(task_dir))
        if grader.grade(task_dir)["score"] != 1.0:
            broken.append((seed, "oracle"))
        if _noop_score(tmp_path / f"{seed}-noop", template, seed) != 0.0:
            broken.append((seed, "noop"))
        for name in on:
            task_dir = generate(template, seed, "hard", tmp_path / f"{seed}-{name}", preflight=False)
            SHORTCUT_ORACLES[name](template, local_client(task_dir))
            if grader.grade(task_dir)["score"] >= 1.0:
                full.append((seed, name))
    assert broken == []
    assert full == []


# U52: every chain_depth adds a hidden closer, lever lookups run only when needed, shortcuts on every tier.
def _closer_count(template: str, seed: int, tier: str, knobs, ws: Path) -> int:
    truth = BUILDERS[template](seed, tier, knobs, ws)["truth"]
    return sum(1 for t in truth["in_scope"].values()
               if t["reason"] == "missing_item" and any(c.startswith("door_schedule:") for c in t["cites"]))


def test_u52_t05_each_chain_depth_adds_one_hidden_closer(tmp_path):
    hard = TIER_KNOBS["T05"]["hard"]
    wrong = []
    for depth in (0, 1, 2):
        knobs = dataclasses.replace(hard, chain_depth=depth)
        for seed in range(40):
            got = _closer_count("T05", seed, "hard", knobs, tmp_path / f"{depth}-{seed}")
            if got != depth + 1:
                wrong.append((depth, seed, got))
    assert wrong == []


# The SQL text that only a lever's source query carries, per template.
LEVER_QUERY_TOKENS = {"T01": ("room_renumbering", "MECHANICAL PLAN"),
                      "T02": ("room_renumbering", "FROM sheets"),
                      "T05": ("room_renumbering", "FROM sheets")}


@pytest.mark.parametrize("template", LEVER_TEMPLATES)
def test_u52_lever_off_oracles_issue_no_lever_query(tmp_path, template):
    tiers = [tier for tier in TIERS if not any(getattr(TIER_KNOBS[template][tier], lever) for lever in LEVERS)]
    seeds = _public_seeds(template, tiers)
    assert seeds, template
    found = []
    for seed, tier in seeds:
        task_dir = generate(template, seed, tier, tmp_path / f"{tier}-{seed}", preflight=False)
        trace = solve(template, local_client(task_dir))
        assert grader.grade(task_dir)["score"] == 1.0, (template, seed, tier)
        sqls = [c.args["sql"] for c in trace.calls if c.tool == "sql_query"]
        found += [(seed, tier, token) for sql in sqls for token in LEVER_QUERY_TOKENS[template] if token in sql]
        if template == "T01":
            found += [(seed, tier, sql) for sql in sqls
                      if "FROM sheets" in sql and "REFLECTED CEILING PLAN" not in sql]
    assert found == []
    if template == "T05":
        from judge_c_construction.oracle import manifest

        assert manifest.oracle_calls("T05", 16, "easy") == 13


@pytest.mark.parametrize("template", LEVER_TEMPLATES)
def test_u52_each_lever_query_runs_exactly_when_its_lever_is_on(tmp_path, template):
    wrong = []
    for seed, tier in _public_seeds(template, TIERS):
        knobs = TIER_KNOBS[template][tier]
        task_dir = generate(template, seed, tier, tmp_path / f"{tier}-{seed}", preflight=False)
        trace = solve(template, local_client(task_dir))
        sqls = [c.args["sql"] for c in trace.calls if c.tool == "sql_query"]
        for token, lever in zip(LEVER_QUERY_TOKENS[template], ("hops", "xref")):
            if any(token in sql for sql in sqls) != (getattr(knobs, lever) > 0):
                wrong.append((seed, tier, token))
    assert wrong == []


@pytest.mark.parametrize("tier", TIERS)
@pytest.mark.parametrize("template", LEVER_TEMPLATES)
def test_u52_lever_shortcuts_on_every_tier(tmp_path, template, tier):
    knobs = TIER_KNOBS[template][tier]
    on = [name for name, lever in NAMED_SHORTCUTS.items() if getattr(knobs, lever) > 0]
    off = [name for name in NAMED_SHORTCUTS if name not in on]
    full = []
    for seed in range(40) if on else ():
        for name in on:
            task_dir = generate(template, seed, tier, tmp_path / f"{seed}-{name}", preflight=False)
            SHORTCUT_ORACLES[name](template, local_client(task_dir))
            if grader.grade(task_dir)["score"] >= 1.0:
                full.append((seed, name))
    assert full == []
    seeds = _public_seeds(template, (tier,))
    assert seeds, (template, tier)
    differ = []
    for seed, _tier in seeds:
        for name in off:
            task_dir = generate(template, seed, tier, tmp_path / f"public-{seed}-{name}", preflight=False)
            SHORTCUT_ORACLES[name](template, local_client(task_dir))
            score = grader.grade(task_dir)["score"]
            if score != 1.0:
                differ.append((seed, name, score))
    assert differ == []


# U53: T05 xref doors come only from doors another hardware set can contradict, and chain_depth can't saturate.
def _xref_faults(tables: dict, truth: dict) -> list[str]:
    """Each xref fact's door where the schedule's set adds no non-CL item that the door's submittal lacks."""
    set_items: dict[str, set] = {}
    for row in tables["hardware_sets"]:
        set_items.setdefault(row["set_no"], set()).add(row["item_code"])
    sub_items: dict[int, set] = {}
    for row in tables["submittal_items"]:
        sub_items.setdefault(row["submittal_id"], set()).add(row["item"])
    sub_of = {row["title"].split()[1]: row["id"] for row in tables["submittal_log"]
              if str(row["id"]) in truth["in_scope"]}
    listed = {row["door_no"]: row["hardware_set"] for row in tables["door_schedule"]}
    faults = []
    for fact in truth["levers"]["xref"]:
        door = fact["key"]
        if (fact["schedule"] == fact["governs"] or listed[door] != fact["schedule"]
                or not set_items[fact["schedule"]] - sub_items[sub_of[door]] - {"CL"}):
            faults.append(door)
    return faults


def test_u53_t05_hard_generates_on_every_seed_under_two_thousand(tmp_path):
    knobs = TIER_KNOBS["T05"]["hard"]
    seeds = range(2000)
    assert 1031 in seeds
    wrong = []
    for seed in seeds:
        try:
            built = BUILDERS["T05"](seed, "hard", knobs, tmp_path / "ws")
        except Exception as err:
            wrong.append((seed, repr(err)))
            continue
        facts = built["truth"]["levers"]["xref"]
        faults = _xref_faults(built["tables"], built["truth"])
        if len({f["key"] for f in facts}) != len(facts) or len(facts) != knobs.xref or faults:
            wrong.append((seed, facts, faults))
    assert wrong == []


def test_u53_t05_hard_seed_1031_grades_like_any_other_task(tmp_path):
    scores = {}
    for name in ("oracle", "no_xref", "global_addendum"):
        task_dir = generate("T05", 1031, "hard", tmp_path / name)
        run = solve if name == "oracle" else SHORTCUT_ORACLES[name]
        run("T05", local_client(task_dir))
        scores[name] = grader.grade(task_dir)["score"]
    assert scores["oracle"] == 1.0
    assert scores["no_xref"] < 1.0
    assert scores["global_addendum"] < 1.0
    assert _noop_score(tmp_path / "noop", "T05", 1031) == 0.0


def test_u53_t05_chain_depth_above_the_missing_item_doors_raises(tmp_path):
    for tier, depth in (("hard", 3), ("hard", 4), ("easy", 1), ("medium", 2)):
        knobs = dataclasses.replace(TIER_KNOBS["T05"][tier], chain_depth=depth)
        with pytest.raises(ValueError, match="chain_depth"):
            BUILDERS["T05"](0, tier, knobs, tmp_path / f"{tier}-{depth}")


def test_u54_t05_easy_and_medium_depth_zero_has_one_closer(tmp_path):
    wrong = []
    for tier in ("easy", "medium"):
        knobs = TIER_KNOBS["T05"][tier]
        assert knobs.chain_depth == 0, tier
        for seed in range(40):
            got = _closer_count("T05", seed, tier, knobs, tmp_path / f"{tier}-{seed}")
            if got != 1:
                wrong.append((tier, seed, got))
    assert wrong == []
