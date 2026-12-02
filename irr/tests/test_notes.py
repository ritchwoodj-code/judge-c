"""Tests for irr/notes.py on SYNTHETIC transcripts."""

import json

from conftest import load

notes = load("irr/notes.py", "irr_notes_under_test")


def manifest(tmp):
    path = tmp / "manifest.csv"
    path.write_text("task_id,split,tier\nT01-1,public,easy\nT02-2,public,medium\nT09-9,holdout,hard\n", encoding="utf-8")
    return path


def transcript(d, events):
    (d / "raw").mkdir(parents=True)
    (d / "raw" / "transcript.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")


def result(text, subtype="success"):
    return {"type": "result", "subtype": subtype, "result": text}


def build(tmp, launches, status_keys):
    kept, runs = tmp / "kept", tmp / "runs"
    kept.mkdir()
    runs.mkdir()
    for name, events in launches.items():
        transcript(kept / name, events)
    (runs / "status.json").write_text(json.dumps({k: {"state": "done"} for k in status_keys}), encoding="utf-8")
    return kept, runs


def run(tmp, kept, runs, out="notes"):
    return notes.main(["--kept", str(kept), "--runs-root", str(runs), "--out", str(tmp / out),
                       "--manifest", str(manifest(tmp))])


def test_writes_the_closing_report_of_the_latest_launch(tmp_path, capsys):
    kept, runs = build(tmp_path, {
        "U-full-claude-haiku-5-5-T01-1-1-20261128-010000": [{"type": "assistant"}, result("SYNTHETIC old report")],
        "U-full-claude-haiku-5-5-T01-1-1-20261128-020000": [{"type": "assistant"}, result("SYNTHETIC new report")],
    }, ["claude-haiku-5-5/T01-1/1"])
    assert run(tmp_path, kept, runs) == 0
    note = tmp_path / "notes" / "claude-haiku-5-5" / "T01-1" / "1" / "note.md"
    assert note.read_text(encoding="utf-8") == "SYNTHETIC new report\n"
    assert "NOTES 1 written" in capsys.readouterr().out


def test_takes_the_last_result_event(tmp_path):
    kept, runs = build(tmp_path, {
        "U-full-claude-opus-5-5-T02-2-3-20261128-010000": [result("SYNTHETIC first"), result("SYNTHETIC last")],
    }, ["claude-opus-5-5/T02-2/3"])
    run(tmp_path, kept, runs)
    assert (tmp_path / "notes" / "claude-opus-5-5" / "T02-2" / "3" / "note.md").read_text(encoding="utf-8") == "SYNTHETIC last\n"


def test_rollouts_without_a_report_are_counted_not_written(tmp_path, capsys):
    kept, runs = build(tmp_path, {
        "U-full-claude-haiku-5-5-T01-1-1-20261128-010000": [result("", "error_max_turns")],
        "U-full-claude-haiku-5-5-T01-1-2-20261128-010000": [result("   ")],
        "U-full-claude-haiku-5-5-T01-1-3-20261128-010000": [{"type": "assistant"}],
    }, ["claude-haiku-5-5/T01-1/1", "claude-haiku-5-5/T01-1/2", "claude-haiku-5-5/T01-1/3",
        "claude-haiku-5-5/T01-1/4"])
    assert run(tmp_path, kept, runs) == 0
    out = capsys.readouterr().out.splitlines()
    assert "NOTES 0 written" in out
    assert "NO NOTE error_max_turns 1" in out
    assert "NO NOTE empty result 1" in out
    assert "NO NOTE no result event 1" in out
    assert "NO NOTE no transcript 1" in out
    assert not (tmp_path / "notes" / "claude-haiku-5-5").exists()


def test_holdout_keys_are_skipped_without_their_id(tmp_path, capsys):
    kept, runs = build(tmp_path, {
        "U-full-claude-haiku-5-5-T09-9-1-20261128-010000": [result("SYNTHETIC holdout report")],
        "U-full-claude-haiku-5-5-T01-1-1-20261128-010000": [result("SYNTHETIC public report")],
    }, ["claude-haiku-5-5/T09-9/1", "claude-haiku-5-5/T01-1/1"])
    assert run(tmp_path, kept, runs) == 0
    out = capsys.readouterr().out
    assert "SKIPPED 1 rollouts on tasks that are not public" in out
    assert "T09" not in out
    assert not (tmp_path / "notes" / "claude-haiku-5-5" / "T09-9").exists()


def test_refuses_a_non_empty_out_folder(tmp_path, capsys):
    kept, runs = build(tmp_path, {"U-full-claude-haiku-5-5-T01-1-1-20261128-010000": [result("SYNTHETIC r")]},
                       ["claude-haiku-5-5/T01-1/1"])
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "keep.txt").write_text("SYNTHETIC", encoding="utf-8")
    assert run(tmp_path, kept, runs) == 2
    assert "not empty" in capsys.readouterr().err


def test_launch_names_that_do_not_match_are_ignored(tmp_path):
    kept, runs = build(tmp_path, {
        "U-full-claude-haiku-5-5-T01-1-1-20261128-010000": [result("SYNTHETIC real")],
        "U-full-claude-haiku-5-5-T01-1-1-20261128-030000-extra": [result("SYNTHETIC stray")],
    }, ["claude-haiku-5-5/T01-1/1"])
    run(tmp_path, kept, runs)
    assert (tmp_path / "notes" / "claude-haiku-5-5" / "T01-1" / "1" / "note.md").read_text(encoding="utf-8") == "SYNTHETIC real\n"
