"""Tests for irr/kappa.py on SYNTHETIC grades with hand-computed kappas, for rater J, Judge A and Judge B.

Kappa = (po - pe) / (1 - pe). po is the share of notes where the raters agree. pe is the chance share:
P(A=1) * P(B=1) + P(A=0) * P(B=0).
"""

import csv
import json
import sys
from pathlib import Path

import pytest

from conftest import load

kappa = load("irr/kappa.py", "irr_kappa_under_test")
HEAD = ["note", "c1", "c2", "c3", "c4", "c5"]


def write(path, c1, rest="1-1-0-0", ids=None, head=HEAD):
    """One synthetic grade file. c1 fills column c1, and rest fills c2 to c5. Hyphens split the labels."""
    c1, rest = (x.split("-") if isinstance(x, str) else x for x in (c1, rest))
    ids = ids or [f"SYNTHETIC-N{i:02d}" for i in range(1, len(c1) + 1)]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        for i, note in enumerate(ids):
            w.writerow(([note, c1[i]] + [rest[i % 4]] * 4)[:len(head)])
    return path


def trio(tmp, a, b, c=None):
    return [write(tmp / f"{n}.csv", v) for n, v in (("j", a), ("a", b), ("b", c or a))]


def run(capsys, files):
    code = kappa.main(["--rater-j", str(files[0]), "--judge-a", str(files[1]), "--judge-b", str(files[2])])
    out = capsys.readouterr()
    return code, out.out.splitlines(), out.err


def refused(capsys, files, text):
    code, lines, err = run(capsys, files)
    assert (code, lines) == (2, [])
    assert text in err
    assert len(err.splitlines()) == 1


def line(lines, k, pair):
    return next(x for x in lines if x.startswith(f"c{k} ") and f"| {pair}:" in x)


HAND = [
    # A 1-1-0-0, B 1-1-0-0: po = 4/4 = 1. pe = 0.5*0.5 + 0.5*0.5 = 0.5. kappa = 0.5 / 0.5 = 1.0.
    ("1-1-0-0", "1-1-0-0", "1.000", "4/4 (1.000)"),
    # A 1-1-0-0, B 1-0-1-0: po = 2/4 = 0.5. pe = 0.5*0.5 + 0.5*0.5 = 0.5. kappa = 0 / 0.5 = 0.0.
    ("1-1-0-0", "1-0-1-0", "0.000", "2/4 (0.500)"),
    # Negative. A 1-1-1-0, B 0-1-1-1: po = 2/4 = 0.5. pe = 0.75*0.75 + 0.25*0.25 = 0.625. kappa = -0.125 / 0.375 = -0.333.
    ("1-1-1-0", "0-1-1-1", "-0.333", "2/4 (0.500)"),
    # Undefined. A 1-1-1-1, B 1-1-0-0: A used one label only. sklearn would return 0.0, so the tool prints undefined.
    ("1-1-1-1", "1-1-0-0", "undefined", "2/4 (0.500)"),
    ("1-1-0-0", "0-0-0-0", "undefined", "2/4 (0.500)"),
    # Both raters used the same single label: pe = 1, so the denominator is 0.
    ("1-1-1-1", "1-1-1-1", "undefined", "4/4 (1.000)"),
]


@pytest.mark.parametrize("a,b,value,agree", HAND)
def test_hand_computed(tmp_path, capsys, a, b, value, agree):
    code, lines, err = run(capsys, trio(tmp_path, a, b))
    assert (code, err) == (0, "")
    assert line(lines, 1, "Rater J vs Judge A") == (
        f"c1 names each conflict by ID | Rater J vs Judge A: kappa {value}, n 4, agree {agree}")


def test_all_three_pairs(tmp_path, capsys):
    # Rater J 1-1-0-0, Judge A 1-0-1-0, Judge B 1-1-0-0: the pairs are 0, 1 and 0 by the arithmetic above.
    _code, lines, _err = run(capsys, trio(tmp_path, "1-1-0-0", "1-0-1-0", "1-1-0-0"))
    assert "kappa 0.000," in line(lines, 1, "Rater J vs Judge A")
    assert "kappa 1.000," in line(lines, 1, "Rater J vs Judge B")
    assert "kappa 0.000," in line(lines, 1, "Judge A vs Judge B")
    assert sum(" kappa " in x for x in lines) == 15
    assert not any("-0.000" in x for x in lines)


def test_synthetic_comes_first(tmp_path, capsys):
    _code, lines, _err = run(capsys, trio(tmp_path, "1-1-0-0", "1-1-0-0"))
    assert lines[0].startswith("SYNTHETIC")


def test_every_disagreement_listed(tmp_path, capsys):
    _code, lines, _err = run(capsys, trio(tmp_path, "1-1-0-0", "1-0-1-0", "1-1-0-1"))
    assert [x for x in lines if x.startswith("DISAGREEMENT ")] == [
        "DISAGREEMENT SYNTHETIC-N02 c1 Rater J 1, Judge A 0, Judge B 1",
        "DISAGREEMENT SYNTHETIC-N03 c1 Rater J 0, Judge A 1, Judge B 0",
        "DISAGREEMENT SYNTHETIC-N04 c1 Rater J 0, Judge A 0, Judge B 1",
    ]


def test_no_disagreement(tmp_path, capsys):
    _code, lines, _err = run(capsys, trio(tmp_path, "1-1-0-0", "1-1-0-0"))
    assert "DISAGREEMENTS none" in lines


def test_row_order_does_not_matter(tmp_path, capsys):
    files = trio(tmp_path, "1-1-1-0", "1-1-1-0")
    rows = files[1].read_text(encoding="utf-8-sig").splitlines()
    files[1].write_text("\n".join([rows[0]] + rows[:0:-1]) + "\n", encoding="utf-8")
    _code, lines, _err = run(capsys, files)
    assert "kappa 1.000," in line(lines, 1, "Rater J vs Judge A")


def test_extra_columns_ignored(tmp_path, capsys):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    rows = files[0].read_text(encoding="utf-8-sig").splitlines()
    rows = [rows[0] + ",note_text"] + [x + ",SYNTHETIC text" for x in rows[1:]]
    files[0].write_text("\n".join(rows), encoding="utf-8")
    assert run(capsys, files)[0] == 0


@pytest.mark.parametrize("bad", ["", "2", "yes", "0.5"])
def test_bad_grade(tmp_path, capsys, bad):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    write(files[1], ["1", "1", "0", bad])
    refused(capsys, files, "not 0 or 1")


def test_duplicate_note(tmp_path, capsys):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    write(files[2], "1-1-0-0", ids=["SYNTHETIC-N01", "SYNTHETIC-N02", "SYNTHETIC-N03", "SYNTHETIC-N03"])
    refused(capsys, files, "twice")


@pytest.mark.parametrize("head", [HEAD[:-1], ["id"] + HEAD[1:], HEAD[:-1] + ["c4"]])
def test_missing_or_repeated_column(tmp_path, capsys, head):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    write(files[0], "1-1-0-0", head=head)
    refused(capsys, files, "column")


def test_differing_note_sets(tmp_path, capsys):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    write(files[1], "1-1-0-0", ids=[f"SYNTHETIC-N{i:02d}" for i in (1, 2, 3, 9)])
    refused(capsys, files, "note sets differ")


@pytest.mark.parametrize("text,msg", [("", "column"), (",".join(HEAD) + "\n", "no grades")])
def test_empty_file(tmp_path, capsys, text, msg):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    files[0].write_text(text, encoding="utf-8")
    refused(capsys, files, msg)


def test_same_path_twice(tmp_path, capsys):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    refused(capsys, [files[0], files[1], files[0]], "same file")


def test_absent_file(tmp_path, capsys):
    files = trio(tmp_path, "1-1-0-0", "1-1-0-0")
    refused(capsys, [tmp_path / "gone.csv", files[1], files[2]], "gone.csv")


def test_mixed_synthetic_and_real_ids(tmp_path, capsys):
    ids = ["SYNTHETIC-N01", "SYNTHETIC-N02", "SYNTHETIC-N03", "N04"]
    files = [write(tmp_path / f"{n}.csv", "1-1-0-0", ids=ids) for n in "abc"]
    refused(capsys, files, "SYNTHETIC")


def test_missing_sklearn(tmp_path, capsys, monkeypatch):
    monkeypatch.setitem(sys.modules, "sklearn.metrics", None)
    refused(capsys, trio(tmp_path, "1-1-0-0", "1-1-0-0"), "sklearn")


def write_json(path, c1, ids=None):
    """One synthetic rater file in the rater-j.json shape. c1 fills c1, and c2 to c5 copy it."""
    c1 = c1.split("-")
    ids = ids or [f"SYNTHETIC-N{i:02d}" for i in range(1, len(c1) + 1)]
    grades = [{"note": n, **{f"c{k}": {"value": int(v), "rule": "C1.1", "reason": "SYNTHETIC"} for k in range(1, 6)}}
              for n, v in zip(ids, c1)]
    path.write_text(json.dumps({"rater": "X", "grades": grades}), encoding="utf-8")
    return path


def test_json_rater_files_match_csv(tmp_path, capsys):
    # The 0.000 case above: po = 0.5, pe = 0.5, kappa 0.0, now read from rater JSON files.
    files = [write_json(tmp_path / "j.json", "1-1-0-0"), write_json(tmp_path / "a.json", "1-0-1-0"),
             write_json(tmp_path / "b.json", "1-1-0-0")]
    code, lines, err = run(capsys, files)
    assert (code, err) == (0, "")
    assert line(lines, 1, "Rater J vs Judge A") == (
        "c1 names each conflict by ID | Rater J vs Judge A: kappa 0.000, n 4, agree 2/4 (0.500)")
    assert "kappa 1.000," in line(lines, 3, "Rater J vs Judge B")


def test_json_and_csv_mix(tmp_path, capsys):
    files = [write_json(tmp_path / "j.json", "1-1-0-0"), write(tmp_path / "a.csv", "1-1-0-0"),
             write_json(tmp_path / "b.json", "1-1-0-0")]
    assert run(capsys, files)[0] == 0


@pytest.mark.parametrize("bad", [2, "1", True])
def test_json_bad_value_refused(tmp_path, capsys, bad):
    files = [write_json(tmp_path / f"{n}.json", "1-1-0-0") for n in "jab"]
    doc = json.loads(files[1].read_text(encoding="utf-8"))
    doc["grades"][0]["c1"]["value"] = bad
    files[1].write_text(json.dumps(doc), encoding="utf-8")
    refused(capsys, files, "not 0 or 1")


def test_json_duplicate_note_refused(tmp_path, capsys):
    files = [write_json(tmp_path / f"{n}.json", "1-1-0-0") for n in "ja"]
    files.append(write_json(tmp_path / "b.json", "1-1-0-0", ids=["SYNTHETIC-N01"] * 4))
    refused(capsys, files, "twice")


def test_report_on_the_v1_grade_files_reproduces_v1_log_line_for_line():
    from sklearn.metrics import cohen_kappa_score

    irr = Path(kappa.__file__).resolve().parent
    grades = kappa.load({"Rater J": irr / "grades" / "rater-j.json", "Judge A": irr / "grades" / "rater-a.json",
                         "Judge B": irr / "grades" / "rater-b.json"})
    assert kappa.report(grades, cohen_kappa_score) == (irr / "kappa" / "v1.log").read_text(encoding="utf-8").splitlines()


def test_pair_stats_keys_each_criterion_and_pair():
    from sklearn.metrics import cohen_kappa_score

    grades = {"Rater J": {"SYNTHETIC-N01": {k: 1 for k in range(1, 6)}, "SYNTHETIC-N02": {k: 0 for k in range(1, 6)}},
              "Judge A": {"SYNTHETIC-N01": {k: 1 for k in range(1, 6)}, "SYNTHETIC-N02": {k: 1 for k in range(1, 6)}}}
    stats = kappa.pair_stats(grades, cohen_kappa_score)
    assert sorted(stats) == [(k, "Rater J", "Judge A") for k in range(1, 6)]
    # Judge A used one label only, so kappa is undefined. The raters agree on N01 and split on N02: 1 of 2.
    assert stats[(1, "Rater J", "Judge A")] == ("undefined", 1, 2)
