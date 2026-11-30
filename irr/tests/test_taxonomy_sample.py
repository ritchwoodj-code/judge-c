"""Tests for taxonomy/sample.py on SYNTHETIC run folders."""

import json

import pytest

from conftest import load

sample = load("taxonomy/sample.py", "taxonomy_sample_under_test")
MODEL = "synthetic-model"


def build(tmp, scores, name="run"):
    """scores maps rollout number to the score.json value. None leaves the rollout folder out."""
    root = tmp / name
    root.mkdir()
    (root / "SYNTHETIC").write_text("SYNTHETIC\n", encoding="utf-8")
    keys = {f"{MODEL}/T01-1/{r}": {"state": "done"} for r in scores}
    (root / "status.json").write_text(json.dumps(keys), encoding="utf-8")
    for r, score in scores.items():
        if score is not None:
            rollout(root, r, {"task_id": "T01-1", "score": score})
    return root


def rollout(root, r, score, audit="audit clean\n"):
    d = root / MODEL / "T01-1" / str(r)
    d.mkdir(parents=True, exist_ok=True)
    (d / "score.json").write_text(json.dumps(score), encoding="utf-8")
    (d / "audit.txt").write_text(audit, encoding="utf-8")
    for f in ("done.json", "usage.json", "tools.jsonl"):
        (d / f).write_text("{}\n", encoding="utf-8")
    return d


def run(tmp, root, capsys, *extra):
    man = tmp / "manifest.csv"
    man.write_text("task_id,split,tier\nT01-1,public,easy\nT09-9,holdout,hard\n", encoding="utf-8")
    code = sample.main(["--run", str(root), "--manifest", str(man), *extra])
    out = capsys.readouterr()
    return code, out.out.splitlines(), out.err


def refused(tmp, root, capsys, text):
    code, lines, err = run(tmp, root, capsys)
    assert (code, lines) == (2, [])
    assert text in err
    assert len(err.splitlines()) == 1
    return err


def picked(lines, word):
    return [x for x in lines if x.startswith(word + " ")]


def test_lists_only_scores_below_1(tmp_path, capsys):
    code, lines, err = run(tmp_path, build(tmp_path, {1: 1.0, 2: 0.99, 3: 0, 4: 1}), capsys)
    assert (code, err) == (0, "")
    assert lines[0].startswith("SYNTHETIC")
    assert "SEED 63" in lines
    assert "POPULATION scored 4, failures 2, VOID 0, missing 0, planned 4" in lines
    assert picked(lines, "FAILURE") == [f"FAILURE {MODEL}/T01-1/2 score 0.99", f"FAILURE {MODEL}/T01-1/3 score 0"]


def test_integer_rollout_order(tmp_path, capsys):
    _c, lines, _e = run(tmp_path, build(tmp_path, {r: 0.5 for r in (10, 2, 1)}), capsys)
    assert [x.split()[1].rsplit("/", 1)[1] for x in picked(lines, "FAILURE")] == ["1", "2", "10"]


@pytest.mark.parametrize("failures,size", [(0, 0), (1, 1), (5, 1), (6, 2), (7, 2)])
def test_20_percent_rounds_up(tmp_path, capsys, failures, size):
    scores = {r: 0.5 for r in range(1, failures + 1)} | {99: 1.0}
    _c, lines, _e = run(tmp_path, build(tmp_path, scores), capsys)
    assert f"SAMPLE {size} of {failures} failures" in lines
    drawn = picked(lines, "DRAWN")
    assert len(drawn) == size
    assert {x.replace("DRAWN", "FAILURE") for x in drawn} <= set(picked(lines, "FAILURE"))


def test_draw_repeats(tmp_path, capsys):
    root = build(tmp_path, {r: 0.5 for r in range(1, 31)})
    first = run(tmp_path, root, capsys)
    assert len(picked(first[1], "DRAWN")) == 6
    assert run(tmp_path, root, capsys) == first


def test_folder_creation_order_does_not_matter(tmp_path, capsys):
    a = build(tmp_path, {r: 0.5 for r in range(1, 31)}, "a")
    b = build(tmp_path, {r: 0.5 for r in range(30, 0, -1)}, "b")
    assert run(tmp_path, a, capsys) == run(tmp_path, b, capsys)


def test_void_is_counted_not_listed(tmp_path, capsys):
    root = build(tmp_path, {1: 0.5, 2: 0.5})
    rollout(root, 2, {"task_id": "T01-1", "score": 0.5}, audit="ok\nVOID: the trace is not ok\n")
    _c, lines, _e = run(tmp_path, root, capsys)
    assert "POPULATION scored 1, failures 1, VOID 1, missing 0, planned 2" in lines
    assert len(picked(lines, "FAILURE")) == 1


def test_attempts_folder_ignored(tmp_path, capsys):
    root = build(tmp_path, {1: 1.0})
    old = root / MODEL / "T01-1" / "1" / "attempts" / "1"
    old.mkdir(parents=True)
    (old / "score.json").write_text('{"task_id": "T01-1", "score": 0}', encoding="utf-8")
    (old / "audit.txt").write_text("VOID: rate limited\n", encoding="utf-8")
    _c, lines, _e = run(tmp_path, root, capsys)
    assert "POPULATION scored 1, failures 0, VOID 0, missing 0, planned 1" in lines


def test_missing_rollout_needs_partial(tmp_path, capsys):
    root = build(tmp_path, {1: 0.5, 2: None})
    refused(tmp_path, root, capsys, "--partial")
    code, lines, _e = run(tmp_path, root, capsys, "--partial")
    assert code == 0
    assert "PARTIAL 1 of 2 planned rollouts are missing" in lines


def test_stray_folder_refused(tmp_path, capsys):
    root = build(tmp_path, {1: 0.5})
    rollout(root, 2, {"task_id": "T01-1", "score": 0})
    refused(tmp_path, root, capsys, "no status key")


@pytest.mark.parametrize("bad", [
    {"task_id": "T01-1"}, {"task_id": "T01-1", "score": float("nan")}, {"task_id": "T01-1", "score": True},
    {"task_id": "T01-1", "score": "1"}, {"task_id": "T01-1", "score": 1.5}, []])
def test_bad_score_refused(tmp_path, capsys, bad):
    root = build(tmp_path, {1: 0.5})
    rollout(root, 1, bad)
    refused(tmp_path, root, capsys, "score")


def test_wrong_task_id_refused(tmp_path, capsys):
    root = build(tmp_path, {1: 0.5})
    rollout(root, 1, {"task_id": "T02-1", "score": 0.5})
    refused(tmp_path, root, capsys, "task_id")


def test_missing_score_file_is_a_missing_rollout(tmp_path, capsys):
    root = build(tmp_path, {1: 0.5})
    (root / MODEL / "T01-1" / "1" / "score.json").unlink()
    refused(tmp_path, root, capsys, "missing")


@pytest.mark.parametrize("key", [f"{MODEL}/T09-9/1", f"{MODEL}/T08-8/1"])
def test_non_public_task_refused_without_its_id(tmp_path, capsys, key):
    root = build(tmp_path, {1: 0.5})
    (root / "status.json").write_text(json.dumps({key: {}}), encoding="utf-8")
    err = refused(tmp_path, root, capsys, "public")
    assert "T09" not in err and "T08" not in err


@pytest.mark.parametrize("text", ["{}", "[]", "not json", '{"a/../1": {}}', None])
def test_bad_status_refused(tmp_path, capsys, text):
    root = build(tmp_path, {1: 0.5})
    path = root / "status.json"
    if text is None:
        path.unlink()
    else:
        path.write_text(text, encoding="utf-8")
    refused(tmp_path, root, capsys, "status")
