"""Pytest temp files stay under --basetemp, or inside the unit's owned, gitignored scratch folder."""

from pathlib import Path

import conftest

SCRATCH = Path(__file__).resolve().parents[2] / "ops" / "proof" / "U63" / "scratch"


def test_tmp_path_follows_the_run(tmp_path, request):
    base = request.config.option.basetemp
    assert tmp_path.resolve().is_relative_to(Path(base or SCRATCH).resolve())


def test_tmp_path_starts_empty(tmp_path):
    assert list(tmp_path.iterdir()) == []


def test_basetemp_branch_uses_the_factory(tmp_path):
    class Factory:
        def mktemp(self, name):
            path = tmp_path / name
            path.mkdir()
            return path

    assert conftest.pick_tmp("/some/base", Factory(), "a[b]") == tmp_path / "a_b_"


def test_scratch_branch_clears_an_old_folder():
    first = conftest.pick_tmp(None, None, "scratch_branch")
    assert first.resolve().is_relative_to(SCRATCH.resolve())
    (first / "old.txt").write_text("SYNTHETIC", encoding="utf-8")
    assert list(conftest.pick_tmp(None, None, "scratch_branch").iterdir()) == []
