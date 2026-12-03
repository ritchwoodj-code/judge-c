"""Tests for irr/retest.py on SYNTHETIC grade files. Each file has 4 notes; c2 to c5 read 1-1-0-0 in both runs."""

import csv

from conftest import load

retest = load("irr/retest.py", "irr_retest_under_test")
IDS = [f"SYNTHETIC-N{i:02d}" for i in range(1, 5)]


def write(path, c1):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["note", "c1", "c2", "c3", "c4", "c5"])
        for note, v, rest in zip(IDS, c1.split("-"), "1100"):
            w.writerow([note, v] + [rest] * 4)
    return str(path)


def test_prints_one_line_per_criterion_with_hand_computed_kappa(tmp_path, capsys):
    # c1 run 1 = 1-1-0-0, run 2 = 1-0-0-0: po = 3/4, pe = 0.5*0.25 + 0.5*0.75 = 0.5, kappa = 0.25 / 0.5 = 0.500.
    a, b = write(tmp_path / "a.csv", "1-1-0-0"), write(tmp_path / "b.csv", "1-0-0-0")
    assert retest.main(["--pair", "Judge X", a, b]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("c1 ") and "Judge X test-retest: kappa 0.500, n 4, agree 3/4" in lines[0]
    assert len(lines) == 5 and all("kappa 1.000, n 4, agree 4/4" in line for line in lines[1:])


def test_refuses_the_same_file_twice(tmp_path, capsys):
    a = write(tmp_path / "a.csv", "1-1-0-0")
    assert retest.main(["--pair", "Judge X", a, a]) == 2
    assert "error" in capsys.readouterr().err


def write_json(path, c1):
    import json
    grades = [{"note": n, "task_id": "SYNTHETIC-T", **{f"c{k}": {"value": int(v) if k == 1 else int(r), "rule": "x", "reason": "x"}
              for k in range(1, 6)}} for n, v, r in zip(IDS, c1.split("-"), "1100")]
    path.write_text(json.dumps({"rater": "SYNTHETIC", "grades": grades}), encoding="utf-8")
    return str(path)


def test_reads_rater_json_files_and_scores_two_pairs(tmp_path, capsys):
    a1, a2 = write_json(tmp_path / "a1.json", "1-1-0-0"), write_json(tmp_path / "a2.json", "1-1-0-0")
    b1, b2 = write_json(tmp_path / "b1.json", "1-1-0-0"), write_json(tmp_path / "b2.json", "1-0-0-0")
    assert retest.main(["--pair", "Judge X", a1, a2, "--pair", "Judge Y", b1, b2]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 10
    assert "c1 Judge X test-retest: kappa 1.000, n 4, agree 4/4" == lines[0]
    assert "c1 Judge Y test-retest: kappa 0.500, n 4, agree 3/4" == lines[5]


def test_refuses_different_note_sets(tmp_path, capsys):
    a = write(tmp_path / "a.csv", "1-1-0-0")
    other = tmp_path / "b.csv"
    other.write_text("note,c1,c2,c3,c4,c5\nSYNTHETIC-X99,1,1,1,1,1\n", encoding="utf-8")
    assert retest.main(["--pair", "Judge X", a, str(other)]) == 2
