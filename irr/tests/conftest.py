"""Pytest temp folders and a loader for scripts that share a file name.

With --basetemp, each test gets a folder under it. Without it, each test gets
ops/proof/U63/scratch/pytest/<test name>, cleared first. The tool audit strikes writes outside owned
paths, so tests never use the system temp folder. The fixture writes a .gitignore there.
"""

import importlib.util
import re
import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRATCH = REPO / "ops" / "proof" / "U63" / "scratch" / "pytest"


def load(path, name):
    """Load a script by path, so irr/sample.py and taxonomy/sample.py never collide."""
    spec = importlib.util.spec_from_file_location(name, REPO / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pick_tmp(basetemp, factory, test_name):
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", test_name)
    if basetemp:
        return factory.mktemp(name)
    path = SCRATCH / name
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    # The ignore file hides itself too, so a fresh clone writes its own.
    (SCRATCH.parent / ".gitignore").write_text("*" + chr(10), encoding="utf-8")
    return path


@pytest.fixture
def tmp_path(request, tmp_path_factory):
    return pick_tmp(request.config.option.basetemp, tmp_path_factory, request.node.name)
