"""Tests for evals/chart.py. Each test writes a small summary.json in a temp folder."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "chart.py"
MODELS = ("claude-haiku-5-5", "claude-opus-5-5")
TIERS = {
    "easy": {"claude-haiku-5-5": (60, 60), "claude-opus-5-5": (60, 60)},
    "medium": {"claude-haiku-5-5": (80, 71), "claude-opus-5-5": (80, 79)},
    "hard": {"claude-haiku-5-5": (60, 48), "claude-opus-5-5": (60, 30)},
}


def summary():
    return {"models": {m: {} for m in MODELS},
            "tiers": {t: {m: {"n": n, "passes": p} for m, (n, p) in cells.items()} for t, cells in TIERS.items()}}


class TestChart(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.summary = self.root / "summary.json"
        self.summary.write_text(json.dumps(summary()), encoding="utf-8")
        self.out = self.root / "chart.svg"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *extra, out=None):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), "--summary", str(self.summary),
                               "--out", str(out or self.out), *extra], capture_output=True, text=True)

    def test_one_bar_per_model_and_tier_with_generated_labels(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        svg = self.out.read_text(encoding="utf-8")
        bars = re.findall(r'<rect [^>]*height="([\d.]+)"[^>]*><title>([^<]+)</title>', svg)
        self.assertEqual(len(bars), len(MODELS) * len(TIERS))
        labels = {title: float(h) for h, title in bars}
        # 71 / 80 = 0.8875 prints 0.887 or 0.888 by float rounding; the label must match the exact value's print.
        self.assertIn(f"claude-haiku-5-5 medium: {71 / 80:.3f}", labels)
        self.assertIn("claude-opus-5-5 hard: 0.500", labels)
        self.assertIn("claude-opus-5-5 easy: 1.000", labels)
        # Heights scale with pass@1: hard opus (0.5) is half of easy opus (1.0).
        self.assertAlmostEqual(labels["claude-opus-5-5 hard: 0.500"] * 2, labels["claude-opus-5-5 easy: 1.000"], places=1)

    def test_brand_and_no_banned_effects(self):
        self.assertEqual(self.run_cli().returncode, 0)
        svg = self.out.read_text(encoding="utf-8")
        for token in ("#fdf8ee", "#D4900A", "Bricolage Grotesque", "DM Sans"):
            self.assertIn(token, svg)
        for banned in ("Gradient", "filter", "shadow"):
            self.assertNotIn(banned, svg)

    def test_check_passes_fresh_and_fails_on_a_broken_twin(self):
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.run_cli("--check").returncode, 0)
        self.out.write_bytes(self.out.read_bytes().replace(b"0.500", b"0.600", 1))
        r = self.run_cli("--check")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("CHECK FAIL", r.stdout)

    def test_missing_tier_exits_2(self):
        data = summary()
        del data["tiers"]["hard"]
        self.summary.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.run_cli().returncode, 2)


if __name__ == "__main__":
    unittest.main()
