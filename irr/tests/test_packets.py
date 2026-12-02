"""Tests for irr/packets.py with a SYNTHETIC task builder in place of the generator."""

import csv
import json
import sqlite3

import pytest

from conftest import load

packets = load("irr/packets.py", "irr_packets_under_test")


def fake_task(template, seed, tier, out):
    out.mkdir(parents=True)
    (out / "task.json").write_text(json.dumps({"prompt": f"SYNTHETIC prompt {template} {seed} {tier}"}), encoding="utf-8")
    (out / "truth.json").write_text(json.dumps({"_canary": "x", "template": template, "conflicts": [["104", 1, 0]]}),
                                    encoding="utf-8")
    con = sqlite3.connect(out / "judge_c.db")
    con.execute("CREATE TABLE projects (id, name, architect, contractor)")
    con.execute("INSERT INTO projects VALUES (1, 'SYNTHETIC School', 'SYNTHETIC Arch', 'SYNTHETIC GC')")
    con.execute("CREATE TABLE submittal_log (id, number)")
    con.execute("INSERT INTO submittal_log VALUES (6, '28 31 00-004')")
    con.commit()
    con.close()
    calls.append((template, seed, tier))
    return out


calls = []


@pytest.fixture
def setup(tmp_path, monkeypatch):
    calls.clear()
    monkeypatch.setattr(packets, "make_task", fake_task)
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("task_id,template,split,seed,tier\nT01-1,T01,public,0,easy\nT08-2,T08,public,7,medium\n"
                        "T09-9,T09,holdout,private,hard\n", encoding="utf-8")
    key = tmp_path / "key.csv"
    with key.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["note", "model", "tier", "task_id", "rollout"])
        w.writerows([["N01", "m", "easy", "T01-1", "1"], ["N02", "m", "medium", "T08-2", "2"],
                     ["N03", "m", "easy", "T01-1", "3"]])
    return tmp_path, manifest, key


def run(tmp, manifest, key, out="packets.json"):
    return packets.main(["--key", str(key), "--out", str(tmp / out), "--work", str(tmp / "work"),
                         "--manifest", str(manifest)])


def test_one_packet_per_note_without_the_model(setup):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key) == 0
    got = json.loads((tmp / "packets.json").read_text(encoding="utf-8"))
    assert sorted(got) == ["N01", "N02", "N03"]
    p = got["N01"]
    assert p["task_id"] == "T01-1" and p["template"] == "T01"
    assert p["prompt"] == "SYNTHETIC prompt T01 0 easy"
    assert p["truth"] == {"template": "T01", "conflicts": [["104", 1, 0]]}
    assert p["correct_party"] == "SYNTHETIC GC"
    assert p["required_action"] == "revise the access-panel count"
    assert p["lookups"]["submittal_log"] == {"6": "28 31 00-004"}
    assert "model" not in json.dumps(got)


def test_architect_gets_reminders(setup):
    tmp, manifest, key = setup
    run(tmp, manifest, key)
    assert json.loads((tmp / "packets.json").read_text(encoding="utf-8"))["N02"]["correct_party"] == "SYNTHETIC Arch"


def test_each_task_generates_once(setup):
    tmp, manifest, key = setup
    run(tmp, manifest, key)
    assert calls == [("T01", 0, "easy"), ("T08", 7, "medium")]


def test_holdout_task_refused_without_its_id(setup, capsys):
    tmp, manifest, key = setup
    with key.open("a", encoding="utf-8", newline="") as fh:
        fh.write("N04,m,hard,T09-9,1\n")
    assert run(tmp, manifest, key) == 2
    err = capsys.readouterr().err
    assert "public" in err and "T09" not in err
    assert not (tmp / "packets.json").exists()


def test_never_overwrites(setup, capsys):
    tmp, manifest, key = setup
    (tmp / "packets.json").write_text("SYNTHETIC", encoding="utf-8")
    assert run(tmp, manifest, key) == 2
    assert "exists" in capsys.readouterr().err
