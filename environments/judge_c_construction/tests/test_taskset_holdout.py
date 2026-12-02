"""C2 Unit 3: JudgeCTasksetConfig.holdout_manifest swaps the 40 public tasks for the 10 holdout tasks.

The default load() must keep the 40 public ids and their v1 prompts, which the test proves through the task.json
hashes in tests/data/v1-public-sha256.json. A holdout load reads its seeds only from the manifest file, through
the same parser as sandbox.resolve_task. The holdout tests stub task_dir with fake seeds, so they never read a
real holdout seed and never run the generator.
"""

import hashlib
import json
import re
from pathlib import Path

import pytest

from judge_c_construction import sandbox, taskset
from judge_c_construction.oracle.manifest import slots

LOCK = json.loads((Path(__file__).with_name("data") / "v1-public-sha256.json").read_text(encoding="utf-8"))
PUBLIC_IDS = [f"{t}-{slot}" for t, slot, _tier, split, _key in slots() if split == "public"]
HOLDOUT = [(f"{t}-{slot}", t, tier) for t, slot, tier, split, _key in slots() if split == "holdout"]
FAKE_SEED = {tid: 7000 + i for i, (tid, _t, _tier) in enumerate(HOLDOUT)}


def write_manifest(path: Path, rows) -> Path:
    path.write_text("task_id,template,split,seed,tier\n" + "".join(f"{r}\n" for r in rows), encoding="utf-8")
    return path


def good_rows():
    return [f"{tid},{t},holdout,{FAKE_SEED[tid]},{tier}" for tid, t, tier in HOLDOUT]


@pytest.fixture
def fake_task_dir(tmp_path, monkeypatch):
    calls = []

    def task_dir(template, seed, tier):
        calls.append((template, seed, tier))
        d = tmp_path / "gen" / f"{template}-{tier}-{seed}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "task.json").write_text(json.dumps({"prompt": f"Solve the {template} {tier} task."}), encoding="utf-8")
        return d

    monkeypatch.setattr(taskset, "task_dir", task_dir)
    return calls


def test_config_class_defaults_to_no_holdout_manifest():
    cfg = taskset.JudgeCTasksetConfig()
    assert cfg.holdout_manifest is None
    assert taskset.JudgeCTaskset(cfg).config.holdout_manifest is None


def test_default_load_is_the_40_public_ids_with_v1_prompts():
    tasks = list(taskset.JudgeCTaskset(taskset.JudgeCTasksetConfig()).load())
    assert [t.data.id for t in tasks] == PUBLIC_IDS
    for t in tasks:
        raw = (taskset.task_dir(t.data.template, t.data.seed, t.data.tier) / "task.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == LOCK["tasks"][t.data.id]["files"]["task.json"], t.data.id
        assert t.data.prompt == json.loads(raw)["prompt"] and t.data.prompt.strip()


def test_holdout_manifest_loads_only_the_10_holdout_ids(tmp_path, fake_task_dir):
    manifest = write_manifest(tmp_path / "holdout.csv", good_rows())
    tasks = list(taskset.JudgeCTaskset(taskset.JudgeCTasksetConfig(holdout_manifest=manifest)).load())
    assert [t.data.id for t in tasks] == [tid for tid, _t, _tier in HOLDOUT]
    assert len(tasks) == 10 and not set(t.data.id for t in tasks) & set(PUBLIC_IDS)
    assert fake_task_dir == [(t, FAKE_SEED[tid], tier) for tid, t, tier in HOLDOUT]
    for t in tasks:
        assert t.data.prompt == f"Solve the {t.data.template} {t.data.tier} task."


def test_no_task_name_carries_its_seed(tmp_path, fake_task_dir):
    manifest = write_manifest(tmp_path / "holdout.csv", good_rows())
    held = list(taskset.JudgeCTaskset(taskset.JudgeCTasksetConfig(holdout_manifest=manifest)).load())
    public = list(taskset.JudgeCTaskset(taskset.JudgeCTasksetConfig()).load())
    assert len(held) == 10 and len(public) == 40
    for t in held + public:
        assert "seed" not in t.data.name.lower(), t.data.name
        assert not re.search(rf"\b{t.data.seed}\b", t.data.name), t.data.name
        assert t.data.name == f"{t.data.id} {t.data.tier}"


@pytest.mark.parametrize(
    "mutate,match",
    [
        (lambda rows: rows[1:], "no row for"),
        (lambda rows: [rows[0].replace(",holdout,", ",public,")] + rows[1:], "no row for"),
        (lambda rows: [rows[0].replace(f",{HOLDOUT[0][1]},", ",T09,", 1)] + rows[1:], "names"),
        (lambda rows: [rows[0].replace(f",{HOLDOUT[0][2]}", ",nope")] + rows[1:], "names"),
        (lambda rows: [rows[0].replace(f",{FAKE_SEED[HOLDOUT[0][0]]},", ",x1,")] + rows[1:], "invalid literal"),
    ],
    ids=["missing-row", "public-split", "wrong-template", "wrong-tier", "bad-seed"],
)
def test_a_bad_holdout_manifest_raises(tmp_path, fake_task_dir, mutate, match):
    manifest = write_manifest(tmp_path / "holdout.csv", mutate(good_rows()))
    with pytest.raises(ValueError, match=match):
        list(taskset.JudgeCTaskset(taskset.JudgeCTasksetConfig(holdout_manifest=manifest)).load())
    assert fake_task_dir == [], "load() must check every holdout row before it generates any task"


def test_an_absent_holdout_manifest_raises(tmp_path, fake_task_dir):
    with pytest.raises(OSError):
        list(taskset.JudgeCTaskset(taskset.JudgeCTasksetConfig(holdout_manifest=tmp_path / "absent.csv")).load())
    assert fake_task_dir == []


def test_holdout_rows_is_the_parser_resolve_task_uses(tmp_path):
    manifest = write_manifest(tmp_path / "holdout.csv", good_rows())
    rows = sandbox.holdout_rows(manifest)
    tid, t, tier = HOLDOUT[0]
    assert rows[tid] == (t, FAKE_SEED[tid], tier)
    assert sandbox.resolve_task(tid, manifest) == rows[tid]
