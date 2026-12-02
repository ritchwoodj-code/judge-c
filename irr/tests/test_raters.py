"""Tests for irr/raters.py with SYNTHETIC notes and fake model calls. No test reaches a real model."""

import json
import re

import pytest

from conftest import load

raters = load("irr/raters.py", "irr_raters_under_test")
PACKET = {"task_id": "T01-1", "template": "T01", "prompt": "SYNTHETIC prompt", "truth": {"conflicts": [["104", 1, 0]]},
          "correct_party": "SYNTHETIC GC", "required_action": "revise the access-panel count", "lookups": {}}
REPLY = {"note": "N01", **{f"c{k}": {"value": k % 2, "rule": f"C{k}.1", "reason": f"SYNTHETIC {k}"} for k in range(1, 6)}}
FAKE_KEY = "SYNTHETIC-KEY-1234567890"


def test_prompt_is_identical_for_both_raters_and_carries_the_rules():
    rules = "SYNTHETIC RULES TEXT\nG1. one answer"
    a = raters.build_prompt(rules, "N01", "SYNTHETIC note", PACKET)
    b = raters.build_prompt(rules, "N01", "SYNTHETIC note", PACKET)
    assert a == b
    assert rules in a and "SYNTHETIC note" in a and '"correct_party": "SYNTHETIC GC"' in a


def test_prompt_shows_integer_values_in_the_reply_shape():
    text = raters.build_prompt("SYNTHETIC RULES", "N01", "SYNTHETIC note", PACKET)
    assert '"c1": {"value": 0, ' in text
    assert '"value": "' not in text


def test_prompt_never_names_a_model():
    text = raters.build_prompt("SYNTHETIC RULES", "N01", "SYNTHETIC note", PACKET).lower()
    for word in ("claude", "sonnet", "gemini", "haiku", "opus"):
        assert word not in text


def test_parse_reads_a_fenced_json_reply():
    got = raters.parse_reply("Here you go.\n```json\n" + json.dumps(REPLY) + "\n```\n", "N01")
    assert got["c2"] == {"value": 0, "rule": "C2.1", "reason": "SYNTHETIC 2"}


@pytest.mark.parametrize("bad", [{**REPLY, "c3": {"value": 2, "rule": "C3.1", "reason": "x"}},
                                 {k: v for k, v in REPLY.items() if k != "c5"},
                                 {**REPLY, "note": "N09"}])
def test_parse_refuses_a_bad_reply(bad):
    with pytest.raises(raters.ReplyError):
        raters.parse_reply(json.dumps(bad), "N01")


def test_judge_a_command_has_no_tools_and_pins_the_model():
    cmd = raters.claude_command()
    assert cmd[cmd.index("--model") + 1] == "claude-sonnet-5-5"
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "-p" in cmd and "--strict-mcp-config" in cmd and "--no-session-persistence" in cmd
    assert cmd[cmd.index("--output-format") + 1] == "json"


def test_judge_a_reads_result_and_cost():
    out = json.dumps({"type": "result", "subtype": "success", "result": json.dumps(REPLY),
                      "total_cost_usd": 0.0123, "usage": {"input_tokens": 10, "output_tokens": 20}})
    text, meta = raters.read_claude_output(out)
    assert json.loads(text)["note"] == "N01"
    assert meta == {"served_model": "claude-sonnet-5-5", "cost_usd": 0.0123, "input_tokens": 10, "output_tokens": 20}


@pytest.mark.parametrize("status", [404, 429, 503])
def test_judge_b_falls_back_when_the_first_model_is_unavailable(status):
    calls = []

    def post(url, body, key):
        calls.append(body["model"])
        if body["model"] == "gemini-3.8-flash":
            return status, {"error": {"message": "unavailable"}}
        return 200, {"model": body["model"], "choices": [{"message": {"content": json.dumps(REPLY)}}],
                     "usage": {"prompt_tokens": 7, "completion_tokens": 9}}

    text, meta = raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post)
    assert calls == ["gemini-3.8-flash", "gemini-3.6-flash"]
    assert meta["served_model"] == "gemini-3.6-flash" and meta["fallback"] is True
    assert meta["input_tokens"] == 7 and meta["output_tokens"] == 9
    assert json.loads(text)["note"] == "N01"


def test_judge_b_sends_the_same_prompt_at_temperature_zero():
    seen = {}

    def post(url, body, key):
        seen.update(url=url, body=body)
        return 200, {"model": body["model"], "choices": [{"message": {"content": "{}"}}], "usage": {}}

    raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post)
    assert seen["url"] == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    assert seen["body"]["messages"] == [{"role": "user", "content": "SYNTHETIC prompt"}]
    assert seen["body"]["temperature"] == 0


def test_judge_b_error_never_echoes_the_key():
    def post(url, body, key):
        return 400, {"error": {"message": f"bad key {key}"}}

    with pytest.raises(raters.ReplyError) as err:
        raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post)
    assert FAKE_KEY not in str(err.value)


def test_run_writes_the_rater_file_in_rater_j_shape(tmp_path):
    packets = tmp_path / "packets.json"
    packets.write_text(json.dumps({"N01": PACKET}), encoding="utf-8")
    sheet = tmp_path / "sheet.csv"
    sheet.write_text("note,task_id,note_text,c1,c2,c3,c4,c5\nN01,T01-1,SYNTHETIC note,,,,,\n", encoding="utf-8")
    rules = tmp_path / "rules.md"
    rules.write_text("SYNTHETIC RULES", encoding="utf-8")
    out = tmp_path / "rater-a.json"

    def model(prompt):
        return json.dumps(REPLY), {"served_model": "fake", "cost_usd": 0.01, "input_tokens": 1, "output_tokens": 2}

    code = raters.run("A", ["N01"], sheet, packets, rules, out, model, usage_dir=tmp_path / "usage")
    assert code == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["rater"] == "A" and doc["grades"][0]["note"] == "N01"
    assert doc["calls"][0]["served_model"] == "fake"
    assert raters.run("A", ["N01"], sheet, packets, rules, out, model, usage_dir=tmp_path / "usage") == 2


def write_inputs(tmp_path):
    packets = tmp_path / "packets.json"
    packets.write_text(json.dumps({"N01": PACKET}), encoding="utf-8")
    sheet = tmp_path / "sheet.csv"
    sheet.write_text("note,task_id,note_text,c1,c2,c3,c4,c5\nN01,T01-1,SYNTHETIC note,,,,,\n", encoding="utf-8")
    rules = tmp_path / "rules.md"
    rules.write_text("SYNTHETIC RULES", encoding="utf-8")
    return sheet, packets, rules


def test_run_keeps_cost_and_tokens_out_of_the_public_grade_file(tmp_path, capsys):
    sheet, packets, rules = write_inputs(tmp_path)
    out = tmp_path / "grades" / "rater-a.json"
    usage = tmp_path / "usage"

    def model(prompt):
        return json.dumps(REPLY), {"served_model": "fake", "cost_usd": 0.0123, "input_tokens": 321,
                                   "output_tokens": 654}

    assert raters.run("A", ["N01"], sheet, packets, rules, out, model, usage_dir=usage) == 0
    text = out.read_text(encoding="utf-8")
    assert "fake" in text and "N01" in text
    for word in ("cost_usd", "input_tokens", "output_tokens", "0.0123", "321", "654"):
        assert word not in text
    side = json.loads((usage / "rater-a.json").read_text(encoding="utf-8"))
    assert side["calls"] == [{"note": "N01", "served_model": "fake", "cost_usd": 0.0123, "input_tokens": 321,
                              "output_tokens": 654}]
    assert side["summary"] == {"tokens": 975, "cost_usd": 0.0123}


def test_run_stdout_names_only_the_note_count_and_models(tmp_path, capsys):
    sheet, packets, rules = write_inputs(tmp_path)

    def model(prompt):
        return json.dumps(REPLY), {"served_model": "fake", "cost_usd": 0.0123, "input_tokens": 321,
                                   "output_tokens": 654}

    assert raters.run("A", ["N01"], sheet, packets, rules, tmp_path / "rater-a.json", model,
                      usage_dir=tmp_path / "usage") == 0
    out = capsys.readouterr().out
    assert out == "RATER A: 1 notes, models ['fake']\n"
    assert not re.search(r"cost|tokens?\b|usage|0\.0123|975|321|654", out, re.I)


def legacy_file(path):
    grades = [{"note": "N01", "task_id": "T01-1", **raters.parse_reply(json.dumps(REPLY), "N01")}]
    calls = [{"note": "N01", "served_model": "fake", "fallback": True, "cost_usd": 0.5, "input_tokens": 1500,
              "output_tokens": 2500}]
    path.write_text(json.dumps({"rater": "B", "rules": "r.md", "grades": grades, "calls": calls}, indent=1) + "\n",
                    encoding="utf-8")
    return grades


def test_strip_removes_cost_and_tokens_and_keeps_grades_identical(tmp_path):
    path = tmp_path / "rater-b.json"
    grades = legacy_file(path)
    usage = tmp_path / "usage"
    assert raters.strip(path, usage) == 0
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["grades"] == grades and doc["rater"] == "B" and doc["rules"] == "r.md"
    assert doc["calls"] == [{"note": "N01", "served_model": "fake", "fallback": True}]
    side = json.loads((usage / "rater-b.json").read_text(encoding="utf-8"))
    assert side["calls"][0]["cost_usd"] == 0.5 and side["calls"][0]["input_tokens"] == 1500
    before = path.read_bytes()
    assert raters.strip(path, usage) == 0
    assert path.read_bytes() == before


def test_strip_refuses_to_clobber_a_different_sidecar(tmp_path):
    path = tmp_path / "rater-b.json"
    legacy_file(path)
    usage = tmp_path / "usage"
    usage.mkdir()
    (usage / "rater-b.json").write_text('{"calls": []}', encoding="utf-8")
    before = path.read_bytes()
    assert raters.strip(path, usage) == 2
    assert path.read_bytes() == before


def test_main_strip_mode_needs_no_rater_or_notes(tmp_path):
    path = tmp_path / "rater-b.json"
    legacy_file(path)
    assert raters.main(["--strip", str(path), "--usage-dir", str(tmp_path / "usage")]) == 0
    assert "cost_usd" not in path.read_text(encoding="utf-8")


def test_strip_stdout_names_no_cost_tokens_or_usage(tmp_path, capsys):
    path = tmp_path / "rater-b.json"
    legacy_file(path)
    assert raters.strip(path, tmp_path / "usage") == 0
    out = capsys.readouterr().out
    assert out.startswith("STRIP rater-b.json: 1 calls")
    assert not re.search(r"cost|tokens?\b|usage", out, re.I)


def guard_inputs(tmp_path):
    """Inputs in tmp_path plus an allowlist that names the tmp folder, so the guard can pass on fixtures."""
    sheet, packets, rules = write_inputs(tmp_path)
    rel = tmp_path.resolve().relative_to(raters.REPO).as_posix()
    allow = tmp_path / "allow.txt"
    allow.write_text(f"README.md\n{rel}/**\n", encoding="utf-8")
    return sheet, packets, rules, allow


def test_judge_b_sends_files_inside_the_public_allowlist(tmp_path):
    sheet, packets, rules, allow = guard_inputs(tmp_path)
    sent = []

    def model(prompt):
        sent.append(prompt)
        return json.dumps(REPLY), {"served_model": "fake", "fallback": False}

    assert raters.run("B", ["N01"], sheet, packets, rules, tmp_path / "rater-b.json", model,
                      usage_dir=tmp_path / "usage", allowlist=allow) == 0
    assert len(sent) == 1


@pytest.mark.parametrize("which", ["sheet", "packets", "rules"])
def test_judge_b_refuses_any_input_outside_the_public_allowlist(tmp_path, capsys, which):
    sheet, packets, rules, allow = guard_inputs(tmp_path)
    inputs = {"sheet": sheet, "packets": packets, "rules": rules}
    rel = tmp_path.resolve().relative_to(raters.REPO).as_posix()
    allow.write_text("README.md\n" + "".join(f"{rel}/{p.name}\n" for k, p in inputs.items() if k != which),
                     encoding="utf-8")
    sent = []

    def model(prompt):
        sent.append(prompt)
        return json.dumps(REPLY), {"served_model": "fake", "fallback": False}

    out = tmp_path / "rater-b.json"
    assert raters.run("B", ["N01"], sheet, packets, rules, out, model, usage_dir=tmp_path / "usage",
                      allowlist=allow) == 2
    assert sent == [] and not out.exists()
    err = capsys.readouterr().err
    assert "outside the public allowlist" in err and inputs[which].name in err


def test_judge_b_refuses_a_file_outside_the_repo(tmp_path):
    sheet, packets, rules, allow = guard_inputs(tmp_path)
    outside = raters.REPO.parent / "not-in-repo.md"
    assert raters.outside_allowlist([outside], allow) == [str(outside)]


@pytest.mark.skipif(not raters.ALLOWLIST.exists(),
                    reason="ops/release-allowlist.txt is private; the public tree holds only allowlisted files")
def test_judge_b_guard_reads_the_real_allowlist_by_default():
    real = [raters.REPO / "irr" / "sample" / "sheet.csv", raters.REPO / "irr" / "sample" / "packets.json",
            raters.REPO / "irr" / "rules" / "joseph-rule-set.md"]
    assert raters.outside_allowlist(real) == []
    assert raters.outside_allowlist([raters.REPO / "ops" / "checklist.json"]) == ["ops/checklist.json"]


def test_judge_a_skips_the_allowlist_guard(tmp_path):
    sheet, packets, rules, allow = guard_inputs(tmp_path)
    allow.write_text("README.md\n", encoding="utf-8")

    def model(prompt):
        return json.dumps(REPLY), {"served_model": "fake"}

    assert raters.run("A", ["N01"], sheet, packets, rules, tmp_path / "rater-a.json", model,
                      usage_dir=tmp_path / "usage", allowlist=allow) == 0


def test_judge_b_reads_an_error_body_that_is_a_list():
    def post(url, body, key):
        return 429, [{"error": {"code": 429, "message": f"quota for {key}"}}]

    with pytest.raises(raters.ReplyError) as err:
        raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post)
    assert "HTTP 429" in str(err.value) and "quota" in str(err.value)
    assert FAKE_KEY not in str(err.value)
