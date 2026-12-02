"""Tests for evals/calibration.py. Each test builds a small manifest and run tree in a temp folder."""

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "calibration.py"
DIFFICULTY = Path(__file__).resolve().parents[2] / "environments" / "judge_c_construction" / "generator" / "difficulty.py"
_spec = importlib.util.spec_from_file_location("calibration", SCRIPT)
calibration = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(calibration)

MANIFEST = (
    "task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary\n"
    "T01-1,T01,Trade,public,0,easy,easy,0,4,no,c\n"
    "T01-2,T01,Trade,public,1,medium,medium,24,9,no,c\n"
    "T01-3,T01,Trade,public,2,hard,hard,40,20,yes,c\n"
    "T02-1,T02,Trade,public,3,hard,hard,25,20,yes,c\n"
    "T02-2,T02,Trade,holdout,private,easy,easy,9,private,private,c\n"
    "T02-3,T02,Trade,holdout,private,hard,hard,30,private,private,c\n"
)
PANEL = {
    "T01-1": [1.0, 1.0, 1.0],
    "T01-2": [1.0, 0.5, 1.0],
    "T01-3": [0.0, 0.0, 1.0],
    "T02-1": [1.0, 1.0, 0.0],
}
ACTUAL = {
    "T01-1": [1.0, 1.0, 1.0, 1.0, 1.0],
    "T01-2": [1.0, 1.0, 1.0, 1.0, 0.5],
    "T01-3": [1.0, 0.0, 0.0, 0.0, 0.0],
    "T02-1": [1.0, 1.0, 1.0, 0.0, 0.0],
}
HOLDOUT_PANEL = {"T02-2": [1.0, 1.0, 1.0], "T02-3": [1.0, 0.0, 0.0]}
HOLDOUT_ACTUAL = {"T02-2": [1.0, 1.0, 1.0, 1.0, 0.0], "T02-3": [0.0, 0.0, 0.0, 0.0, 1.0]}
FRACTION = {1.0: "1", 0.5: "1/2", 0.0: "0"}


def build(root, model, scores):
    status = {}
    for task, runs in scores.items():
        for i, score in enumerate(runs, 1):
            d = root / model / task / str(i)
            d.mkdir(parents=True, exist_ok=True)
            (d / "score.json").write_text(json.dumps({"task_id": task, "score": score, "fraction": FRACTION[score]}),
                                          encoding="utf-8")
            (d / "done.json").write_text("{}", encoding="utf-8")
            status[f"{model}/{task}/{i}"] = {"score": score, "state": "done", "attempts": 1}
    (root / "status.json").write_text(json.dumps(status), encoding="utf-8")
    return root


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.manifest = self.root / "manifest.csv"
        self.manifest.write_text(MANIFEST, encoding="utf-8")
        self.panel = build(self.root / "panel", calibration.PANEL_MODEL, PANEL)
        self.actual = build(self.root / "actual", calibration.FRONTIER_MODEL, ACTUAL)
        self.h_panel = build(self.root / "h_panel", calibration.PANEL_MODEL, HOLDOUT_PANEL)
        self.h_actual = build(self.root / "h_actual", calibration.FRONTIER_MODEL, HOLDOUT_ACTUAL)
        self.out = self.root / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *extra, out=None):
        args = [sys.executable, "-I", str(SCRIPT), "--manifest", str(self.manifest), "--panel", str(self.panel),
                "--actual", str(self.actual), "--holdout-panel", str(self.h_panel),
                "--holdout-actual", str(self.h_actual), "--out", str(out or self.out), *extra]
        return subprocess.run(args, capture_output=True, text=True)


class TestFormula(unittest.TestCase):
    def test_tier_cuts_match_difficulty_py(self):
        text = DIFFICULTY.read_text(encoding="utf-8")
        self.assertEqual(int(re.search(r"^MEDIUM_AT = (\d+)$", text, re.M).group(1)), calibration.MEDIUM_AT)
        self.assertEqual(int(re.search(r"^HARD_AT = (\d+)$", text, re.M).group(1)), calibration.HARD_AT)

    def test_feature_prior_maps_score_range_onto_band(self):
        prior = calibration.feature_prior
        self.assertEqual(prior("easy", 0, 54), Fraction("0.90"))
        self.assertEqual(prior("easy", 9, 54), Fraction("0.60"))
        self.assertEqual(prior("medium", 10, 54), Fraction("0.60"))
        self.assertEqual(prior("medium", 24, 54), Fraction("0.30"))
        self.assertEqual(prior("hard", 25, 54), Fraction("0.30"))
        self.assertEqual(prior("hard", 54, 54), Fraction("0.05"))
        self.assertEqual(prior("medium", 17, 54), Fraction("0.45"))

    def test_hard_range_of_one_score_takes_band_midpoint(self):
        self.assertEqual(calibration.feature_prior("hard", 25, 25), Fraction("0.175"))

    def test_score_outside_its_tier_is_refused(self):
        with self.assertRaises(ValueError):
            calibration.feature_prior("easy", 10, 54)

    def test_predict_is_equal_weight_mean(self):
        self.assertEqual(calibration.predict(Fraction(2, 3), Fraction("0.45")), Fraction(2, 3) / 2 + Fraction("0.225"))

    def test_spearman_and_mae(self):
        self.assertAlmostEqual(calibration.spearman([1, 2, 3], [1, 2, 3]), 1.0)
        self.assertAlmostEqual(calibration.spearman([1, 2, 3], [3, 2, 1]), -1.0)
        self.assertIsNone(calibration.spearman([1, 2, 3], [1, 1, 1]))
        self.assertAlmostEqual(calibration.mae([0.5, 1.0], [1.0, 1.0]), 0.25)


class TestRuns(Base):
    def test_pass_rate_counts_score_one_only(self):
        rates = calibration.pass_rates(self.panel, calibration.PANEL_MODEL)
        self.assertEqual(rates["T01-2"], Fraction(2, 3))
        self.assertEqual(rates["T01-3"], Fraction(1, 3))
        self.assertEqual(len(rates), 4)

    def test_rollout_not_done_is_refused(self):
        status = json.loads((self.panel / "status.json").read_text(encoding="utf-8"))
        status[f"{calibration.PANEL_MODEL}/T01-1/1"]["state"] = "void_infra"
        (self.panel / "status.json").write_text(json.dumps(status), encoding="utf-8")
        with self.assertRaises(calibration.RunError):
            calibration.pass_rates(self.panel, calibration.PANEL_MODEL)

    def test_wrong_task_id_is_refused(self):
        p = self.panel / calibration.PANEL_MODEL / "T01-1" / "1" / "score.json"
        p.write_text(json.dumps({"task_id": "T09-9", "score": 1.0, "fraction": "1"}), encoding="utf-8")
        with self.assertRaises(calibration.RunError):
            calibration.pass_rates(self.panel, calibration.PANEL_MODEL)


class TestCli(Base):
    def test_writes_report_with_exact_per_task_values(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        md = (self.out / "calibration.md").read_text(encoding="utf-8")
        # T01-2: panel 2/3, prior 0.30 (medium, score 24), predicted (2/3 + 0.30) / 2 = 0.483, actual 4/5.
        self.assertIn("| T01-2 | medium | 24 | 0.667 | 0.300 | 0.483 | 0.30 to 0.60 | yes | 0.800 |", md)
        # T01-1: panel 1, prior 0.90, predicted 0.950, outside easy 0.60 to 0.90.
        self.assertIn("| T01-1 | easy | 0 | 1.000 | 0.900 | 0.950 | 0.60 to 0.90 | no | 1.000 |", md)
        for task in PANEL:
            self.assertEqual(md.count(f"| {task} |"), 1, task)

    def test_holdout_shows_aggregates_only(self):
        self.assertEqual(self.run_cli().returncode, 0)
        md = (self.out / "calibration.md").read_text(encoding="utf-8")
        self.assertRegex(md, r"\| holdout \| 2 \| -?\d\.\d{3} \| \d\.\d{3} \| \d of 2 \|")
        for task in HOLDOUT_PANEL:
            self.assertNotIn(task, md)
        svg = (self.out / "calibration.svg").read_text(encoding="utf-8")
        for task in HOLDOUT_PANEL:
            self.assertNotIn(task, svg)

    def test_public_split_numbers(self):
        self.assertEqual(self.run_cli().returncode, 0)
        md = (self.out / "calibration.md").read_text(encoding="utf-8")
        rows = calibration.read_manifest(self.manifest)
        public = calibration.build_rows(rows, calibration.pass_rates(self.panel, calibration.PANEL_MODEL),
                                        calibration.pass_rates(self.actual, calibration.FRONTIER_MODEL), "public")
        pred = [float(r["predicted"]) for r in public]
        act = [float(r["actual"]) for r in public]
        rho, err = calibration.spearman(pred, act), calibration.mae(pred, act)
        self.assertIn(f"| public | 4 | {rho:.3f} | {err:.3f} |", md)

    def test_svg_has_one_point_per_public_task_and_brand(self):
        self.assertEqual(self.run_cli().returncode, 0)
        svg = (self.out / "calibration.svg").read_text(encoding="utf-8")
        self.assertEqual(svg.count("<circle"), len(PANEL))
        self.assertIn("#fdf8ee", svg)
        self.assertIn("#D4900A", svg)
        for banned in ("Gradient", "filter", "shadow"):
            self.assertNotIn(banned, svg)

    def test_output_is_deterministic(self):
        self.assertEqual(self.run_cli().returncode, 0)
        other = self.root / "out2"
        self.assertEqual(self.run_cli(out=other).returncode, 0)
        for name in ("calibration.md", "calibration.svg"):
            self.assertEqual((self.out / name).read_bytes(), (other / name).read_bytes(), name)

    def test_check_passes_on_fresh_output_and_fails_on_a_broken_twin(self):
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.run_cli("--check").returncode, 0)
        md = self.out / "calibration.md"
        md.write_bytes(md.read_bytes().replace(b"0.483", b"0.484", 1))
        r = self.run_cli("--check")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("calibration.md", r.stdout)

    def test_check_fails_when_an_output_is_missing(self):
        self.assertEqual(self.run_cli().returncode, 0)
        (self.out / "calibration.svg").unlink()
        self.assertEqual(self.run_cli("--check").returncode, 1)


if __name__ == "__main__":
    unittest.main()
