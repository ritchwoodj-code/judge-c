"""Tests for irr/spotcheck.py on SYNTHETIC grades."""

import csv
import json
import re

from conftest import load

spot = load("irr/spotcheck.py", "irr_spotcheck_under_test")
MODELS = ["m-a", "m-b", "m-c"]
TIERS = ["easy", "medium", "hard"]


def setup(tmp):
    notes, key, grades = [], [], []
    n = 0
    for m in MODELS:
        for t in TIERS:
            for _ in range(4):
                n += 1
                note = f"SYNTHETIC-N{n:02d}"
                notes.append({"note": note, "task_id": "T01-1", "note_text": f"SYNTHETIC note {n}"})
                key.append({"note": note, "model": m, "tier": t, "task_id": "T01-1", "rollout": "1"})
                zeros = n % 3
                grades.append({"note": note, "task_id": "T01-1", **{
                    f"c{k}": {"value": 0 if k <= zeros else 1, "rule": f"C{k}.1", "reason": f"SYNTHETIC reason {k}"}
                    for k in range(1, 6)}})
    paths = {"sheet": tmp / "sheet.csv", "key": tmp / "key.csv", "grades": tmp / "g.json", "out": tmp / "spot.md"}
    for name, rows in (("sheet", notes), ("key", key)):
        with paths[name].open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    paths["grades"].write_text(json.dumps({"grades": grades}), encoding="utf-8")
    return paths


def run(paths):
    return spot.main(["--sheet", str(paths["sheet"]), "--key", str(paths["key"]), "--grades", str(paths["grades"]),
                      "--out", str(paths["out"])])


def picked(text):
    return re.findall(r"^## (SYNTHETIC-N\d\d)", text, flags=re.M)


def test_ten_notes_one_per_stratum_plus_one(tmp_path):
    paths = setup(tmp_path)
    assert run(paths) == 0
    ids = picked(paths["out"].read_text(encoding="utf-8"))
    assert len(ids) == 10 and len(set(ids)) == 10
    with paths["key"].open(encoding="utf-8-sig") as fh:
        strata = {r["note"]: (r["model"], r["tier"]) for r in csv.DictReader(fh)}
    assert {strata[i] for i in ids} == {(m, t) for m in MODELS for t in TIERS}


def test_each_stratum_gives_its_note_with_the_most_zeros(tmp_path):
    paths = setup(tmp_path)
    run(paths)
    ids = picked(paths["out"].read_text(encoding="utf-8"))
    # Notes 2, 5, 8, ... have 2 zeros, the most in each stratum of 4; the lowest such id wins.
    assert ids[:9] == ["SYNTHETIC-N02", "SYNTHETIC-N05", "SYNTHETIC-N11", "SYNTHETIC-N14", "SYNTHETIC-N17",
                       "SYNTHETIC-N23", "SYNTHETIC-N26", "SYNTHETIC-N29", "SYNTHETIC-N35"]


def test_every_note_shows_text_calls_and_blank_boxes(tmp_path):
    paths = setup(tmp_path)
    run(paths)
    text = paths["out"].read_text(encoding="utf-8")
    assert "SYNTHETIC note 2" in text
    assert text.count("| agree / change to: |") == 50
    assert "SYNTHETIC reason 1" in text
    assert "m-a" not in text and "m-b" not in text


def test_never_overwrites(tmp_path, capsys):
    paths = setup(tmp_path)
    paths["out"].write_text("SYNTHETIC filled", encoding="utf-8")
    assert run(paths) == 2
    assert paths["out"].read_text(encoding="utf-8") == "SYNTHETIC filled"
    assert "exists" in capsys.readouterr().err
