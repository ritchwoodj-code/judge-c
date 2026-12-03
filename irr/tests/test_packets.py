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
    con.execute("CREATE TABLE rooms (id, room_no)")
    con.executemany("INSERT INTO rooms VALUES (?, ?)", [(9, "209"), (3, "103")])
    con.execute("CREATE TABLE closeout_received (id, item)")
    con.execute("CREATE TABLE meta (key, value)")
    con.execute("INSERT INTO meta VALUES ('canary', 'judge-c-generated canary GUID SYNTHETIC')")
    con.commit()
    con.close()
    for rel, body in (("specs/SYNTHETIC_spec.txt", "Part 2 SYNTHETIC spec line"),
                      ("sheets/M-101_rev0.txt", "ROOM 104 SYNTHETIC VAV-1")):
        (out / "workspace" / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / "workspace" / rel).write_text(f"# judge-c-generated canary GUID SYNTHETIC\n{body}\n", encoding="utf-8")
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


def run(tmp, manifest, key, out="packets.json", extra=(), work="work"):
    return packets.main(["--key", str(key), "--out", str(tmp / out), "--work", str(tmp / work),
                         "--manifest", str(manifest), *extra])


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


def run_v2(tmp, manifest, key, v1="packets.json"):
    return run(tmp, manifest, key, out="packets-v2.json", extra=["--data", "--match-v1", str(tmp / v1)], work="work2")


def test_without_data_no_packet_carries_a_data_block(setup):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key) == 0
    assert all("data" not in p for p in json.loads((tmp / "packets.json").read_text(encoding="utf-8")).values())


def test_data_adds_every_table_and_workspace_file_without_the_canary(setup, capsys):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key) == 0
    capsys.readouterr()
    assert run_v2(tmp, manifest, key) == 0
    text = (tmp / "packets-v2.json").read_text(encoding="utf-8")
    assert "canary" not in text.lower()
    got = json.loads(text)
    v1 = json.loads((tmp / "packets.json").read_text(encoding="utf-8"))
    assert {n: {k: v for k, v in p.items() if k != "data"} for n, p in got.items()} == v1
    data = got["N01"]["data"]
    assert sorted(data["tables"]) == ["closeout_received", "projects", "rooms", "submittal_log"]
    assert data["tables"]["rooms"] == {"columns": ["id", "room_no"], "rows": [[3, "103"], [9, "209"]]}
    assert data["tables"]["submittal_log"] == {"columns": ["id", "number"], "rows": [[6, "28 31 00-004"]]}
    assert data["tables"]["closeout_received"] == {"columns": ["id", "item"], "rows": []}
    assert data["tables"]["projects"]["rows"] == [[1, "SYNTHETIC School", "SYNTHETIC Arch", "SYNTHETIC GC"]]
    assert list(data["files"]) == ["sheets/M-101_rev0.txt", "specs/SYNTHETIC_spec.txt"]
    assert data["files"]["sheets/M-101_rev0.txt"] == "ROOM 104 SYNTHETIC VAV-1\n"
    out = capsys.readouterr().out
    assert "PACKETS 3 notes, 2 tasks" in out and "MATCH-V1 3 of 3 notes match" in out


def test_data_without_match_v1_is_refused(setup, capsys):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key, extra=["--data"]) == 2
    assert "--match-v1" in capsys.readouterr().err
    assert not (tmp / "packets.json").exists()


@pytest.mark.parametrize("field", ["task_id", "template", "prompt", "truth", "correct_party", "required_action",
                                   "lookups"])
def test_match_v1_refuses_any_changed_v1_field(setup, capsys, field):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key) == 0
    v1 = json.loads((tmp / "packets.json").read_text(encoding="utf-8"))
    v1["N02"][field] = "SYNTHETIC changed"
    (tmp / "packets.json").write_text(json.dumps(v1), encoding="utf-8")
    capsys.readouterr()
    assert run_v2(tmp, manifest, key) == 2
    err = capsys.readouterr().err
    assert "N02" in err and "N01" not in err
    assert not (tmp / "packets-v2.json").exists()


def test_match_v1_refuses_a_note_the_v1_file_lacks(setup, capsys):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key) == 0
    v1 = json.loads((tmp / "packets.json").read_text(encoding="utf-8"))
    del v1["N03"]
    (tmp / "packets.json").write_text(json.dumps(v1), encoding="utf-8")
    assert run_v2(tmp, manifest, key) == 2
    assert "N03" in capsys.readouterr().err


def test_data_holdout_check_still_runs_first(setup, capsys):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key) == 0
    with key.open("a", encoding="utf-8", newline="") as fh:
        fh.write("N04,m,hard,T09-9,1\n")
    calls.clear()
    assert run_v2(tmp, manifest, key) == 2
    err = capsys.readouterr().err
    assert "public" in err and "T09" not in err and calls == []


def test_data_refuses_output_that_still_holds_a_canary(setup, monkeypatch, capsys):
    tmp, manifest, key = setup
    assert run(tmp, manifest, key) == 0

    def leaky_task(template, seed, tier, out):
        fake_task(template, seed, tier, out)
        con = sqlite3.connect(out / "judge_c.db")
        con.execute("INSERT INTO rooms VALUES (12, 'SYNTHETIC canary room')")
        con.commit()
        con.close()
        return out

    monkeypatch.setattr(packets, "make_task", leaky_task)
    assert run_v2(tmp, manifest, key) == 2
    assert "canary" in capsys.readouterr().err
    assert not (tmp / "packets-v2.json").exists()
