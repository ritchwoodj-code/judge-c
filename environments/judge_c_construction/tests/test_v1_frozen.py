"""The v1 freeze lock: all 40 public v1 tasks regenerate byte for byte, and shortcut-scores.csv re-renders.

Each public task is generated fresh and every file it writes is hashed. judge_c.db hashes as its SQL dump
(Connection.iterdump), so the lock covers every row and the schema without depending on SQLite page layout.
The other files hash as raw bytes. tests/data/v1-public-sha256.json holds the expected hashes.

shortcut-scores.csv must stay byte-identical: its sha256 is locked, and judgec_preflight's shortcut_csv must
render the committed results.json to the same bytes. The preflight suite re-runs every check on the 40 public
tasks against results.json, so together the two prove a fresh preflight report writes the same CSV. The render
test skips where judgec_preflight is absent, as in the public repo; the 40-task byte lock never skips.

Write the lock data only on purpose, from the v1 commit: python tests/test_v1_frozen.py --write
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

import pytest

from judge_c_construction.generator import generate
from judge_c_construction.generator.replacements import replaced
from judge_c_construction.oracle.manifest import slots

DATA = Path(__file__).with_name("data") / "v1-public-sha256.json"
REPO = Path(__file__).resolve().parents[3]
SHORTCUT_CSV = REPO / "evals" / "preflight" / "shortcut-scores.csv"
RESULTS_JSON = REPO / "evals" / "preflight" / "results.json"
PUBLIC = [(f"{t}-{slot}", t, replaced(t, tier, key), tier) for t, slot, tier, split, key in slots() if split == "public"]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _db_dump(path: Path) -> bytes:
    con = sqlite3.connect(path)
    try:
        return "\n".join(con.iterdump()).encode("utf-8")
    finally:
        con.close()


def task_files(task_dir: Path) -> dict[str, str]:
    """sha256 of every file a generated task holds, keyed by its path below the task dir."""
    out = {}
    for path in sorted(p for p in task_dir.rglob("*") if p.is_file()):
        rel = path.relative_to(task_dir).as_posix()
        out[rel] = _sha(_db_dump(path) if rel == "judge_c.db" else path.read_bytes())
    return out


def task_digest(files: dict[str, str]) -> str:
    return _sha("".join(f"{rel}\0{sha}\n" for rel, sha in sorted(files.items())).encode("utf-8"))


def generated_files(template: str, seed: int, tier: str) -> dict[str, str]:
    with tempfile.TemporaryDirectory(prefix="judge-c-frozen-") as tmp:
        return task_files(generate(template, seed, tier, Path(tmp) / "task", preflight=False))


def shortcut_csv(results: dict) -> str:
    """judgec_preflight.report.shortcut_csv, loaded from its file under a private name.

    report.py imports only the standard library. Loading it by path keeps judgec_preflight out of sys.modules,
    so generate() in later tests never finds the preflight gate.
    """
    path = REPO / "tools" / "preflight" / "judgec_preflight" / "report.py"
    if not path.is_file():
        pytest.skip("judgec_preflight is private and not in this repo")
    spec = importlib.util.spec_from_file_location("v1_frozen_preflight_report", path)
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    return report.shortcut_csv(results)


def lock() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def test_lock_covers_the_40_public_tasks():
    data = lock()
    assert data["count"] == 40 == len(PUBLIC)
    assert sorted(data["tasks"]) == sorted(task_id for task_id, *_rest in PUBLIC)


@pytest.mark.parametrize("task_id,template,seed,tier", PUBLIC, ids=[p[0] for p in PUBLIC])
def test_public_task_regenerates_byte_for_byte(task_id, template, seed, tier):
    want = lock()["tasks"][task_id]
    assert (want["template"], want["seed"], want["tier"]) == (template, seed, tier)
    files = generated_files(template, seed, tier)
    assert files == want["files"]
    assert task_digest(files) == want["sha256"]


def test_shortcut_scores_csv_is_byte_identical():
    raw = SHORTCUT_CSV.read_bytes()
    assert _sha(raw) == lock()["shortcut_scores_sha256"]
    rendered = shortcut_csv(json.loads(RESULTS_JSON.read_text(encoding="utf-8")))
    assert rendered.encode("utf-8") == raw


def write_lock() -> None:
    tasks = {}
    for task_id, template, seed, tier in PUBLIC:
        files = generated_files(template, seed, tier)
        tasks[task_id] = {"template": template, "seed": seed, "tier": tier, "sha256": task_digest(files),
                          "files": files}
    data = {"count": len(tasks), "shortcut_scores_sha256": _sha(SHORTCUT_CSV.read_bytes()), "tasks": tasks}
    DATA.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(f"wrote {DATA.name} with {len(tasks)} tasks")


if __name__ == "__main__" and sys.argv[1:] == ["--write"]:
    write_lock()
