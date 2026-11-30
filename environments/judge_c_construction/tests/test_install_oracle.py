"""install_oracle must write every module that oracle/*.py imports and the image lacks, and only for validate().

The resolver here reads the source with ast and never reads taskset.ORACLE_DEPENDENCIES, so a new oracle
import fails these tests before it can break the docker gold check.
"""

import ast
import asyncio
import subprocess
import sys
from dataclasses import dataclass

import pytest
import verifiers.v1 as vf

from judge_c_construction import taskset, tools_core
from judge_c_construction.generator.replacements import replaced
from judge_c_construction.oracle.manifest import slots

PACKAGE = taskset.PACKAGE_DIR
ROOT = "/opt/judge_c_construction"
NAME = "judge_c_construction"
# The image's only package COPY puts app/ in the container. test_image_holds_only_app checks that.
IN_IMAGE = {f"app/{p.name}" for p in (PACKAGE / "app").glob("*.py")}


@dataclass
class Result:
    exit_code: int
    stdout: str = ""
    stderr: str = ""


class FakeRuntime:
    """Records every write, and serves reads from the written files."""

    def __init__(self):
        self.files = {}
        self.background = []

    async def write(self, path, data):
        self.files[path] = bytes(data)

    async def read(self, path, max_bytes=None):
        return self.files[path]

    async def run(self, argv, env):
        if argv[:2] == ["test", "-f"]:
            return Result(0 if argv[2] in self.files else 1)
        return Result(0)

    async def run_background(self, argv, env, log):
        self.background.append(list(argv))


def package_sources():
    """Every host module that could be imported, keyed by its path below the package."""
    paths = [*PACKAGE.glob("*.py")]
    for sub in ("app", "generator", "oracle"):
        paths += (PACKAGE / sub).rglob("*.py")
    return {p.relative_to(PACKAGE).as_posix(): p.read_text(encoding="utf-8") for p in paths}


def module_file(parts, sources):
    """The host file of a dotted module below the package, or None."""
    stem = "/".join(parts)
    return next((f for f in (f"{stem}/__init__.py", f"{stem}.py") if f in sources), None)


def imports_of(importer, sources):
    """Yield (what the import needs, its host file or None) for one module's package imports."""
    package = tuple(importer.split("/")[:-1])
    for node in ast.walk(ast.parse(sources[importer])):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == NAME:
                    yield f"absolute import {alias.name}", None
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level == 0:
            if (node.module or "").split(".")[0] == NAME:
                yield f"absolute import {node.module}", None
            continue
        if node.level - 1 > len(package):
            yield f"import above the package root at line {node.lineno}", None
            continue
        target = package[: len(package) - (node.level - 1)] + tuple(node.module.split(".") if node.module else ())
        for end in range(1, len(target) + 1):
            yield "/".join(target[:end]), module_file(target[:end], sources)
        for alias in node.names:
            found = module_file((*target, alias.name), sources)
            # The namespace root has no __init__.py in the container, so a name there must be a module.
            if found or not target:
                yield "/".join((*target, alias.name)), found


def walk(sources):
    """Follow every import from oracle/*.py. Return (reached files, {unresolvable import: its importer})."""
    todo = sorted(f for f in sources if f.startswith("oracle/"))
    reached, broken = set(todo), {}
    while todo:
        importer = todo.pop()
        for need, found in imports_of(importer, sources):
            if found is None:
                broken[need] = importer
            elif found not in reached:
                reached.add(found)
                todo.append(found)
    return reached, broken


def missing(sources, available):
    """Map each reached module that isn't available, and each unresolvable import, to its importers."""
    reached, broken = walk(sources)
    out = {need: [importer] for need, importer in broken.items()}
    for importer in sorted(reached):
        for _, found in imports_of(importer, sources):
            if found and found not in available and importer not in out.get(found, []):
                out.setdefault(found, []).append(importer)
    return out


def make_task():
    template, slot, tier, _, seed = next(row for row in slots() if row[3] == "public")
    seed = replaced(template, tier, seed)
    data = taskset.JudgeCData(id=f"{template}-{slot}", name="t", prompt="p", image=taskset.IMAGE,
                              template=template, seed=seed, tier=tier)
    return taskset.JudgeCTask(data, vf.TaskConfig())


def installed():
    """The files install_oracle writes, keyed by their path below the container package."""
    runtime = FakeRuntime()
    asyncio.run(make_task().install_oracle(runtime))
    assert all(path.startswith(f"{ROOT}/") for path in runtime.files)
    return {path.removeprefix(f"{ROOT}/"): data for path, data in runtime.files.items()}


def test_image_holds_only_app():
    lines = (PACKAGE / "image" / "Dockerfile").read_text(encoding="utf-8").splitlines()
    copies = [line for line in lines if line.startswith(("COPY", "ADD"))]
    assert copies == ["COPY . /opt/judge_c_construction/app/"]


def test_every_oracle_import_resolves():
    gaps = missing(package_sources(), IN_IMAGE | set(installed()))
    assert gaps == {}, f"the container lacks modules that the oracle imports: {gaps}"


def test_install_oracle_writes_exactly_the_closure():
    reached, broken = walk(package_sources())
    assert broken == {}
    files = installed()
    assert set(files) == reached - IN_IMAGE
    assert files == {rel: (PACKAGE / rel).read_bytes() for rel in files}
    assert "__init__.py" not in files and "generator/seeds.py" not in files


def test_installed_tree_imports_with_stdlib_only(tmp_path):
    tree = tmp_path / "opt" / NAME
    copies = {rel: (PACKAGE / rel).read_bytes() for rel in IN_IMAGE}
    for rel, data in {**copies, **installed()}.items():
        (tree / rel).parent.mkdir(parents=True, exist_ok=True)
        (tree / rel).write_bytes(data)
    mods = [f"{NAME}.oracle.{p.stem}" for p in sorted((tree / "oracle").glob("*.py")) if p.stem != "__init__"]
    code = (f"import sys; sys.path.insert(0, {str(tmp_path / 'opt')!r})\n"
            f"import importlib\nfor m in {mods!r}: importlib.import_module(m)\n"
            f"import {NAME}.oracle as o; print(o.__file__)")
    run = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code], cwd=tmp_path, stdin=subprocess.DEVNULL,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == str(tree / "oracle" / "__init__.py")


@pytest.mark.parametrize("line, need", [
    ("from ..mcp_client import x", "mcp_client.py"),
    ("from .. import mcp_client", "mcp_client.py"),
    ("def f():\n    from ..generator import seeds", "generator/seeds.py"),
    ("from .. import JudgeCTaskset", "JudgeCTaskset"),
    ("from .absent import x", "oracle/absent"),
    ("import judge_c_construction.grader", "absolute import judge_c_construction.grader"),
])
def test_resolver_catches_a_new_import(line, need):
    sources = package_sources()
    available = walk(sources)[0]
    assert missing(sources, available) == {}
    sources["oracle/t03.py"] += f"\n{line}\n"
    assert "oracle/t03.py" in missing(sources, available)[need]


def test_setup_and_outcome_write_no_oracle_module(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    runtime, task = FakeRuntime(), make_task()

    async def rollout():
        await task.setup(runtime)
        return await task.outcome(runtime)

    assert asyncio.run(rollout()) < 1.0
    assert taskset.CONTAINER_DB in runtime.files
    assert runtime.background == [taskset.SERVER_ARGV]
    assert [path for path in runtime.files if path.startswith("/opt/")] == []


def test_only_validate_calls_install_oracle():
    uses = []
    for rel, text in package_sources().items():
        for outer in ast.walk(ast.parse(text)):
            if isinstance(outer, (ast.FunctionDef, ast.AsyncFunctionDef)):
                uses += [(rel, outer.name) for node in ast.walk(outer)
                         if isinstance(node, ast.Attribute) and node.attr == "install_oracle"]
        assert rel == "taskset.py" or "ORACLE_DEPENDENCIES" not in text
    assert uses == [("taskset.py", "validate")]


@pytest.mark.parametrize("path", [f"{ROOT}/tools_core.py", f"{ROOT}/oracle/t01.py", "/app/.vf-venv/x"])
def test_tools_cannot_read_the_installed_paths(tmp_path, monkeypatch, path):
    monkeypatch.setenv("JUDGE_C_WORKSPACE", str(tmp_path))
    with pytest.raises(ValueError, match="workspace-relative"):
        tools_core.read_file(path)
