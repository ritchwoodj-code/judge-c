"""Sandbox CLI tests: the shared setup and grading functions, the docker argv, task resolution and a docker run.

The docker test starts one container per template from the public manifest. It grades the untouched task first
(the noop case), then solves it with the oracle through McpToolClient over the printed mcp_command.
"""

import asyncio
import contextlib
import csv
import inspect
import io
import json
import os
import shutil
import subprocess
import sys
import tomllib
import uuid
from pathlib import Path

import pytest
from verifiers.v1.runtimes.base import ProgramResult

from judge_c_construction import grader, sandbox, taskset
from judge_c_construction.generator import generate
from judge_c_construction.mcp_client import McpToolClient
from judge_c_construction.oracle import solve
from judge_c_construction.taskset import (
    CONTAINER_ANSWER,
    CONTAINER_DB,
    CONTAINER_FAULTS,
    CONTAINER_TASK,
    JudgeCTask,
    grade_task,
    setup_task,
)

PKG = Path(taskset.__file__).resolve().parent
MANIFEST = PKG.parent.parent / "evals" / "task-manifest.csv"


def _manifest_rows() -> list[dict]:
    with MANIFEST.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _first_public_per_template() -> list[str]:
    seen: dict[str, str] = {}
    for row in _manifest_rows():
        if row["split"] == "public" and row["template"] not in seen:
            seen[row["template"]] = row["task_id"]
    return [seen[t] for t in sorted(seen)]


class FakeRuntime:
    """Records every write and serves reads from a dict. run returns exit 0 unless a path is missing."""

    def __init__(self, files: dict[str, bytes] | None = None):
        self.files = dict(files or {})
        self.writes: list[tuple[str, bytes]] = []
        self.runs: list[list[str]] = []
        self.background: list[list[str]] = []

    async def write(self, path: str, data: bytes) -> None:
        self.writes.append((path, data))
        self.files[path] = data

    async def read(self, path: str, max_bytes: int | None = None) -> bytes:
        return self.files[path]

    async def run(self, argv: list[str], env: dict[str, str]) -> ProgramResult:
        self.runs.append(list(argv))
        if argv[:2] == ["test", "-f"]:
            return ProgramResult(0 if argv[2] in self.files else 1, "", "")
        return ProgramResult(0, "", "")

    async def run_background(self, argv: list[str], env: dict[str, str], log: str) -> None:
        self.background.append(list(argv))


@pytest.fixture(scope="module")
def host_task(tmp_path_factory) -> Path:
    return generate("T02", 4, "easy", tmp_path_factory.mktemp("sandbox") / "task", preflight=False)


def test_setup_task_writes_only_task_files(host_task):
    runtime = FakeRuntime()
    asyncio.run(setup_task(runtime, host_task))
    workspace = host_task / "workspace"
    expected = {CONTAINER_DB, CONTAINER_FAULTS, CONTAINER_TASK}
    expected |= {f"/workspace/{p.relative_to(workspace).as_posix()}" for p in workspace.rglob("*") if p.is_file()}
    written = [path for path, _ in runtime.writes]
    assert set(written) == expected
    assert len(written) == len(expected)
    truth = (host_task / "truth.json").read_bytes()
    for path, data in runtime.writes:
        assert "truth" not in path
        assert data != truth
    assert ["chown", "-R", "agent:agent", "/workspace"] in runtime.runs
    assert runtime.background and runtime.background[0][:3] == ["python", "-m", "uvicorn"]


def test_grade_task_matches_grader(host_task, tmp_path):
    db = (host_task / "judge_c.db").read_bytes()
    runtime = FakeRuntime({CONTAINER_DB: db})
    got = asyncio.run(grade_task(runtime, host_task))
    copy = tmp_path / "copy"
    (copy / "workspace").mkdir(parents=True)
    shutil.copyfile(host_task / "truth.json", copy / "truth.json")
    (copy / "judge_c.db").write_bytes(db)
    want = grader.grade(copy)
    assert got["score"] == want["score"]
    assert got == want
    assert ["test", "-f", CONTAINER_ANSWER] in runtime.runs


def test_judgectask_delegates():
    assert "setup_task(" in inspect.getsource(JudgeCTask._setup)
    assert "grade_task(" in inspect.getsource(JudgeCTask._grade)
    source = (PKG / "taskset.py").read_text(encoding="utf-8")
    assert source.count("runtime.write(CONTAINER_DB") == 1
    assert source.count("grader.grade(") == 1


def _pairs(argv: list[str]) -> set[tuple[str, str]]:
    return set(zip(argv, argv[1:]))


def test_up_argv_has_required_flags(monkeypatch):
    monkeypatch.delenv("JUDGE_C_UNIT", raising=False)
    argv = sandbox.run_argv("jc-a", None)
    assert argv[:2] == ["docker", "run"]
    assert "--cpus=2" in argv and "--memory=2g" in argv and "--detach" in argv
    pairs = _pairs(argv)
    assert ("--network", "none") in pairs
    assert ("--label", "judge-c-unit=judge-c-manual") in pairs
    assert ("--label", "judge-c-sandbox=jc-a") in pairs
    assert ("--entrypoint", "sleep") in pairs
    assert ("--name", "jc-a") in pairs
    assert argv[-2:] == ["judge-c-construction:dev", "infinity"]
    monkeypatch.setenv("JUDGE_C_UNIT", "U21")
    assert ("--label", "judge-c-unit=U21") in _pairs(sandbox.run_argv("jc-a", None))
    assert ("--label", "judge-c-unit=U99") in _pairs(sandbox.run_argv("jc-a", "U99"))


def test_mcp_command_shape():
    assert sandbox.mcp_command("jc-a") == [
        "docker", "exec", "-i", "--user", "agent", "jc-a", "python", "-m", "judge_c_construction.mcp_server",
    ]


def test_holdout_needs_explicit_manifest(tmp_path):
    with pytest.raises((SystemExit, ValueError), match="--holdout-manifest"):
        sandbox.resolve_task("T01-2", None)
    holdout = tmp_path / "holdout.csv"
    holdout.write_text("task_id,template,split,seed,tier\nT01-2,T01,holdout,123,medium\n", encoding="utf-8")
    assert sandbox.resolve_task("T01-2", holdout) == ("T01", 123, "medium")
    with pytest.raises((SystemExit, ValueError)):
        sandbox.resolve_task("T99-9", None)


def test_public_ids_resolve_through_manifest():
    rows = [r for r in _manifest_rows() if r["split"] == "public"]
    assert len(rows) == 40
    for row in rows:
        assert sandbox.resolve_task(row["task_id"], None) == (row["template"], int(row["seed"]), row["tier"])
    assert sandbox.resolve_task("T03-2", None) == ("T03", 40, "easy")


def test_bad_names_rejected():
    for good in ("jc-a", "jc-test-T01-1-0a1b2c3d", "A.b_c"):
        assert sandbox.validate_name(good) == good
    for bad in ("../x", "a/b", "", "-x", "x" * 64, "a b"):
        with pytest.raises((SystemExit, ValueError)):
            sandbox.validate_name(bad)


def test_wheel_includes_sandbox():
    data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
    assert "sandbox.py" in data["tool"]["hatch"]["build"]["targets"]["wheel"]["only-include"]


def _docker_ready() -> tuple[bool, str]:
    if shutil.which("docker") is None:
        return False, "the docker CLI is not on PATH"
    probe = subprocess.run(["docker", "image", "inspect", taskset.IMAGE], capture_output=True)
    if probe.returncode != 0:
        return False, f"docker image inspect {taskset.IMAGE} failed, so the image is missing"
    return True, ""


DOCKER_OK, DOCKER_WHY = _docker_ready()


def _cli(*args: str) -> dict:
    """Run sandbox.main in this process, so each call skips the Python startup cost, and parse its JSON."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = sandbox.main(list(args))
    assert code == 0, f"sandbox {args[0]} returned {code}: {err.getvalue()[-2000:]}"
    return json.loads(out.getvalue())


def test_cli_helper_reports_bad_name():
    with pytest.raises(AssertionError, match="returned 2"):
        _cli("down", "--name", "../x")


@pytest.mark.skipif(not DOCKER_OK, reason=DOCKER_WHY or "docker is ready")
@pytest.mark.parametrize("tid", _first_public_per_template())
def test_sandbox_oracle_and_noop(tid):
    template, seed, tier = sandbox.resolve_task(tid, None)
    name = f"jc-test-{tid}-{uuid.uuid4().hex[:8]}"
    try:
        up = _cli("up", "--task", tid, "--name", name)
        assert up["name"] == name
        assert up["mcp_command"] == sandbox.mcp_command(name)
        noop = _cli("grade", "--name", name)
        assert noop["task_id"] == tid and "checks" not in noop
        assert noop["score"] < 0.2
        # Only task_prompt reads the workspace path on the host, and it wants the task.json beside it.
        host_workspace = taskset.task_dir(template, seed, tier) / "workspace"
        with McpToolClient(up["mcp_command"], host_workspace, CONTAINER_DB) as client:
            trace = solve(template, client)
        assert trace.count > 0
        gold = _cli("grade", "--name", name)
        assert gold["score"] == 1.0
    finally:
        _cli("down", "--name", name)
        left = subprocess.run(["docker", "ps", "-aq", "--filter", f"label=judge-c-sandbox={name}"],
                              capture_output=True, text=True)
        assert left.stdout.strip() == ""


def test_module_entrypoint_runs():
    name = f"jc-absent-{uuid.uuid4().hex[:8]}"
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in (str(PKG.parent), os.environ.get("PYTHONPATH", "")) if p)}
    done = subprocess.run([sys.executable, "-m", "judge_c_construction.sandbox", "down", "--name", name],
                          capture_output=True, text=True, env=env, timeout=300)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout) == {"name": name, "removed": 0}
