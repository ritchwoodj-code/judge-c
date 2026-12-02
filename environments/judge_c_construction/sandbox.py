"""The Judge-C sandbox CLI: one task container for an outside harness, set up and graded like the verifiers path.

up starts a judge-c-construction:dev container and runs taskset.setup_task in it. It copies the 2 stdlib MCP
modules into /opt/judge_c_construction/ and prints the docker exec argv that starts the MCP server as agent.
grade runs taskset.grade_task against the host truth.json, so truth.json never enters the container.
down removes the container. Sandbox state lives in a host file, so docker labels never carry a holdout seed.

Usage: python -m judge_c_construction.sandbox up --task T01-1 --name jc-1 [--manifest CSV] [--holdout-manifest CSV]
       python -m judge_c_construction.sandbox grade --name jc-1
       python -m judge_c_construction.sandbox down --name jc-1
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath

from verifiers.v1.runtimes.base import ProgramResult

from .taskset import IMAGE, PACKAGE_DIR, cache_root, grade_task, setup_task, task_dir

DEFAULT_MANIFEST = PACKAGE_DIR.parent.parent / "evals" / "task-manifest.csv"
CONTAINER_PACKAGE = "/opt/judge_c_construction"
MCP_MODULES = ("tools_core.py", "mcp_server.py")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,62}$")
DEFAULT_UNIT = "judge-c-manual"


class DockerCli:
    """A runtime adapter over the docker CLI, with the same exec argv shapes as the verifiers docker backend.

    Every command runs as root, because setup_task writes root-owned task files and starts the app.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    def _exec(self, env: dict[str, str] | None = None, stdin: bool = False) -> list[str]:
        return [
            "docker",
            "exec",
            *(("-i",) if stdin else ()),
            *(arg for key, value in (env or {}).items() for arg in ("--env", f"{key}={value}")),
            "--user",
            "0",
            self.name,
        ]

    @staticmethod
    async def _communicate(*argv: str, data: bytes | None = None) -> tuple[int, bytes, bytes]:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdin=asyncio.subprocess.PIPE if data is not None else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate(data)
        return proc.returncode or 0, stdout, stderr

    async def run(self, argv: list[str], env: dict[str, str]) -> ProgramResult:
        code, stdout, stderr = await self._communicate(*self._exec(env), *argv)
        return ProgramResult(code, stdout.decode(errors="replace"), stderr.decode(errors="replace"))

    async def run_background(self, argv: list[str], env: dict[str, str], log: str) -> None:
        command = self._exec(env)
        command.insert(2, "--detach")
        script = f"exec {shlex.join(argv)} > {shlex.quote(log)} 2>&1 < /dev/null"
        code, _, stderr = await self._communicate(*command, "sh", "-c", script)
        if code != 0:
            raise RuntimeError(f"docker background process failed: {stderr.decode(errors='replace').strip()}")

    async def read(self, path: str, max_bytes: int | None = None) -> bytes:
        argv = ["cat"] if max_bytes is None else ["head", "-c", str(max_bytes)]
        code, data, stderr = await self._communicate(*self._exec(), *argv, "--", path)
        if code != 0:
            raise RuntimeError(f"read {path!r}: {stderr.decode(errors='replace').strip()}")
        return data

    async def write(self, path: str, data: bytes) -> None:
        parent = shlex.quote(str(PurePosixPath(path).parent))
        code, _, stderr = await self._communicate(
            *self._exec(stdin=True), "sh", "-c", f"mkdir -p {parent} && cat > {shlex.quote(path)}", data=data
        )
        if code != 0:
            raise RuntimeError(f"write {path!r}: {stderr.decode(errors='replace').strip()}")


def validate_name(name: str) -> str:
    """Return name when it is a safe container and file name, else raise ValueError."""
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise ValueError(f"bad sandbox name {name!r}: it must match {NAME_RE.pattern}")
    return name


def run_argv(name: str, unit: str | None) -> list[str]:
    """The docker run argv for one sandbox. unit falls back to $JUDGE_C_UNIT, then to judge-c-manual."""
    unit = unit or os.environ.get("JUDGE_C_UNIT") or DEFAULT_UNIT
    return [
        "docker", "run",
        "--label", f"judge-c-unit={unit}",
        "--label", f"judge-c-sandbox={name}",
        "--detach",
        "--cpus=2",
        "--memory=2g",
        "--network", "none",
        "--entrypoint", "sleep",
        "--name", name,
        IMAGE, "infinity",
    ]


def mcp_command(name: str) -> list[str]:
    """The argv that starts the stdio MCP server inside the sandbox as the agent user."""
    return ["docker", "exec", "-i", "--user", "agent", name, "python", "-m", "judge_c_construction.mcp_server"]


def _rows(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def resolve_task(task_id: str, holdout_manifest, manifest=None) -> tuple[str, int, str]:
    """Map a task id to (template, seed, tier).

    A public id resolves through the public manifest. A holdout id resolves only through the explicit
    holdout manifest, and that file is the only source the CLI reads for it.
    """
    public = {row["task_id"]: row for row in _rows(Path(manifest) if manifest else DEFAULT_MANIFEST)}
    row = public.get(task_id)
    if row is None and holdout_manifest is None:
        raise ValueError(f"unknown task id {task_id!r}")
    if row is not None and row["split"] == "public":
        return row["template"], int(row["seed"]), row["tier"]
    if holdout_manifest is None:
        raise ValueError(f"{task_id} is a holdout task; pass its seed file with --holdout-manifest")
    held = holdout_rows(holdout_manifest)
    if task_id not in held:
        raise ValueError(f"task id {task_id!r} is not in the holdout manifest")
    return held[task_id]


def holdout_rows(holdout_manifest) -> dict[str, tuple[str, int, str]]:
    """Map every holdout row of the explicit holdout manifest to (template, seed, tier).

    resolve_task and JudgeCTaskset's holdout load both read the seed file through this one parser.
    """
    return {r["task_id"]: (r["template"], int(r["seed"]), r["tier"])
            for r in _rows(Path(holdout_manifest)) if r.get("split", "holdout") == "holdout"}


def state_path(name: str) -> Path:
    return cache_root() / "sandboxes" / f"{validate_name(name)}.json"


def _docker(*argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *argv], capture_output=True, text=True)


async def _install(name: str, host: Path) -> None:
    runtime = DockerCli(name)
    await setup_task(runtime, host)
    for module in MCP_MODULES:
        await runtime.write(f"{CONTAINER_PACKAGE}/{module}", (PACKAGE_DIR / module).read_bytes())


def cmd_up(args: argparse.Namespace) -> int:
    name = validate_name(args.name)
    template, seed, tier = resolve_task(args.task, args.holdout_manifest, args.manifest)
    host = task_dir(template, seed, tier)
    started = subprocess.run(run_argv(name, None), capture_output=True, text=True)
    if started.returncode != 0:
        print(f"sandbox up: docker run failed: {started.stderr.strip()}", file=sys.stderr)
        return 1
    state = state_path(name)
    try:
        asyncio.run(_install(name, host))
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps({"task_id": args.task, "template": template, "seed": seed, "tier": tier}),
                         encoding="utf-8")
        os.chmod(state, 0o600)
    except Exception as err:  # noqa: BLE001 - any setup failure removes the container before exiting
        _docker("rm", "-f", name)
        state.unlink(missing_ok=True)
        print(f"sandbox up: setup failed, so the container was removed: {err}", file=sys.stderr)
        return 1
    print(json.dumps({"name": name, "mcp_command": mcp_command(name)}))
    return 0


def cmd_grade(args: argparse.Namespace) -> int:
    name = validate_name(args.name)
    state = state_path(name)
    if not state.is_file():
        print(f"sandbox grade: no sandbox named {name}", file=sys.stderr)
        return 1
    info = json.loads(state.read_text(encoding="utf-8"))
    result = asyncio.run(grade_task(DockerCli(name), task_dir(info["template"], info["seed"], info["tier"])))
    print(json.dumps({"name": name, "task_id": info["task_id"], "score": result["score"],
                      "fraction": result["fraction"]}))
    return 0


def cmd_down(args: argparse.Namespace) -> int:
    name = validate_name(args.name)
    listed = _docker("ps", "-aq", "--filter", f"label=judge-c-sandbox={name}")
    ids = listed.stdout.split()
    code = 0
    if ids:
        removed = _docker("rm", "-f", *ids)
        if removed.returncode != 0:
            print(f"sandbox down: docker rm failed: {removed.stderr.strip()}", file=sys.stderr)
            code = 1
    state_path(name).unlink(missing_ok=True)
    print(json.dumps({"name": name, "removed": len(ids) if code == 0 else 0}))
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m judge_c_construction.sandbox")
    sub = parser.add_subparsers(dest="command", required=True)
    up = sub.add_parser("up", help="start one task container and print its MCP command")
    up.add_argument("--task", required=True)
    up.add_argument("--name", required=True)
    up.add_argument("--manifest", type=Path, default=None)
    up.add_argument("--holdout-manifest", type=Path, default=None)
    up.set_defaults(func=cmd_up)
    grade = sub.add_parser("grade", help="grade the container's DB and answer file")
    grade.add_argument("--name", required=True)
    grade.set_defaults(func=cmd_grade)
    down = sub.add_parser("down", help="remove the container")
    down.add_argument("--name", required=True)
    down.set_defaults(func=cmd_down)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as err:
        print(f"sandbox {args.command}: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
