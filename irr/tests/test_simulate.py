"""Tests that the rules-based trainee is deterministic and never reads the authored labels."""

from pathlib import Path

import simulate_trainee

CAL = Path(__file__).resolve().parents[1] / "calibration"


def test_two_runs_match(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    simulate_trainee.main(["--out", str(a)])
    simulate_trainee.main(["--out", str(b)])
    assert a.read_bytes() == b.read_bytes()


def test_matches_committed_trainee_csv(tmp_path):
    out = tmp_path / "trainee.csv"
    simulate_trainee.main(["--out", str(out)])
    assert out.read_bytes() == (CAL / "trainee.csv").read_bytes()


def test_never_reads_authored_labels():
    assert "intended" not in (CAL / "simulate_trainee.py").read_text(encoding="utf-8")
