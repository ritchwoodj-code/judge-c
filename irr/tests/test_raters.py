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


def write_three(tmp_path):
    packets = tmp_path / "packets.json"
    packets.write_text(json.dumps({n: PACKET for n in ("N01", "N02", "N03")}), encoding="utf-8")
    sheet = tmp_path / "sheet.csv"
    sheet.write_text("note,task_id,note_text,c1,c2,c3,c4,c5\n" + "".join(
        f"{n},T01-1,SYNTHETIC note {n},,,,,\n" for n in ("N01", "N02", "N03")), encoding="utf-8")
    rules = tmp_path / "rules.md"
    rules.write_text("SYNTHETIC RULES", encoding="utf-8")
    return sheet, packets, rules


def quota_model(fail_after):
    """A model that answers fail_after times, then raises the quota error a free tier gives."""
    seen = []

    def model(prompt):
        if len(seen) >= fail_after:
            raise raters.ReplyError("Judge B got HTTP 429 from SYNTHETIC-model: quota")
        note = re.search(r"N0\d", prompt.split("SYNTHETIC note ")[-1]).group(0)
        seen.append(note)
        return json.dumps({**REPLY, "note": note}), {"served_model": "fake", "cost_usd": 0.0, "input_tokens": 1,
                                                     "output_tokens": 2}
    return model, seen


def test_a_quota_stop_keeps_finished_notes_privately_and_writes_no_grade_file(tmp_path, capsys):
    sheet, packets, rules = write_three(tmp_path)
    out, usage = tmp_path / "grades" / "rater-b.json", tmp_path / "usage"
    model, seen = quota_model(2)
    assert raters.run("A", ["all"], sheet, packets, rules, out, model, usage_dir=usage) == 2
    assert not out.exists()
    partial = json.loads((usage / "rater-b.partial.json").read_text(encoding="utf-8"))
    assert [g["note"] for g in partial["grades"]] == ["N01", "N02"]
    assert "2 of 3 notes saved" in capsys.readouterr().err


def test_a_rerun_resumes_after_the_saved_notes_and_matches_one_straight_run(tmp_path):
    sheet, packets, rules = write_three(tmp_path)
    out, usage = tmp_path / "grades" / "rater-b.json", tmp_path / "usage"
    first, _ = quota_model(2)
    assert raters.run("A", ["all"], sheet, packets, rules, out, first, usage_dir=usage) == 2
    second, seen = quota_model(5)
    assert raters.run("A", ["all"], sheet, packets, rules, out, second, usage_dir=usage) == 0
    assert seen == ["N03"]
    assert not (usage / "rater-b.partial.json").exists()
    straight_out, straight_usage = tmp_path / "straight" / "rater-b.json", tmp_path / "su"
    third, _ = quota_model(5)
    assert raters.run("A", ["all"], sheet, packets, rules, straight_out, third, usage_dir=straight_usage) == 0
    assert out.read_text(encoding="utf-8") == straight_out.read_text(encoding="utf-8")
    side = json.loads((usage / "rater-b.json").read_text(encoding="utf-8"))
    assert [c["note"] for c in side["calls"]] == ["N01", "N02", "N03"]


@pytest.mark.parametrize("exc", [TimeoutError("The read operation timed out"),
                                 __import__("urllib.error").error.URLError("SYNTHETIC connection reset")])
def test_judge_b_network_failure_is_a_reply_error_so_finished_notes_are_saved(monkeypatch, exc):
    def urlopen(req, timeout):
        raise exc

    monkeypatch.setattr(raters.urllib.request, "urlopen", urlopen)
    with pytest.raises(raters.ReplyError) as err:
        raters.http_post("https://SYNTHETIC.invalid", {"model": "m"}, FAKE_KEY)
    assert "network" in str(err.value) and FAKE_KEY not in str(err.value)


def test_judge_b_waits_and_retries_when_every_model_is_overloaded():
    calls, waits = [], []

    def post(url, body, key):
        calls.append(body["model"])
        if len(calls) <= 4:
            return 503, {"error": {"message": "high demand"}}
        return 200, {"model": body["model"], "choices": [{"message": {"content": json.dumps(REPLY)}}],
                     "usage": {}}

    text, meta = raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, sleep=waits.append)
    assert calls == ["gemini-3.8-flash", "gemini-3.6-flash"] * 2 + ["gemini-3.8-flash"]
    assert waits == list(raters.OVERLOAD_WAITS[:2]) and json.loads(text)["note"] == "N01"


def test_judge_b_gives_up_after_the_last_overload_wait():
    waits = []

    def post(url, body, key):
        return 503, {"error": {"message": "high demand"}}

    with pytest.raises(raters.ReplyError) as err:
        raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, sleep=waits.append)
    assert "HTTP 503" in str(err.value) and waits == list(raters.OVERLOAD_WAITS)


def test_judge_b_never_waits_on_a_quota_error():
    waits = []

    def post(url, body, key):
        return 429, {"error": {"message": "quota"}}

    with pytest.raises(raters.ReplyError):
        raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, sleep=waits.append)
    assert waits == []


def test_each_finished_note_is_saved_before_the_next_call(tmp_path):
    sheet, packets, rules = write_three(tmp_path)
    out, usage = tmp_path / "grades" / "rater-b.json", tmp_path / "usage"
    inner, _ = quota_model(5)
    saved_counts = []

    def model(prompt):
        partial = usage / "rater-b.partial.json"
        saved_counts.append(len(json.loads(partial.read_text(encoding="utf-8"))["grades"]) if partial.exists() else 0)
        return inner(prompt)

    assert raters.run("A", ["all"], sheet, packets, rules, out, model, usage_dir=usage) == 0
    assert saved_counts == [0, 1, 2]


def test_judge_b_waits_when_the_first_model_is_overloaded_and_the_last_is_out_of_quota():
    calls, waits = [], []

    def post(url, body, key):
        calls.append(body["model"])
        if body["model"] == "gemini-3.6-flash":
            return 429, {"error": {"message": "quota"}}
        if len(calls) < 5:
            return 503, {"error": {"message": "high demand"}}
        return 200, {"model": body["model"], "choices": [{"message": {"content": json.dumps(REPLY)}}], "usage": {}}

    text, meta = raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, sleep=waits.append)
    # 3.6 is out of quota after its first 429, so later passes skip it.
    assert calls == ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.8-flash", "gemini-3.8-flash"]
    assert "gemini-3.6-flash" not in calls[2:]
    assert waits and meta["served_model"] == "gemini-3.8-flash"


def test_judge_b_skips_a_model_that_is_out_of_quota_in_later_passes():
    calls, waits = [], []

    def post(url, body, key):
        calls.append(body["model"])
        return (429 if body["model"] == "gemini-3.8-flash" else 503), {"error": {"message": "x"}}

    with pytest.raises(raters.ReplyError) as err:
        raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, sleep=waits.append)
    assert calls == ["gemini-3.8-flash"] + ["gemini-3.6-flash"] * (len(raters.OVERLOAD_WAITS) + 1)
    assert "gemini-3.8-flash: HTTP 429" in str(err.value) and "gemini-3.6-flash: HTTP 503" in str(err.value)


def test_judge_b_full_overload_makes_one_call_per_model_per_pass():
    calls = []

    def post(url, body, key):
        calls.append(body["model"])
        return 503, {"error": {"message": "high demand"}}

    with pytest.raises(raters.ReplyError):
        raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, sleep=lambda s: None)
    assert len(calls) == len(raters.JUDGE_B_MODELS) * (len(raters.OVERLOAD_WAITS) + 1)


def test_write_json_replaces_atomically_and_leaves_no_temp_file(tmp_path, monkeypatch):
    target = tmp_path / "p.json"
    raters.write_json(target, {"a": 1})
    replaced = []
    real = raters.os.replace
    monkeypatch.setattr(raters.os, "replace", lambda s, d: (replaced.append((s, d)), real(s, d)))
    raters.write_json(target, {"a": 2})
    assert json.loads(target.read_text(encoding="utf-8")) == {"a": 2}
    assert len(replaced) == 1 and str(replaced[0][1]) == str(target)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["p.json"]


def test_judge_b_records_the_paid_list_price_from_tokens():
    def post(url, body, key):
        return 200, {"model": body["model"], "choices": [{"message": {"content": json.dumps(REPLY)}}],
                     "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 1_000_000}}

    _, meta = raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post)
    assert meta["cost_usd"] == pytest.approx(0.75 + 3.75)
    _, meta = raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, models=("gemini-2.5-flash",))
    assert meta["cost_usd"] == pytest.approx(0.30 + 2.50)


def test_main_accepts_the_stable_model_as_a_pin():
    assert "gemini-2.5-flash" in raters.PINNABLE_MODELS
    assert "gemini-2.5-flash" not in raters.JUDGE_B_MODELS


def test_judge_b_pinned_to_one_model_never_falls_back():
    calls = []

    def post(url, body, key):
        calls.append(body["model"])
        return 503, {"error": {"message": "high demand"}}

    with pytest.raises(raters.ReplyError):
        raters.call_gemini("SYNTHETIC prompt", FAKE_KEY, post=post, sleep=lambda s: None, models=("gemini-3.6-flash",))
    assert set(calls) == {"gemini-3.6-flash"}


def test_main_rejects_a_judge_b_model_outside_the_known_list(capsys):
    assert raters.main(["--rater", "B", "--notes", "all", "--out", "x.json", "--model", "gemini-9-ultra"]) == 2


# rubric v2: task data in the prompt, a prompt-size cap, real provenance and the public-task check.
DATA = {"tables": {"rooms": {"columns": ["id", "room_no"], "rows": [[3, "103"], [9, "209"]]}},
        "files": {"specs/SYNTHETIC_spec.txt": "Part 2 SYNTHETIC spec line\n"}}
V1_N01_PROMPT_SHA256 = "3b3810adde98eba56004324c5214266af9aa9b2df9844b0533f76d7d30dc056e"


def test_v1_prompt_for_n01_is_byte_identical():
    import csv
    import hashlib

    irr = raters.REPO / "irr"
    with (irr / "sample" / "sheet.csv").open(encoding="utf-8-sig", newline="") as fh:
        text = {r["note"]: r["note_text"] for r in csv.DictReader(fh)}["N01"]
    packet = json.loads((irr / "sample" / "packets.json").read_text(encoding="utf-8"))["N01"]
    rules = (irr / "rules" / "joseph-rule-set.md").read_text(encoding="utf-8")
    prompt = raters.build_prompt(rules, "N01", text, packet)
    assert hashlib.sha256(prompt.encode("utf-8")).hexdigest() == V1_N01_PROMPT_SHA256


def test_task_data_renders_after_the_packet_and_never_inside_the_json():
    packet = {**PACKET, "data": DATA}
    a = raters.build_prompt("SYNTHETIC RULES", "N01", "SYNTHETIC note", packet)
    b = raters.build_prompt("SYNTHETIC RULES", "N01", "SYNTHETIC note", packet)
    assert a == b and packet["data"] == DATA
    head, rest = a.split("=== GRADING PACKET (JSON) ===\n", 1)
    dump, after = rest.split("\n\n=== TASK DATA ===\n", 1)
    assert json.loads(dump) == PACKET
    block = after.split("\n\n=== NOTE N01 ===", 1)[0]
    assert block == ("-- table rooms (id, room_no)\n[3,\"103\"]\n[9,\"209\"]\n"
                     "-- file specs/SYNTHETIC_spec.txt\nPart 2 SYNTHETIC spec line")
    assert raters.build_prompt("SYNTHETIC RULES", "N01", "SYNTHETIC note", PACKET).count("=== TASK DATA ===") == 0


def write_v2_inputs(tmp_path, packets_doc, manifest_rows="T01-1,T01,public,0,easy\n"):
    sheet, packets, rules = write_inputs(tmp_path)
    packets.write_text(json.dumps(packets_doc), encoding="utf-8")
    sheet.write_text("note,task_id,note_text,c1,c2,c3,c4,c5\n" + "".join(
        f"{n},{p['task_id']},SYNTHETIC note {n},,,,,\n" for n, p in packets_doc.items()), encoding="utf-8")
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("task_id,template,split,seed,tier\n" + manifest_rows, encoding="utf-8")
    return sheet, packets, rules, manifest


def counting_model(sent):
    def model(prompt):
        note = re.search(r"=== NOTE (N\d+) ===", prompt).group(1)
        sent.append(note)
        return json.dumps({**REPLY, "note": note}), {"served_model": "fake", "fallback": False}
    return model


def test_run_refuses_every_prompt_over_the_cap_before_the_first_call(tmp_path, capsys):
    big = {**PACKET, "data": {"tables": {}, "files": {"big.txt": "x" * raters.MAX_PROMPT_CHARS}}}
    sheet, packets, rules, manifest = write_v2_inputs(tmp_path, {"N01": PACKET, "N02": big, "N03": big})
    sent, out = [], tmp_path / "rater-a-v2.json"
    assert raters.run("A", ["all"], sheet, packets, rules, out, counting_model(sent), usage_dir=tmp_path / "usage",
                      manifest=manifest) == 2
    err = capsys.readouterr().err
    assert sent == [] and not out.exists()
    assert "N02, N03" in err and "N01" not in err and str(raters.MAX_PROMPT_CHARS) in err


def test_run_records_the_real_rules_and_packets_paths(tmp_path):
    sheet, packets, rules, manifest = write_v2_inputs(tmp_path, {"N01": {**PACKET, "data": DATA}})
    v2_rules = tmp_path / "joseph-rule-set-v2.md"
    v2_rules.write_text("SYNTHETIC RULES v2", encoding="utf-8")
    out = tmp_path / "rater-a-v2.json"
    assert raters.run("A", ["N01"], sheet, packets, v2_rules, out, counting_model([]), usage_dir=tmp_path / "usage",
                      manifest=manifest) == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    rel = tmp_path.resolve().relative_to(raters.REPO).as_posix()
    assert doc["rules"] == f"{rel}/joseph-rule-set-v2.md" and doc["packets"] == f"{rel}/packets.json"


def test_a_v1_rerun_still_records_the_v1_rules_path(tmp_path):
    sheet, packets, _rules = write_inputs(tmp_path)
    out = tmp_path / "rater-a.json"
    assert raters.run("A", ["N01"], sheet, packets, raters.REPO / "irr" / "rules" / "joseph-rule-set.md", out,
                      counting_model([]), usage_dir=tmp_path / "usage") == 0
    assert json.loads(out.read_text(encoding="utf-8"))["rules"] == "irr/rules/joseph-rule-set.md"


@pytest.mark.parametrize("rater", ["A", "B"])
@pytest.mark.parametrize("rows", ["T01-1,T01,holdout,private,easy\n", ""])
def test_run_refuses_data_from_a_task_that_is_not_public(tmp_path, capsys, rater, rows):
    sheet, packets, rules, manifest = write_v2_inputs(tmp_path, {"N01": {**PACKET, "data": DATA}}, rows)
    rel = tmp_path.resolve().relative_to(raters.REPO).as_posix()
    allow = tmp_path / "allow.txt"
    allow.write_text(f"{rel}/**\n", encoding="utf-8")
    sent, out = [], tmp_path / "rater-v2.json"
    assert raters.run(rater, ["N01"], sheet, packets, rules, out, counting_model(sent), usage_dir=tmp_path / "usage",
                      allowlist=allow, manifest=manifest) == 2
    err = capsys.readouterr().err
    assert sent == [] and not out.exists()
    assert "public" in err and "T01-1" not in err


def test_run_sends_data_from_a_public_task_and_skips_the_check_without_data(tmp_path):
    sheet, packets, rules, manifest = write_v2_inputs(
        tmp_path, {"N01": {**PACKET, "data": DATA}, "N02": {**PACKET, "task_id": "T09-9"}})
    sent = []
    assert raters.run("A", ["all"], sheet, packets, rules, tmp_path / "rater-a-v2.json", counting_model(sent),
                      usage_dir=tmp_path / "usage", manifest=manifest) == 0
    assert sent == ["N01", "N02"]


def test_main_passes_the_manifest_flag_to_run(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(raters, "run", lambda *a, **kw: seen.update(kw) or 0)
    manifest = tmp_path / "SYNTHETIC-manifest.csv"
    assert raters.main(["--rater", "A", "--notes", "N01", "--out", str(tmp_path / "x.json"),
                        "--manifest", str(manifest)]) == 0
    assert seen["manifest"] == manifest
    assert raters.main(["--rater", "A", "--notes", "N01", "--out", str(tmp_path / "x.json")]) == 0
    assert seen["manifest"] == raters.REPO / "evals" / "task-manifest.csv"
