"""Tests for evals/body_fields.py. They need judge_c_construction, so run them through its uv project:

uv run --project environments/judge_c_construction python -I -m unittest discover -s evals/tests -p "test_body_fields.py" -v
"""

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "body_fields.py"
FIXTURES = HERE / "fixtures" / "transcripts"
HAVE_APP = importlib.util.find_spec("judge_c_construction") is not None

if HAVE_APP:
    _spec = importlib.util.spec_from_file_location("body_fields", SCRIPT)
    body_fields = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(body_fields)

HEADER = "model,task,rollout,score,route,posts,posts_with_undeclared,undeclared_keys"


def post_line():
    return json.dumps({"tool": "api_post", "arg_keys": ["body", "path"], "status": "ok"}) + "\n"


@unittest.skipUnless(HAVE_APP, "judge_c_construction is not installed in this interpreter")
class TestBodyFields(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.kept, self.runs, self.out = tmp / "kept", tmp / "runs", tmp / "out.csv"
        self.place("U-full-claude-haiku-5-5-T08-2-1-20261128-100000", "rollout-b-old.jsonl")
        self.place("U-full-claude-haiku-5-5-T08-2-1-20261128-110000", "rollout-a.jsonl")
        self.place("U-full-claude-opus-5-5-T08-2-1-20261128-110500", None)
        self.place("U-other-claude-opus-5-5-T08-2-1-20261128-130000", "rollout-b-old.jsonl")
        self.rollout("claude-haiku-5-5", 0.5, "1/2", 3)
        self.rollout("claude-opus-5-5", 1.0, "1", 0)
        status = {"claude-haiku-5-5/T08-2/1": {"state": "done"}, "claude-opus-5-5/T08-2/1": {"state": "done"}}
        (self.runs / "status.json").write_text(json.dumps(status), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def place(self, name, fixture):
        raw = self.kept / name / "raw"
        raw.mkdir(parents=True)
        dest = raw / "transcript.jsonl"
        if fixture:
            shutil.copyfile(FIXTURES / fixture, dest)
        else:
            dest.write_text(json.dumps({"type": "system", "subtype": "init"}) + "\n", encoding="utf-8")

    def rollout(self, model, score, fraction, posts):
        d = self.runs / model / "T08-2" / "1"
        d.mkdir(parents=True)
        (d / "score.json").write_text(json.dumps({"task_id": "T08-2", "score": score, "fraction": fraction}), encoding="utf-8")
        get = json.dumps({"tool": "api_get", "arg_keys": ["path"], "status": "ok"}) + "\n"
        (d / "tools.jsonl").write_text(json.dumps({"server_log": "x", "calls": posts + 1}) + "\n" + get + post_line() * posts, encoding="utf-8")

    def cli(self):
        cmd = [sys.executable, "-I", str(SCRIPT), "--transcripts", str(self.kept), "--runs-root", str(self.runs), "--out", str(self.out)]
        return subprocess.run(cmd, capture_output=True, text=True)

    def test_routes_and_declared_fields_come_from_app_main(self):
        routes = body_fields.route_models()
        self.assertEqual(routes, {"/notes": "NoteBody", "/rfis": "RfiBody", "/rfis/{id}/close": "CloseBody", "/submittals/{id}/action": "ActionBody"})
        fields = body_fields.declared_fields()
        self.assertEqual(fields["NoteBody"], {"cites", "to_party", "subject", "body"})
        self.assertNotIn("recipient", fields["NoteBody"])

    def test_posts_parse_object_and_string_bodies_and_drop_repeated_tool_use_ids(self):
        posts = body_fields.posts_in(FIXTURES / "rollout-a.jsonl")
        self.assertEqual([p[0] for p in posts], ["/notes", "/notes", "/submittals/7/action"])
        self.assertEqual(sorted(posts[1][1]), ["cites", "recipient", "subject"])

    def test_csv_rows_use_the_latest_stamp_and_hold_no_paths(self):
        r = self.cli()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = self.out.read_text(encoding="utf-8")
        self.assertEqual(text.splitlines(), [
            HEADER,
            "claude-haiku-5-5,T08-2,1,0.5,/notes,2,1,recipient",
            "claude-haiku-5-5,T08-2,1,0.5,/submittals/{id}/action,1,1,extra",
            "claude-opus-5-5,T08-2,1,1.0,none,0,0,",
        ])
        self.assertNotIn(str(self.kept.parent), text)
        self.assertNotIn("kept", text)

    def test_a_post_count_that_differs_from_tools_jsonl_exits_1(self):
        (self.runs / "claude-haiku-5-5" / "T08-2" / "1" / "tools.jsonl").write_text(post_line() * 2, encoding="utf-8")
        r = self.cli()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("COUNT-MISMATCH claude-haiku-5-5/T08-2/1", r.stdout)
        self.assertFalse(self.out.exists())

    def test_the_older_stamp_alone_would_trip_the_count_guard(self):
        shutil.rmtree(self.kept / "U-full-claude-haiku-5-5-T08-2-1-20261128-110000")
        r = self.cli()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("COUNT-MISMATCH", r.stdout)

    def write_transcript(self, inputs):
        lines = [json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": "mcp__judgec__api_post", "input": inp}]}}) for i, inp in enumerate(inputs)]
        path = self.kept / "U-full-claude-opus-5-5-T08-2-1-20261128-120000" / "raw"
        path.mkdir(parents=True)
        (path / "transcript.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        tools = self.runs / "claude-opus-5-5" / "T08-2" / "1" / "tools.jsonl"
        tools.write_text(post_line() * len(inputs), encoding="utf-8")

    def test_an_unparseable_body_exits_1(self):
        self.write_transcript([{"path": "/notes", "body": "{not json"}])
        r = self.cli()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("BAD-BODY claude-opus-5-5/T08-2/1", r.stdout)
        self.assertFalse(self.out.exists())

    def test_a_post_to_an_unmatched_route_exits_1(self):
        self.write_transcript([{"path": "/memos", "body": {"subject": "x"}}])
        r = self.cli()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("UNMATCHED-ROUTE claude-opus-5-5/T08-2/1 /memos", r.stdout)
        self.assertFalse(self.out.exists())

    def test_a_rollout_with_no_transcript_exits_1(self):
        shutil.rmtree(self.kept / "U-full-claude-opus-5-5-T08-2-1-20261128-110500")
        r = self.cli()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("NO-TRANSCRIPT claude-opus-5-5/T08-2/1", r.stdout)


if __name__ == "__main__":
    unittest.main()
