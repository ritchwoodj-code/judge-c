"""Tests for evals/summarize.py. Each test builds a small run tree in a temp folder."""

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "summarize.py"
_spec = importlib.util.spec_from_file_location("summarize", SCRIPT)
summarize = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(summarize)

MANIFEST = (
    "task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary\n"
    "T01-1,T01,Trade,public,0,easy,easy,5,11,no,c\n"
    "T08-2,T08,Trade,public,1,hard,hard,50,20,yes,c\n"
    "T08-9,T08,Trade,holdout,private,easy,easy,5,private,private,c\n"
)
MODELS = ("claude-haiku-5-5", "claude-opus-5-5")
# Scores per (model, task): five rollouts each.
SCORES = {
    ("claude-haiku-5-5", "T01-1"): [1.0, 1.0, 1.0, 1.0, 1.0],
    ("claude-haiku-5-5", "T08-2"): [1.0, 0.5, 0.0, 0.5, 1.0],
    ("claude-opus-5-5", "T01-1"): [1.0, 1.0, 1.0, 1.0, 0.75],
    ("claude-opus-5-5", "T08-2"): [0.0, 0.0, 0.0, 0.0, 0.0],
}
FRACTION = {1.0: "1", 0.5: "1/2", 0.0: "0", 0.75: "3/4"}


def build(root, scores=SCORES, *, attempts=True, before=True):
    """Write score.json, usage.json and status files for scores under root; return root."""
    status = {}
    for (model, task), runs in scores.items():
        for i, score in enumerate(runs, 1):
            d = root / model / task / str(i)
            d.mkdir(parents=True, exist_ok=True)
            (d / "score.json").write_text(json.dumps({"task_id": task, "score": score, "fraction": FRACTION[score]}), encoding="utf-8")
            (d / "tools.jsonl").write_text('{"tool": "api_get", "arg_keys": ["path"]}\n', encoding="utf-8")
            status[f"{model}/{task}/{i}"] = {"template": task[:3], "score": score, "state": "done", "attempts": 1}
    if attempts:
        for n, wall in ((1, 0.25), (2, 0.5)):
            a = root / "claude-opus-5-5" / "T01-1" / "2" / "attempts" / str(n)
            a.mkdir(parents=True, exist_ok=True)
            (a / "usage.json").write_text(json.dumps({"input_tokens": None, "output_tokens": None, "wall_s": wall}), encoding="utf-8")
    (root / "status.json").write_text(json.dumps(status), encoding="utf-8")
    if before:
        old = json.loads(json.dumps(status))
        last = sorted(old)[-1]
        old[last] = {"template": last.split("/")[1][:3], "score": None, "state": "void_infra", "attempts": 0}
        (root / "status.before-void-rerun-x.json").write_text(json.dumps(old), encoding="utf-8")
    return root


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.runs = build(self.tmp / "runs")
        self.manifest = self.tmp / "task-manifest.csv"
        self.manifest.write_text(MANIFEST, encoding="utf-8")
        self.out = self.tmp / "out"

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *args):
        cmd = [sys.executable, "-I", str(SCRIPT), "--runs-root", str(self.runs), "--manifest", str(self.manifest), "--out-dir", str(self.out), *args]
        return subprocess.run(cmd, capture_output=True, text=True)


class TestSummary(Base):
    def test_model_view_uses_the_score_equals_one_rule(self):
        s = summarize.build_summary(self.runs, self.manifest)
        h = s["models"]["claude-haiku-5-5"]
        self.assertEqual((h["n"], h["passes"]), (10, 7))
        self.assertEqual(h["pass_at_1"], 0.7)
        self.assertEqual(h["pass_at_5"], 1.0)
        self.assertEqual(h["mean_reward"], 0.8)
        o = s["models"]["claude-opus-5-5"]
        self.assertEqual((o["n"], o["passes"], o["pass_at_1"], o["pass_at_5"], o["mean_reward"]), (10, 4, 0.4, 0.5, 0.475))

    def test_unbiased_pass_at_k(self):
        self.assertEqual(summarize.pass_at_k(5, 0, 5), 0.0)
        self.assertEqual(summarize.pass_at_k(5, 1, 5), 1.0)
        self.assertAlmostEqual(summarize.pass_at_k(5, 2, 1), 0.4)
        self.assertAlmostEqual(summarize.pass_at_k(5, 1, 2), 0.4)

    def test_template_tier_and_t08_excluded_views(self):
        s = summarize.build_summary(self.runs, self.manifest)
        self.assertEqual(s["templates"]["T08"]["claude-haiku-5-5"]["passes"], 2)
        self.assertEqual(s["templates"]["T01"]["claude-opus-5-5"]["passes"], 4)
        self.assertEqual(s["tiers"]["hard"]["claude-haiku-5-5"]["passes"], 2)
        self.assertEqual(s["tiers"]["easy"]["claude-opus-5-5"]["n"], 5)
        self.assertNotIn("hard", s["tiers_excluding_T08"])
        self.assertEqual(s["tiers_excluding_T08"]["easy"]["claude-haiku-5-5"]["passes"], 5)

    def test_infra_counts_archived_attempts_and_reruns(self):
        inf = summarize.build_summary(self.runs, self.manifest)["infra"]
        self.assertEqual(inf["rollouts"], 20)
        self.assertEqual(inf["archived_attempts"], 2)
        self.assertEqual(inf["archived_attempts_null_tokens"], 2)
        self.assertEqual(inf["rollouts_with_archived_attempts"], 1)
        self.assertEqual(inf["archived_attempts_max_wall_s"], 0.5)
        self.assertEqual(inf["reruns_after_fault"], 1)
        self.assertEqual(inf["reruns_by_prior_state"], {"void_infra": 1})

    def test_inputs_sha256_covers_score_status_and_attempt_usage_files_only(self):
        files = sorted(p for p in self.runs.rglob("*") if p.is_file() and (p.name == "score.json" or re.fullmatch(r"status[^/]*\.json", p.name) or (p.name == "usage.json" and p.parent.parent.name == "attempts")))
        lines = "".join(f"{p.relative_to(self.runs).as_posix()}\0{hashlib.sha256(p.read_bytes()).hexdigest()}\n" for p in files)
        s = summarize.build_summary(self.runs, self.manifest)
        self.assertEqual(s["inputs_sha256"], hashlib.sha256(lines.encode()).hexdigest())
        self.assertEqual(s["inputs_files"], 24)

    def test_fraction_that_disagrees_with_score_is_an_error(self):
        p = self.runs / "claude-haiku-5-5" / "T01-1" / "1" / "score.json"
        p.write_text(json.dumps({"score": 1.0, "fraction": "19/20"}), encoding="utf-8")
        with self.assertRaisesRegex(summarize.SummaryError, "fraction"):
            summarize.build_summary(self.runs, self.manifest)

    def test_a_task_without_exactly_five_rollouts_is_an_error(self):
        for name in ("score.json", "tools.jsonl"):
            (self.runs / "claude-opus-5-5" / "T08-2" / "5" / name).unlink()
        (self.runs / "claude-opus-5-5" / "T08-2" / "5").rmdir()
        with self.assertRaisesRegex(summarize.SummaryError, "5 rollouts"):
            summarize.build_summary(self.runs, self.manifest)

    def test_status_score_that_disagrees_with_score_json_is_an_error(self):
        st = json.loads((self.runs / "status.json").read_text(encoding="utf-8"))
        st["claude-opus-5-5/T08-2/1"]["score"] = 1
        (self.runs / "status.json").write_text(json.dumps(st), encoding="utf-8")
        with self.assertRaisesRegex(summarize.SummaryError, "status"):
            summarize.build_summary(self.runs, self.manifest)

    def test_markdown_has_the_four_named_blocks_and_links_summary_json_on_every_number_line(self):
        md = summarize.render_markdown(summarize.build_summary(self.runs, self.manifest))
        for name in ("models", "templates", "tiers", "infra"):
            block = re.search(rf"<!-- results:{name} -->\n(.*?)<!-- /results:{name} -->", md, re.S)
            self.assertIsNotNone(block, name)
            for line in block.group(1).splitlines():
                if re.search(r"(?<![A-Za-z0-9_.\-/:])\d", line):
                    self.assertIn(summarize.SUMMARY_URL, line, line)
        self.assertIn("| claude-haiku-5-5 | 10 | 7 | 0.7 | 1.0 | 0.8 |", md)


class TestCli(Base):
    def test_public_mode_writes_summary_json_and_md_and_check_passes(self):
        r = self.cli()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.out / "summary.json").is_file())
        self.assertTrue((self.out / "summary.md").is_file())
        self.assertFalse((self.out / "holdout-summary.json").exists())
        self.assertEqual(self.cli("--check").returncode, 0)

    def test_check_exits_1_on_drift(self):
        self.assertEqual(self.cli().returncode, 0)
        p = self.runs / "claude-opus-5-5" / "T08-2" / "1" / "score.json"
        p.write_text(json.dumps({"task_id": "T08-2", "score": 1.0, "fraction": "1"}), encoding="utf-8")
        st = json.loads((self.runs / "status.json").read_text(encoding="utf-8"))
        st["claude-opus-5-5/T08-2/1"]["score"] = 1.0
        (self.runs / "status.json").write_text(json.dumps(st), encoding="utf-8")
        r = self.cli("--check")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("DRIFT", r.stdout)

    def test_check_exits_1_when_summary_md_is_edited(self):
        self.assertEqual(self.cli().returncode, 0)
        md = self.out / "summary.md"
        md.write_text(md.read_text(encoding="utf-8") + "extra\n", encoding="utf-8")
        self.assertEqual(self.cli("--check").returncode, 1)

    def test_a_null_score_or_a_missing_key_exits_2_with_a_message(self):
        p = self.runs / "claude-haiku-5-5" / "T01-1" / "1" / "score.json"
        for doc in ({"score": None, "fraction": "1"}, {"fraction": "1"}):
            p.write_text(json.dumps(doc), encoding="utf-8")
            r = self.cli()
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("ERROR", r.stdout)
            self.assertNotIn("Traceback", r.stderr)

    def test_an_error_exits_2(self):
        (self.runs / "claude-haiku-5-5" / "T01-1" / "1" / "score.json").write_text(json.dumps({"score": 1.0, "fraction": "1/2"}), encoding="utf-8")
        self.assertEqual(self.cli().returncode, 2)


class TestHoldout(Base):
    def setUp(self):
        super().setUp()
        scores = {(m, "T08-9"): [1.0, 1.0, 0.5, 1.0, 1.0] for m in MODELS}
        self.hold = build(self.tmp / "private-holdout-root", scores, attempts=False)

    def test_holdout_mode_writes_only_the_whitelisted_aggregate(self):
        r = self.cli("--holdout-root", str(self.hold))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["holdout-summary.json"])
        text = (self.out / "holdout-summary.json").read_text(encoding="utf-8")
        h = json.loads(text)
        self.assertEqual(set(h), {"tasks", "rollouts_per_task", "reruns_after_fault", "models"})
        self.assertEqual((h["tasks"], h["rollouts_per_task"], h["reruns_after_fault"]), (1, 5, 1))
        for m in MODELS:
            self.assertEqual(set(h["models"][m]), {"n", "passes", "pass_at_1", "mean_reward"})
            self.assertEqual((h["models"][m]["n"], h["models"][m]["passes"]), (5, 4))
        self.assertNotRegex(text, r"T\d\d-\d")
        self.assertNotIn("private-holdout-root", text)
        self.assertNotIn("seed", text)
        self.assertNotIn(self.tmp.as_posix()[:3], text)

    def test_holdout_check_detects_drift(self):
        self.assertEqual(self.cli("--holdout-root", str(self.hold)).returncode, 0)
        self.assertEqual(self.cli("--holdout-root", str(self.hold), "--check").returncode, 0)
        (self.out / "holdout-summary.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.cli("--holdout-root", str(self.hold), "--check").returncode, 1)


if __name__ == "__main__":
    unittest.main()
