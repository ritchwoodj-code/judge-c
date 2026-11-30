"""Tests for irr/sample.py on SYNTHETIC notes."""

import collections
import csv

import pytest

from conftest import load

sample = load("irr/sample.py", "irr_sample_under_test")
MODELS = ["claude-haiku-5-5", "gemini"]
# The manifest here is synthetic. Each tier has 2 tasks, and T09-9 is held out.
TASKS = {"T01-1": "easy", "T01-2": "easy", "T02-1": "medium", "T02-2": "medium", "T03-1": "hard", "T03-2": "hard"}


def manifest(tmp):
    path = tmp / "manifest.csv"
    rows = ["task_id,split,tier"] + [f"{t},public,{tier}" for t, tier in TASKS.items()] + ["T09-9,holdout,hard"]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def every_note(per_task=5):
    return [(m, t, str(r)) for m in MODELS for t in TASKS for r in range(1, per_task + 1)]


def build(tmp, notes, name="notes", text="SYNTHETIC note to the contractor.\nSecond line, with a comma.", real=False):
    root = tmp / name
    root.mkdir()
    if not real:
        (root / "SYNTHETIC").write_text("SYNTHETIC\n", encoding="utf-8")
    for m, t, r in notes:
        d = root / m / t / r
        d.mkdir(parents=True)
        (d / "note.md").write_text(text, encoding="utf-8")
    return root


def run(tmp, root, out="out"):
    sheet, key = tmp / out / "sheet" / "sheet.csv", tmp / out / "key" / "key.csv"
    for p in (sheet, key):
        p.parent.mkdir(parents=True, exist_ok=True)
    code = sample.main(["--notes", str(root), "--sheet", str(sheet), "--key", str(key),
                        "--manifest", str(manifest(tmp))])
    return code, sheet, key


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def counts(key):
    return collections.Counter((r["model"], r["tier"]) for r in rows(key))


def refused(tmp, capsys, root, text):
    code, sheet, key = run(tmp, root)
    out = capsys.readouterr()
    assert (code, out.out) == (2, "")
    assert text in out.err
    assert len(out.err.splitlines()) == 1
    assert not sheet.exists() and not key.exists()
    return out.err


def test_sheet_has_40_blank_rows(tmp_path, capsys):
    code, sheet, key = run(tmp_path, build(tmp_path, every_note()))
    out = capsys.readouterr().out
    assert code == 0
    got = rows(sheet)
    assert list(got[0]) == ["note", "task_id", "note_text", "c1", "c2", "c3", "c4", "c5"]
    assert [r["note"] for r in got] == [f"SYNTHETIC-N{i:02d}" for i in range(1, 41)]
    assert all(r[f"c{k}"] == "" for r in got for k in range(1, 6))
    assert got[0]["note_text"].endswith("Second line, with a comma.")
    assert out.splitlines()[0].startswith("SYNTHETIC")
    assert "SEED 63" in out.splitlines()
    assert [(r["note"], r["task_id"]) for r in rows(key)] == [(r["note"], r["task_id"]) for r in got]


def test_key_maps_tier_from_the_manifest(tmp_path):
    _c, _s, key = run(tmp_path, build(tmp_path, every_note()))
    assert list(rows(key)[0]) == ["note", "model", "tier", "task_id", "rollout"]
    assert all(TASKS[r["task_id"]] == r["tier"] for r in rows(key))


def test_stdout_names_the_5_criteria(tmp_path, capsys):
    run(tmp_path, build(tmp_path, every_note()))
    out = capsys.readouterr().out.splitlines()
    assert [x for x in out if x[:1] == "c"] == [f"c{k} {text}" for k, text in sample.CRITERIA.items()]


def test_second_run_is_identical(tmp_path):
    root = build(tmp_path, every_note())
    _c, sheet, key = run(tmp_path, root, "one")
    _c, sheet2, key2 = run(tmp_path, root, "two")
    assert sheet.read_bytes() == sheet2.read_bytes()
    assert key.read_bytes() == key2.read_bytes()


def test_folder_creation_order_does_not_matter(tmp_path):
    _c, sheet, key = run(tmp_path, build(tmp_path, every_note(), "a"), "one")
    _c, sheet2, key2 = run(tmp_path, build(tmp_path, every_note()[::-1], "b"), "two")
    assert (sheet.read_bytes(), key.read_bytes()) == (sheet2.read_bytes(), key2.read_bytes())


def test_equal_allocation(tmp_path):
    # 6 strata of 10 notes: 40 = 6 * 6 + 4, so 4 strata give 7 and 2 give 6.
    _c, _s, key = run(tmp_path, build(tmp_path, every_note()))
    assert sorted(counts(key).values()) == [6, 6, 7, 7, 7, 7]
    assert len({(r["model"], r["task_id"], r["rollout"]) for r in rows(key)}) == 40


def test_short_stratum_is_refilled(tmp_path):
    # haiku easy holds 2 notes. 40 - 2 = 38 over 5 strata gives 8, 8, 8, 7, 7.
    short = [n for n in every_note() if not (n[0] == MODELS[0] and TASKS[n[1]] == "easy")]
    short += [(MODELS[0], "T01-1", "1"), (MODELS[0], "T01-2", "1")]
    _c, _s, key = run(tmp_path, build(tmp_path, short))
    assert sorted(counts(key).values()) == [2, 7, 7, 8, 8, 8]


def test_no_model_name_on_the_sheet(tmp_path, capsys):
    text = "SYNTHETIC by Claude and claude-haiku-5-5, ANTHROPIC, Opus, sonnet_5, Gemini. An opusculum stays."
    _c, sheet, _k = run(tmp_path, build(tmp_path, every_note(), text=text))
    body = sheet.read_text(encoding="utf-8-sig")
    for word in ("claude", "anthropic", "haiku", "sonnet", "gemini", "opus,", "5-5"):
        assert word not in body.lower(), word
    assert "opusculum" in body
    assert "[model name removed]" in body
    # 6 names in each of the 40 notes: 6 * 40 = 240.
    assert "REDACTED 240 model names" in capsys.readouterr().out


def test_a_model_key_outside_the_word_list_is_removed(tmp_path):
    notes = [("zeta-9" if m == "gemini" else m, t, r) for m, t, r in every_note()]
    _c, sheet, _k = run(tmp_path, build(tmp_path, notes, text="SYNTHETIC note by Zeta-9."))
    assert "zeta" not in sheet.read_text(encoding="utf-8-sig").lower()


def test_real_notes_get_plain_ids(tmp_path, capsys):
    _c, sheet, _k = run(tmp_path, build(tmp_path, every_note(), real=True, text="A note."))
    assert rows(sheet)[0]["note"] == "N01"
    assert "SYNTHETIC" not in capsys.readouterr().out


def test_never_overwrites(tmp_path, capsys):
    root = build(tmp_path, every_note())
    _c, sheet, key = run(tmp_path, root)
    sheet.write_text("SYNTHETIC filled grades", encoding="utf-8")
    key.unlink()
    capsys.readouterr()
    code, _s, _k = run(tmp_path, root)
    assert code == 2
    assert "exists" in capsys.readouterr().err
    assert sheet.read_text(encoding="utf-8") == "SYNTHETIC filled grades"
    assert not key.exists()


def test_existing_key_blocks_the_sheet(tmp_path, capsys):
    root = build(tmp_path, every_note())
    _c, sheet, key = run(tmp_path, root)
    sheet.unlink()
    assert run(tmp_path, root)[0] == 2
    assert "exists" in capsys.readouterr().err
    assert not sheet.exists()


@pytest.mark.parametrize("key_name", ["key.csv", "sub/key.csv"])
def test_key_must_not_sit_with_the_sheet(tmp_path, capsys, key_name):
    root = build(tmp_path, every_note())
    (tmp_path / "g" / "sub").mkdir(parents=True)
    sheet, key = tmp_path / "g" / "sheet.csv", tmp_path / "g" / key_name
    code = sample.main(["--notes", str(root), "--sheet", str(sheet), "--key", str(key),
                        "--manifest", str(manifest(tmp_path))])
    assert code == 2
    assert "folder" in capsys.readouterr().err
    assert not sheet.exists() and not key.exists()


def test_39_notes_refused(tmp_path, capsys):
    refused(tmp_path, capsys, build(tmp_path, every_note()[:39]), "39")


def test_holdout_refused_without_its_id(tmp_path, capsys):
    err = refused(tmp_path, capsys, build(tmp_path, every_note() + [(MODELS[0], "T09-9", "1")]), "public")
    assert "T09" not in err


def test_unknown_task_refused(tmp_path, capsys):
    refused(tmp_path, capsys, build(tmp_path, every_note() + [(MODELS[0], "T08-8", "1")]), "public")


def test_empty_note_refused(tmp_path, capsys):
    root = build(tmp_path, every_note())
    (root / MODELS[0] / "T01-1" / "1" / "note.md").write_text(" \n", encoding="utf-8")
    refused(tmp_path, capsys, root, "empty")


def test_missing_note_file_refused(tmp_path, capsys):
    root = build(tmp_path, every_note())
    (root / MODELS[0] / "T01-1" / "1" / "note.md").unlink()
    refused(tmp_path, capsys, root, "note.md")


def test_bad_rollout_folder_refused(tmp_path, capsys):
    refused(tmp_path, capsys, build(tmp_path, every_note() + [(MODELS[0], "T01-1", "attempts")]), "rollout")


def test_absent_notes_folder_refused(tmp_path, capsys):
    refused(tmp_path, capsys, tmp_path / "gone", "notes folder")


def test_criteria_come_from_irr_criteria():
    criteria = load("irr/criteria.py", "irr_criteria_under_test")
    assert sample.CRITERIA == criteria.CRITERIA


def test_criteria_come_from_the_rubric():
    rubric = pytest.importorskip("judgec_preflight.rubric")
    assert sample.CRITERIA == rubric.CRITERIA
