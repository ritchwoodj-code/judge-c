"""C2 Unit 6 tests for evals/summarize.py: several run roots, harness labels, partial models, doc sync and the
Gemini pilot report. Each test builds small run trees in a temp folder, except the byte-identity test, which
runs --check over the committed evals/runs/full tree."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "summarize.py"
REPO = SCRIPT.parents[1]
_spec = importlib.util.spec_from_file_location("summarize_c2", SCRIPT)
summarize = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(summarize)

MANIFEST = (
    "task_id,template,trade,split,seed,tier,difficulty,difficulty_score,oracle_calls,long_horizon,canary\n"
    "T01-1,T01,Trade,public,0,easy,easy,5,11,no,c\n"
    "T08-2,T08,Trade,public,1,hard,hard,50,20,yes,c\n"
)
LABELS = {"models": [
    {"key": "claude-haiku-5-5", "harness": "claude", "harness_label": "Claude Code headless with MCP tools", "harness_short": "Claude Code"},
    {"key": "gemini-3.8-flash", "harness": "openai", "harness_label": "vf-run null harness via OpenAI-compatible endpoint", "harness_short": "vf-run"},
]}
FRACTION = {1.0: "1", 0.5: "1/2", 0.0: "0"}


def tree(root, scores, *, fraction=True, usage=None):
    """score.json and status.json for {(model, task): [scores]}; Gemini traces carry no fraction."""
    status = {}
    for (model, task), runs in scores.items():
        for i, score in enumerate(runs, 1):
            d = root / model / task / str(i)
            d.mkdir(parents=True, exist_ok=True)
            doc = {"task_id": task, "score": score}
            if fraction:
                doc["fraction"] = FRACTION[score]
            (d / "score.json").write_text(json.dumps(doc), encoding="utf-8")
            (d / "done.json").write_text("{}\n", encoding="utf-8")
            if usage:
                (d / "usage.json").write_text(json.dumps(usage(model, task, i)), encoding="utf-8")
            status[f"{model}/{task}/{i}"] = {"template": task[:3], "score": score, "state": "done", "attempts": 1}
    (root / "status.json").write_text(json.dumps(status), encoding="utf-8")
    return root


CLAUDE = {("claude-haiku-5-5", "T01-1"): [1.0] * 5, ("claude-haiku-5-5", "T08-2"): [1.0, 0.5, 0.0, 0.5, 1.0]}
GEMINI_PARTIAL = {("gemini-3.8-flash", "T01-1"): [1.0, 0.0, 1.0]}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.manifest = self.tmp / "task-manifest.csv"
        self.manifest.write_text(MANIFEST, encoding="utf-8")
        self.models = self.tmp / "models.json"
        self.models.write_text(json.dumps(LABELS), encoding="utf-8")
        self.claude = tree(self.tmp / "full", CLAUDE)
        self.gemini = tree(self.tmp / "full-gemini", GEMINI_PARTIAL, fraction=False)
        self.out = self.tmp / "out"

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *args):
        cmd = [sys.executable, "-I", str(SCRIPT), "--manifest", str(self.manifest), "--models", str(self.models),
               "--out-dir", str(self.out), *args]
        return subprocess.run(cmd, capture_output=True, text=True)

    def both(self):
        return summarize.build_summary([self.claude, self.gemini], self.manifest, summarize.load_labels(self.models))


class TestRoots(Base):
    def test_runs_root_repeats_and_merges_the_models_of_each_root(self):
        r = self.cli("--runs-root", str(self.claude), "--runs-root", str(self.gemini))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        s = json.loads((self.out / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(list(s["models"]), ["claude-haiku-5-5", "gemini-3.8-flash"])

    def test_a_model_in_two_roots_is_an_error(self):
        dup = tree(self.tmp / "dup", {("claude-haiku-5-5", "T01-1"): [1.0] * 5})
        with self.assertRaisesRegex(summarize.SummaryError, "claude-haiku-5-5 .*two run roots"):
            summarize.build_summary([self.claude, dup], self.manifest, summarize.load_labels(self.models))


class TestLabels(Base):
    def test_mixed_harnesses_label_every_model_header_and_add_a_harness_column(self):
        md = summarize.render_markdown(self.both())
        self.assertIn("| Model | Harness | Rollouts | Passes | `pass_at_1` | `pass_at_5` | `mean_reward` | Source |", md)
        self.assertIn("| claude-haiku-5-5 | Claude Code headless with MCP tools | 10 |", md)
        for header in ("claude-haiku-5-5 (Claude Code)", "gemini-3.8-flash (vf-run)"):
            self.assertIn(f"| Template | claude-haiku-5-5 (Claude Code) | gemini-3.8-flash (vf-run) | Source |", md)
            self.assertIn(header, md)

    def test_a_partial_model_reports_n_and_complete_false_with_pass_at_5_n_a(self):
        s = self.both()
        g = s["models"]["gemini-3.8-flash"]
        self.assertEqual((g["n"], g["passes"], g["complete"], g["pass_at_5"]), (3, 2, False, None))
        self.assertEqual(g["harness"], "vf-run")
        self.assertTrue(s["models"]["claude-haiku-5-5"]["complete"])
        md = summarize.render_markdown(s)
        self.assertRegex(md, r"\| gemini-3\.8-flash \| vf-run null harness via OpenAI-compatible endpoint \| 3 \| 2 \| 0\.667 \| n/a \|")

    def test_a_claude_model_still_needs_exactly_5_rollouts_and_a_fraction(self):
        short = tree(self.tmp / "short", {("claude-haiku-5-5", "T01-1"): [1.0] * 4})
        with self.assertRaisesRegex(summarize.SummaryError, "needs exactly 5 rollouts"):
            summarize.build_summary([short], self.manifest, summarize.load_labels(self.models))
        nofrac = tree(self.tmp / "nofrac", {("claude-haiku-5-5", "T01-1"): [1.0] * 5}, fraction=False)
        with self.assertRaises(KeyError):
            summarize.build_summary([nofrac], self.manifest, summarize.load_labels(self.models))

    def test_a_vf_run_model_has_at_most_5_rollouts_per_task(self):
        six = tree(self.tmp / "six", {("gemini-3.8-flash", "T01-1"): [1.0] * 6}, fraction=False)
        with self.assertRaisesRegex(summarize.SummaryError, "at most 5"):
            summarize.build_summary([six], self.manifest, summarize.load_labels(self.models))

    def test_a_claude_only_summary_carries_no_harness_label(self):
        s = summarize.build_summary([self.claude], self.manifest, summarize.load_labels(self.models))
        md = summarize.render_markdown(s)
        self.assertNotIn("Harness", md)
        self.assertNotIn("(Claude Code)", md)
        self.assertNotIn("complete", json.dumps(s))
        self.assertIn("| Model | Rollouts | Passes |", md)

    def test_build_holdout_carries_the_labels_when_harnesses_mix(self):
        h = summarize.build_holdout([self.claude, self.gemini], summarize.load_labels(self.models))
        self.assertEqual(h["models"]["gemini-3.8-flash"]["harness"], "vf-run")
        self.assertEqual(h["models"]["claude-haiku-5-5"]["harness"], "Claude Code")
        self.assertEqual((h["models"]["gemini-3.8-flash"]["n"], h["models"]["gemini-3.8-flash"]["complete"]), (3, False))
        solo = summarize.build_holdout([self.claude], summarize.load_labels(self.models))
        self.assertNotIn("harness", solo["models"]["claude-haiku-5-5"])


class TestQuotaStop(Base):
    def test_a_vf_run_rollout_folder_without_done_json_is_skipped_with_its_pending_status(self):
        root = tree(self.tmp / "quota", {("gemini-3.8-flash", "T01-1"): [1.0]}, fraction=False)
        stopped = root / "gemini-3.8-flash" / "T01-1" / "2"
        stopped.mkdir()
        (stopped / "requests.jsonl").write_text('{"status": 429}\n', encoding="utf-8")
        (stopped / "usage.json").write_text('{"input_tokens": 5}', encoding="utf-8")
        status = json.loads((root / "status.json").read_text(encoding="utf-8"))
        status["gemini-3.8-flash/T01-1/2"] = {"state": "pending", "attempts": 0, "score": None}
        (root / "status.json").write_text(json.dumps(status), encoding="utf-8")
        s = summarize.build_summary([self.claude, root], self.manifest, summarize.load_labels(self.models))
        g = s["models"]["gemini-3.8-flash"]
        self.assertEqual((g["n"], g["complete"]), (1, False))

    def test_a_claude_rollout_folder_without_score_json_is_still_an_error(self):
        broken = tree(self.tmp / "broken", CLAUDE)
        (broken / "claude-haiku-5-5" / "T01-1" / "6").mkdir()
        with self.assertRaisesRegex(summarize.SummaryError, "has no score.json"):
            summarize.build_summary([broken], self.manifest, summarize.load_labels(self.models))


class TestClaudeOnlyBytes(unittest.TestCase):
    def test_check_over_the_committed_run_tree_is_byte_identical_to_summary_md_and_json(self):
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), "--check"], capture_output=True, text=True, cwd=REPO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("CHECK PASS files=2 drift=0", r.stdout)


DOC = "# Doc\n\nIntro line.\n\n<!-- results:models -->\nold models\n<!-- /results:models -->\n\nMiddle.\n\n" \
      "<!-- results:templates -->\nold\n<!-- /results:templates -->\n<!-- results:tiers -->\nold\n<!-- /results:tiers -->\n" \
      "<!-- results:infra -->\nold\n<!-- /results:infra -->\nTail.\n"


class TestSyncDocs(Base):
    def test_sync_docs_copies_every_results_block_from_summary_md_and_check_passes(self):
        doc = self.tmp / "README.md"
        doc.write_text(DOC, encoding="utf-8")
        r = self.cli("--runs-root", str(self.claude), "--sync-docs", str(doc))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = doc.read_text(encoding="utf-8")
        md = (self.out / "summary.md").read_text(encoding="utf-8")
        for name in summarize.BLOCKS:
            self.assertEqual(summarize.block(text, name), summarize.block(md, name), name)
        self.assertTrue(text.startswith("# Doc\n\nIntro line.\n\n") and "\nMiddle.\n" in text and text.endswith("Tail.\n"))
        self.assertNotIn("old models", text)
        ok = self.cli("--runs-root", str(self.claude), "--sync-docs", str(doc), "--check")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertIn("CHECK PASS files=3 drift=0", ok.stdout)

    def test_check_with_sync_docs_exits_1_when_a_doc_block_drifts(self):
        doc = self.tmp / "REPORT.md"
        doc.write_text(DOC, encoding="utf-8")
        self.cli("--runs-root", str(self.claude), "--sync-docs", str(doc))
        doc.write_text(doc.read_text(encoding="utf-8").replace("| claude-haiku-5-5 | 10 |", "| claude-haiku-5-5 | 11 |"), encoding="utf-8")
        r = self.cli("--runs-root", str(self.claude), "--sync-docs", str(doc), "--check")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("DRIFT REPORT.md", r.stdout)

    def test_a_doc_without_a_results_block_exits_2(self):
        doc = self.tmp / "README.md"
        doc.write_text("# Doc\n\nNo blocks.\n", encoding="utf-8")
        r = self.cli("--runs-root", str(self.claude), "--sync-docs", str(doc))
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("results:models", r.stdout)


def pilot_usage(model, task, i):
    return {"input_tokens": 100000 + i, "output_tokens": 8000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 2000,
            "num_turns": 20, "wall_s": 300.0 + i, "requests": 20 + i, "proxy_wait_ms": 5000 if i == 1 else 0}


class TestPilot(Base):
    def make_pilot(self):
        root = tree(self.tmp / "gemini-pilot", {("gemini-3.8-flash", "T02-2"): [1.0, 0.0], ("gemini-3.8-flash", "T01-3"): [0.0]},
                    fraction=False, usage=pilot_usage)
        lines = [{"status": 200, "upstream_tries": 1, "retries_429": 0, "retries_5xx": 0, "quota_id": None, "quota_per_day": False}] * 18 \
            + [{"status": 200, "upstream_tries": 2, "retries_429": 0, "retries_5xx": 1, "quota_id": None, "quota_per_day": False},
               {"status": 200, "upstream_tries": 2, "retries_429": 1, "retries_5xx": 0, "quota_id": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "quota_per_day": False}]
        (root / "gemini-3.8-flash" / "T02-2" / "1" / "requests.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        a = root / "gemini-3.8-flash" / "T01-3" / "1" / "attempts" / "1"
        a.mkdir(parents=True)
        (a / "audit.txt").write_text("# m\nVOID: the trace has 1 errors: 503\n", encoding="utf-8")
        (a / "usage.json").write_text(json.dumps({**pilot_usage("g", "t", 9), "requests": 4}), encoding="utf-8")
        return root

    def test_pilot_root_writes_gemini_pilot_json_with_rates_projection_and_verdict(self):
        root = self.make_pilot()
        r = self.cli("--pilot-root", str(root), "--rpd", "1000")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        p = json.loads((self.out / "gemini-pilot.json").read_text(encoding="utf-8"))
        self.assertEqual(p["rollouts_done"], 3)
        self.assertEqual(p["requests_per_rollout"]["mean"], 21.33)
        self.assertEqual(p["requests_total"], 68, "the archived VOID attempt's 4 requests count too")
        self.assertEqual(p["tokens_per_rollout"]["output_mean"], 8000.0)
        self.assertEqual(p["retries"]["requests_logged"], 20)
        self.assertEqual(p["retries"]["share_5xx_retry"], 0.05)
        self.assertEqual(p["retries"]["share_429_retry"], 0.05)
        self.assertEqual(p["voids"], 1)
        self.assertEqual(p["wall_s"]["max"], 302.0)
        self.assertEqual(p["quotas"]["quota_ids"], ["GenerateRequestsPerMinutePerProjectPerModel-FreeTier"])
        self.assertEqual(p["quotas"]["daily_exhausted"], False)
        proj = p["projection"]
        # The 3 done rollouts used 21, 22 and 21 requests, a mean of 64 / 3.
        # 250 rollouts at that mean is 5,333.3 requests; 5% more makes 5,600; at 1,000 RPD that is 5.6 days.
        self.assertEqual((proj["requests_needed"], proj["projected_days"], proj["verdict"]), (5600, 5.6, "FITS"))
        self.assertEqual(p["fallback"]["switch_to_fallback"], True, "a VOID after proxy retries switches to the fallback")

    def test_pilot_verdict_is_does_not_fit_over_7_days_and_unknown_without_rpd(self):
        root = self.make_pilot()
        self.assertEqual(self.cli("--pilot-root", str(root), "--rpd", "500").returncode, 0)
        p = json.loads((self.out / "gemini-pilot.json").read_text(encoding="utf-8"))
        self.assertEqual((p["projection"]["projected_days"], p["projection"]["verdict"]), (11.2, "DOES_NOT_FIT"))
        self.assertEqual(self.cli("--pilot-root", str(root)).returncode, 0)
        p = json.loads((self.out / "gemini-pilot.json").read_text(encoding="utf-8"))
        self.assertEqual((p["projection"]["projected_days"], p["projection"]["verdict"]), (None, "UNKNOWN"))


if __name__ == "__main__":
    unittest.main()
