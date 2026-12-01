"""Tests for evals/v2/spike_summary.py. Each test builds a small spike run tree in a temp folder."""

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "spike_summary.py"
_spec = importlib.util.spec_from_file_location("spike_summary", SCRIPT)
spike = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spike)

MODELS = ("claude-haiku-5-5", "claude-opus-5-5")
TASKS = ("T11-1", "T11-2")
PLAN = {"id": "v2-spike", "rollouts": 2, "tasks": list(TASKS), "models": [{"key": m} for m in MODELS]}
MANIFEST = (
    "task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary\n"
    "T11-1,T11,Clock,public,0,medium,medium,24,25,yes,c\n"
    "T11-2,T11,Clock,public,0,hard,hard,53,28,yes,c\n"
)
COSTS = (
    "unit,template,model,rollouts,input_tok,output_tok,cache_tok,list_price_usd_equiv,actual_usd,wall_min,joseph_min\n"
    "V2-06,T11,claude-haiku-5-5,4,1,2,3,0.084730,0.000000,1.0,0\n"
    "V2-06,T11,claude-opus-5-5,4,1,2,3,2.170355,0.000000,1.0,0\n"
)
# (score, fraction, turns) per rollout.
ROLLOUTS = {
    ("claude-haiku-5-5", "T11-1"): [(1.0, "1", 31), (1.0, "1", 32)],
    ("claude-haiku-5-5", "T11-2"): [(1.0, "1", 41), (0.5, "1/2", 38)],
    ("claude-opus-5-5", "T11-1"): [(1.0, "1", 29), (1.0, "1", 33)],
    ("claude-opus-5-5", "T11-2"): [(1.0, "1", 43), (1.0, "1", 39)],
}

TOP_KEYS = {"plan", "pass_rule", "rollouts_per_task", "inputs_sha256", "inputs_files", "tasks", "rollouts", "passes", "voids", "retries", "list_price_usd_total", "models", "kill_gate"}
MODEL_KEYS = {"n", "passes", "mean_score", "list_price_usd", "tasks"}
CELL_KEYS = {"n", "passes", "mean_score", "turns_min", "turns_max"}
GATE_KEYS = {"opus_hard_max", "opus_hard_mean", "haiku_mean", "opus_mean", "opus_hard_ok", "haiku_below_opus", "pass"}


def build(root, rollouts=ROLLOUTS, *, states=None, attempts=None):
    """Write score.json, usage.json, status.json and costs.csv under root; return root."""
    states = states or {}
    attempts = attempts or {}
    status = {}
    for (model, task), runs in rollouts.items():
        for i, (score, fraction, turns) in enumerate(runs, 1):
            key = f"{model}/{task}/{i}"
            d = root / model / task / str(i)
            d.mkdir(parents=True, exist_ok=True)
            (d / "score.json").write_text(json.dumps({"task_id": task, "score": score, "fraction": fraction}), encoding="utf-8")
            (d / "usage.json").write_text(json.dumps({"num_turns": turns, "wall_s": 1.5}), encoding="utf-8")
            (d / "tools.jsonl").write_text('{"tool": "api_get", "arg_keys": ["path"]}\n', encoding="utf-8")
            state = states.get(key, "done")
            status[key] = {"template": "T11", "score": score if state == "done" else None, "state": state, "attempts": attempts.get(key, 1)}
    (root / "status.json").write_text(json.dumps(status), encoding="utf-8")
    (root / "costs.csv").write_text(COSTS, encoding="utf-8")
    return root


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.runs = build(self.tmp / "runs")
        self.plan = self.tmp / "spike-plan.json"
        self.plan.write_text(json.dumps(PLAN), encoding="utf-8")
        self.manifest = self.tmp / "task-manifest.csv"
        self.manifest.write_text(MANIFEST, encoding="utf-8")
        self.out = self.tmp / "out"

    def tearDown(self):
        self._tmp.cleanup()

    def summary(self, runs=None):
        return spike.build_summary(runs or self.runs, self.plan, self.manifest)

    def cli(self, *extra):
        args = [sys.executable, "-I", str(SCRIPT), "--runs-root", str(self.runs), "--plan", str(self.plan), "--manifest", str(self.manifest), "--out-dir", str(self.out), *extra]
        return subprocess.run(args, capture_output=True, text=True)


class TestSummary(Base):
    def test_exact_key_whitelist(self):
        s = self.summary()
        self.assertEqual(set(s), TOP_KEYS)
        self.assertEqual(set(s["models"]), set(MODELS))
        for m in MODELS:
            self.assertEqual(set(s["models"][m]), MODEL_KEYS)
            self.assertEqual(set(s["models"][m]["tasks"]), set(TASKS))
            for t in TASKS:
                self.assertEqual(set(s["models"][m]["tasks"][t]), CELL_KEYS)
        self.assertEqual(set(s["tasks"]), set(TASKS))
        self.assertEqual(set(s["tasks"]["T11-1"]), {"tier", "seed"})
        self.assertEqual(set(s["kill_gate"]), GATE_KEYS)

    def test_counts_turns_and_prices(self):
        s = self.summary()
        self.assertEqual(s["rollouts"], 8)
        self.assertEqual(s["passes"], 7)
        self.assertEqual((s["voids"], s["retries"]), (0, 0))
        self.assertEqual(s["tasks"]["T11-2"], {"tier": "hard", "seed": 0})
        cell = s["models"]["claude-haiku-5-5"]["tasks"]["T11-2"]
        self.assertEqual(cell, {"n": 2, "passes": 1, "mean_score": 0.75, "turns_min": 38, "turns_max": 41})
        self.assertEqual(s["models"]["claude-haiku-5-5"]["list_price_usd"], 0.08)
        self.assertEqual(s["models"]["claude-opus-5-5"]["list_price_usd"], 2.17)
        self.assertEqual(s["list_price_usd_total"], 2.26)

    def test_kill_gate(self):
        g = self.summary()["kill_gate"]
        self.assertEqual(g["opus_hard_max"], 0.5)
        self.assertEqual(g["opus_hard_mean"], 1.0)
        self.assertFalse(g["opus_hard_ok"])
        self.assertTrue(g["haiku_below_opus"])
        self.assertFalse(g["pass"])

    def test_inputs_hash_matches_the_documented_algorithm(self):
        s = self.summary()
        names = sorted(p.relative_to(self.runs).as_posix() for p in self.runs.rglob("*") if p.is_file() and p.name in {"score.json", "usage.json"})
        names = sorted(names + ["costs.csv", "status.json"])
        lines = "".join(f"{f}\0{hashlib.sha256((self.runs / f).read_bytes()).hexdigest()}\n" for f in names)
        self.assertEqual(s["inputs_sha256"], hashlib.sha256(lines.encode()).hexdigest())
        self.assertEqual(s["inputs_files"], len(names))

    def test_wrong_rollout_count_is_an_error(self):
        runs = dict(ROLLOUTS)
        runs[("claude-opus-5-5", "T11-1")] = [(1.0, "1", 29)]
        root = build(self.tmp / "short", runs)
        with self.assertRaisesRegex(spike.SummaryError, "claude-opus-5-5/T11-1 has 1 rollouts, needs exactly 2"):
            self.summary(root)

    def test_fraction_mismatch_is_an_error(self):
        runs = dict(ROLLOUTS)
        runs[("claude-opus-5-5", "T11-2")] = [(1.0, "1/2", 43), (1.0, "1", 39)]
        root = build(self.tmp / "frac", runs)
        with self.assertRaisesRegex(spike.SummaryError, "fraction 1/2 disagrees with score 1.0"):
            self.summary(root)

    def test_void_state_counts_as_a_void_and_not_a_pass(self):
        root = build(self.tmp / "void", states={"claude-opus-5-5/T11-2/1": "void_infra"}, attempts={"claude-opus-5-5/T11-2/2": 2})
        s = self.summary(root)
        self.assertEqual(s["voids"], 1)
        self.assertEqual(s["retries"], 1)
        self.assertEqual(s["passes"], 6)
        cell = s["models"]["claude-opus-5-5"]["tasks"]["T11-2"]
        self.assertEqual((cell["n"], cell["passes"], cell["turns_min"], cell["turns_max"]), (2, 1, 39, 39))

    def test_model_outside_the_plan_is_an_error(self):
        runs = dict(ROLLOUTS)
        runs[("claude-sonnet-5-5", "T11-1")] = [(1.0, "1", 30), (1.0, "1", 30)]
        root = build(self.tmp / "extra", runs)
        with self.assertRaisesRegex(spike.SummaryError, "claude-sonnet-5-5"):
            self.summary(root)

    def test_costs_rollouts_must_match(self):
        root = build(self.tmp / "costs")
        (root / "costs.csv").write_text(COSTS.replace("claude-opus-5-5,4", "claude-opus-5-5,5"), encoding="utf-8")
        with self.assertRaisesRegex(spike.SummaryError, "costs.csv"):
            self.summary(root)

    def test_markdown_blocks(self):
        md = spike.render_markdown(self.summary())
        for name in ("table", "cost"):
            self.assertIn(f"<!-- spike:{name} -->", md)
            self.assertIn(f"<!-- /spike:{name} -->", md)
        self.assertIn("| claude-haiku-5-5 | T11-2 | hard | 2 | 1 | 0.75 | 38-41 |", md)
        self.assertIn("2.26", md)


class TestCli(Base):
    def test_write_then_check_passes_and_drift_fails(self):
        w = self.cli()
        self.assertEqual(w.returncode, 0, w.stdout + w.stderr)
        self.assertTrue((self.out / "spike-summary.json").is_file())
        self.assertTrue((self.out / "spike-summary.md").is_file())
        c = self.cli("--check")
        self.assertEqual(c.returncode, 0, c.stdout)
        self.assertIn("CHECK PASS", c.stdout)
        (self.out / "spike-summary.md").write_text("edited\n", encoding="utf-8")
        d = self.cli("--check")
        self.assertEqual(d.returncode, 1, d.stdout)
        self.assertIn("DRIFT spike-summary.md", d.stdout)

    def test_error_exits_2(self):
        (self.runs / "status.json").write_text("{}", encoding="utf-8")
        r = self.cli()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("ERROR", r.stdout)


if __name__ == "__main__":
    unittest.main()
