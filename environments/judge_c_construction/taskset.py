"""JudgeCTaskset: the 40 public Judge-C tasks, wired to the verifiers docker runtime.

With JudgeCTasksetConfig.holdout_manifest set (vf-run --env.taskset.holdout-manifest), load() yields the 10
holdout tasks instead, with seeds read only from that private file. load() generates each task on the host into a cache dir outside the repo, keyed by template, seed,
tier and a hash of the generator source. setup() copies the DB, workspace, faults and task files into the
container and starts the app. truth.json stays on the host, where the outcome reward grades a copy of the
container's DB and answer file. validate() runs the stdlib-only oracle inside the container.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

import verifiers.v1 as vf
from verifiers.v1.runtimes import Runtime

from . import grader
from .generator import generate
from .generator.replacements import replaced
from .oracle.manifest import slots
from .toolset import JudgeCTools

IMAGE = "judge-c-construction:dev"
PACKAGE_DIR = Path(__file__).resolve().parent
CONTAINER_DB = "/var/lib/judge-c/judge_c.db"
CONTAINER_FAULTS = "/var/lib/judge-c/faults.json"
# A v2 task's contract.json sits next to the DB, where app.db.load_contract and both SQL tools look for it.
CONTAINER_CONTRACT = "/var/lib/judge-c/contract.json"
CONTAINER_TASK = "/task.json"
CONTAINER_WORKSPACE = "/workspace"
CONTAINER_ANSWER = "/workspace/answer.json"
CONTAINER_PACKAGE = "/opt/judge_c_construction"
CONTAINER_ORACLE = f"{CONTAINER_PACKAGE}/oracle"
# The modules that oracle/*.py imports, directly or through each other, and the image lacks. The image has app/.
# tests/test_install_oracle.py fails when an oracle import needs a module outside this list.
ORACLE_DEPENDENCIES = (
    "tools_core.py",
    "grader.py",
    "grader_v2.py",
    "v2_templates.py",
    *(f"generator/{m}.py" for m in ("__init__", "api_doc", "canary", "common", "difficulty", "knobs", "knobs_v2",
                                    "replacements")),
    *(f"generator/t{i:02d}.py" for i in range(1, 12)),
)
SERVER_LOG = "/var/lib/judge-c/uvicorn.log"
SERVER_START_S = 60.0
# At most MAX_LIVE tasks hold a lease from setup() until their check ends, so a host running many
# validate containers at once still gives each app enough CPU to answer /health. LEASE_S frees a lease
# that no outcome() or validate() ever closed.
MAX_LIVE = 2
LEASE_S = 300.0
SERVER_ARGV = ["python", "-m", "uvicorn", "judge_c_construction.app.main:app", "--host", "127.0.0.1", "--port", "8000"]
HEALTH_CHECK = "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).read()"

# The gold runner runs inside the container with the stdlib only. It calls the real API over urllib, and
# ToolClient retries 429 and 500 answers with a real time.sleep on Retry-After.
GOLD_RUNNER = '''
import json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from judge_c_construction.oracle import solve
from judge_c_construction.oracle.tools import ToolClient

BASE = "http://127.0.0.1:8000"


def transport(method, path, params, body):
    url = BASE + path
    if params:
        url += ("&" if "?" in path else "?") + urllib.parse.urlencode(params)
    data, headers = None, {}
    if method == "POST":
        data = json.dumps(body if body is not None else {}).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, hdrs, raw = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as err:
        status, hdrs, raw = err.code, err.headers, err.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
        return {"status": None, "retry_after": None, "body": {"error": str(err)}}
    text = raw.decode("utf-8", "replace")
    try:
        payload = json.loads(text) if text else None
    except ValueError:
        payload = text
    return {"status": status, "retry_after": hdrs.get("Retry-After"), "body": payload}


client = ToolClient(Path("/workspace"), Path("/var/lib/judge-c/judge_c.db"), transport)
trace = solve(sys.argv[1], client)
print(json.dumps({"template": sys.argv[1], "calls": trace.count}))
'''


def _generator_hash() -> str:
    digest = hashlib.sha256()
    for path in sorted((PACKAGE_DIR / "generator").glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def cache_root() -> Path:
    """$XDG_CACHE_HOME/judge-c when XDG_CACHE_HOME is set, else judge-c under the system temp dir."""
    base = os.environ.get("XDG_CACHE_HOME")
    return Path(base) / "judge-c" if base else Path(tempfile.gettempdir()) / "judge-c"


def task_dir(template: str, seed: int, tier: str) -> Path:
    """Return the host dir of one generated task, generating it on first use."""
    root = cache_root() / f"gen-{_generator_hash()}"
    final = root / f"{template}-{tier}-{seed}"
    if (final / "task.json").is_file() and (final / "truth.json").is_file():
        return final
    root.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{template}-{tier}-{seed}-", dir=root))
    generate(template, seed, tier, staging / "task", preflight=False)
    try:
        os.replace(staging / "task", final)
    except OSError:
        if not (final / "task.json").is_file():
            raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return final


async def setup_task(runtime, host_dir: Path) -> None:
    """Copy one task's DB, faults, task, contract (v2 only) and workspace files into the container, then start it.

    A v1 task also removes any contract.json an earlier task left in the container.

    The verifiers JudgeCTask and the sandbox CLI both call this, and truth.json never leaves host_dir.
    """
    host = Path(host_dir)
    await runtime.write(CONTAINER_DB, (host / "judge_c.db").read_bytes())
    await runtime.write(CONTAINER_FAULTS, (host / "faults.json").read_bytes())
    await runtime.write(CONTAINER_TASK, (host / "task.json").read_bytes())
    if (host / "contract.json").is_file():
        await runtime.write(CONTAINER_CONTRACT, (host / "contract.json").read_bytes())
    else:
        # A reused container can still hold an earlier v2 task's contract, which would run this v1 task as v2.
        removed = await runtime.run(["rm", "-f", CONTAINER_CONTRACT], {})
        if removed.exit_code != 0:
            raise RuntimeError(f"rm of {CONTAINER_CONTRACT} failed: {removed.stderr.strip()}")
    workspace = host / "workspace"
    for path in sorted(workspace.rglob("*")):
        if path.is_file():
            rel = path.relative_to(workspace).as_posix()
            await runtime.write(f"{CONTAINER_WORKSPACE}/{rel}", path.read_bytes())
    owned = await runtime.run(["chown", "-R", "agent:agent", CONTAINER_WORKSPACE], {})
    if owned.exit_code != 0:
        raise RuntimeError(f"chown of {CONTAINER_WORKSPACE} failed: {owned.stderr.strip()}")
    page_size = json.loads((host / "task.json").read_text(encoding="utf-8"))["page_size"]
    env = {"JUDGE_C_FAULTS": CONTAINER_FAULTS, "JUDGE_C_PAGE_SIZE": str(page_size)}
    await runtime.run_background(SERVER_ARGV, env, SERVER_LOG)
    deadline = time.monotonic() + SERVER_START_S
    while True:
        probe = await runtime.run(["python", "-c", HEALTH_CHECK], {})
        if probe.exit_code == 0:
            return
        if time.monotonic() > deadline:
            log = await runtime.run(["tail", "-n", "40", SERVER_LOG], {})
            raise RuntimeError(f"the app didn't answer /health within {SERVER_START_S:g} s: {log.stdout}")
        await asyncio.sleep(0.25)


async def grade_task(runtime, host_dir: Path) -> dict:
    """Grade a host copy of the container's DB and answer file against host_dir's truth.json.

    It returns the grader's dict, with template, score, fraction and checks.
    """
    with tempfile.TemporaryDirectory(prefix="judge-c-grade-") as tmp:
        work = Path(tmp)
        shutil.copyfile(Path(host_dir) / "truth.json", work / "truth.json")
        (work / "judge_c.db").write_bytes(await runtime.read(CONTAINER_DB))
        (work / "workspace").mkdir()
        found = await runtime.run(["test", "-f", CONTAINER_ANSWER], {})
        if found.exit_code == 0:
            (work / "workspace" / "answer.json").write_bytes(await runtime.read(CONTAINER_ANSWER))
        return grader.grade(work)


def _lease_key(runtime: object) -> int:
    return id(getattr(runtime, "backend", runtime))


class Leases:
    """A per-event-loop semaphore of MAX_LIVE slots, held per runtime backend and released at most once.

    The key is the runtime's backend, because bind_scoring_env hands outcome a rebound copy of the runtime.
    """

    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._sem: asyncio.Semaphore | None = None
        self._held: dict[int, tuple[object, asyncio.TimerHandle]] = {}

    def _semaphore(self) -> asyncio.Semaphore:
        loop = asyncio.get_running_loop()
        if self._sem is None or self._loop is not loop:
            self._loop, self._sem, self._held = loop, asyncio.Semaphore(MAX_LIVE), {}
        return self._sem

    async def acquire(self, runtime: object) -> None:
        sem = self._semaphore()
        if _lease_key(runtime) in self._held:
            return
        await sem.acquire()
        expiry = asyncio.get_running_loop().call_later(LEASE_S, self.release, runtime)
        self._held[_lease_key(runtime)] = (runtime, expiry)

    def release(self, runtime: object) -> None:
        entry = self._held.pop(_lease_key(runtime), None)
        if entry is None or self._sem is None:
            return
        entry[1].cancel()
        self._sem.release()

    def held(self) -> int:
        return len(self._held)


LEASES = Leases()


class JudgeCData(vf.TaskData):
    template: str
    seed: int
    tier: str


class JudgeCTask(vf.Task[JudgeCData, vf.State, vf.TaskConfig]):
    NEEDS_CONTAINER = True

    @classmethod
    def toolsets(cls, config: vf.TaskConfig) -> list[vf.Toolset]:
        return [JudgeCTools(vf.ToolsetConfig(colocated=True))]

    @property
    def host_dir(self) -> Path:
        return task_dir(self.data.template, self.data.seed, self.data.tier)

    async def setup(self, runtime: Runtime) -> None:
        await LEASES.acquire(runtime)
        try:
            await self._setup(runtime)
        except BaseException:
            LEASES.release(runtime)
            raise

    async def _setup(self, runtime: Runtime) -> None:
        await setup_task(runtime, self.host_dir)

    @vf.reward
    async def outcome(self, runtime: Runtime) -> float:
        """Grade a host copy of the container's DB and answer file against the host truth.json."""
        try:
            return await self._grade(runtime)
        finally:
            LEASES.release(runtime)

    async def _grade(self, runtime: Runtime) -> float:
        return float((await grade_task(runtime, self.host_dir))["score"])

    async def install_oracle(self, runtime: Runtime) -> None:
        """Copy oracle/*.py and ORACLE_DEPENDENCIES into the image's namespace package, with no root __init__.py.

        The agent user could read these files under /opt/judge_c_construction, so only validate() calls this.
        vf-validate gives the gold check its own container, and no agent runs in it.
        """
        for path in sorted((PACKAGE_DIR / "oracle").glob("*.py")):
            await runtime.write(f"{CONTAINER_ORACLE}/{path.name}", path.read_bytes())
        for rel in ORACLE_DEPENDENCIES:
            await runtime.write(f"{CONTAINER_PACKAGE}/{rel}", (PACKAGE_DIR / rel).read_bytes())

    async def validate(self, runtime: Runtime) -> bool:
        try:
            await self.install_oracle(runtime)
            result = await runtime.run(["python", "-c", GOLD_RUNNER, self.data.template], {})
            if result.exit_code != 0:
                raise RuntimeError(f"the oracle failed on {self.data.id}: {result.stderr.strip()[-2000:]}")
            return await self._grade(runtime) == 1.0
        finally:
            LEASES.release(runtime)


class JudgeCTasksetConfig(vf.TasksetConfig):
    holdout_manifest: Path | None = None
    """The private holdout seed file. Set, load() yields only the 10 holdout tasks, with seeds from this file."""


class JudgeCTaskset(vf.Taskset[JudgeCTask, JudgeCTasksetConfig]):
    def load(self):
        if self.config.holdout_manifest is None:
            picked = [(template, slot, tier, replaced(template, tier, seed))
                      for template, slot, tier, split, seed in slots() if split == "public"]
        else:
            picked = self._holdout_slots(self.config.holdout_manifest)
        for template, slot, tier, seed in picked:
            prompt = json.loads((task_dir(template, seed, tier) / "task.json").read_text(encoding="utf-8"))["prompt"]
            # The name carries no seed, so a holdout seed never reaches a log line or a trace's task name.
            yield JudgeCTask(
                JudgeCData(
                    id=f"{template}-{slot}",
                    name=f"{template}-{slot} {tier}",
                    prompt=prompt,
                    image=IMAGE,
                    template=template,
                    seed=seed,
                    tier=tier,
                ),
                self.config.task,
            )

    @staticmethod
    def _holdout_slots(manifest: Path) -> list[tuple[str, int, str, int]]:
        """Check every holdout slot against the manifest before any task generates. Errors never name a seed."""
        from .sandbox import holdout_rows

        held = holdout_rows(manifest)
        picked = []
        for template, slot, tier, split, _key in slots():
            if split != "holdout":
                continue
            task_id = f"{template}-{slot}"
            if task_id not in held:
                raise ValueError(f"the holdout manifest has no row for {task_id}")
            row_template, seed, row_tier = held[task_id]
            if (row_template, row_tier) != (template, tier):
                raise ValueError(f"the holdout manifest row for {task_id} names {row_template} {row_tier}, "
                                 f"not {template} {tier}")
            picked.append((template, slot, tier, seed))
        return picked
