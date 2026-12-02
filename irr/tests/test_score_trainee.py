"""Tests for score_trainee.py: kappa per criterion, the undefined rule and the missed rows."""

import csv

import pytest

import score_trainee

NOTES = [f"T{i:02d}" for i in range(1, 11)]
BASE = {"c1": "1111110000", "c2": "1010101010", "c3": "1100110011", "c4": "1110001110", "c5": "1000000001"}


def write(path, columns):
    """columns maps c1..c5 to a 10-character string of 0s and 1s."""
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["note", "c1", "c2", "c3", "c4", "c5"])
        for i, note in enumerate(NOTES):
            w.writerow([note] + [columns[f"c{k}"][i] for k in range(1, 6)])
    return path


def run(capsys, gold, trainee):
    code = score_trainee.main(["--gold", str(gold), "--trainee", str(trainee)])
    out = capsys.readouterr()
    return code, out.out.splitlines(), out.err


def criterion_line(lines, n):
    return next(line for line in lines if line.startswith(f"c{n} "))


def test_hand_computed_2x2(tmp_path, capsys):
    # a=5 both 1, b=1 gold 1 trainee 0, c=1 gold 0 trainee 1, d=3 both 0.
    # po = 8/10 = 0.8. pe = 0.6*0.6 + 0.4*0.4 = 0.52. kappa = 0.28 / 0.48 = 0.583.
    gold = write(tmp_path / "gold.csv", BASE)
    trainee = write(tmp_path / "trainee.csv", {**BASE, "c1": "1111100001"})
    code, lines, err = run(capsys, gold, trainee)
    assert code == 0
    line = criterion_line(lines, 1)
    assert "kappa 0.583" in line
    assert "agree 8/10" in line
    assert err == ""


def test_perfect_agreement(tmp_path, capsys):
    gold = write(tmp_path / "gold.csv", BASE)
    code, lines, _err = run(capsys, gold, gold)
    assert code == 0
    for n in range(1, 6):
        assert "kappa 1.000" in criterion_line(lines, n)
    assert "MISSED none" in lines


def test_one_class_gold_column_is_undefined(tmp_path, capsys):
    gold = write(tmp_path / "gold.csv", {**BASE, "c3": "1111111111"})
    trainee = write(tmp_path / "trainee.csv", {**BASE, "c3": "1111111110"})
    code, lines, err = run(capsys, gold, trainee)
    assert code == 0
    line = criterion_line(lines, 3)
    assert "kappa undefined" in line
    assert "agree 9/10" in line
    assert err == ""


def test_one_class_trainee_column_is_undefined(tmp_path, capsys):
    gold = write(tmp_path / "gold.csv", BASE)
    trainee = write(tmp_path / "trainee.csv", {**BASE, "c5": "0000000000"})
    code, lines, _err = run(capsys, gold, trainee)
    assert code == 0
    assert "kappa undefined" in criterion_line(lines, 5)
    assert "agree 8/10" in criterion_line(lines, 5)


def test_missed_rows_listed(tmp_path, capsys):
    gold = write(tmp_path / "gold.csv", BASE)
    trainee = write(tmp_path / "trainee.csv", {**BASE, "c1": "1111100001"})
    _code, lines, _err = run(capsys, gold, trainee)
    start = lines.index("MISSED")
    assert lines[start + 1:] == ["T06 c1 gold 1 trainee 0", "T10 c1 gold 0 trainee 1"]


def test_non_binary_exits_2(tmp_path, capsys):
    gold = write(tmp_path / "gold.csv", BASE)
    trainee = write(tmp_path / "trainee.csv", {**BASE, "c2": "1010101012"})
    code, _lines, err = run(capsys, gold, trainee)
    assert code == 2
    assert "not 0 or 1" in err


def test_mismatched_notes_exit_2(tmp_path, capsys):
    gold = write(tmp_path / "gold.csv", BASE)
    rows = gold.read_text(encoding="utf-8").splitlines()
    short = tmp_path / "short.csv"
    short.write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
    code, _lines, err = run(capsys, gold, short)
    assert code == 2
    assert "note sets differ" in err


@pytest.mark.parametrize("name,expected", [
    ("intended.csv", "REFERENCE intended.csv: authored labels stand in as gold until Joseph's gold.csv exists."),
    ("gold.csv", "REFERENCE gold.csv: rule-set gold, pending Joseph spot-check. Joseph's rule set applied note by note."),
])
def test_first_line_names_reference(tmp_path, capsys, name, expected):
    gold = write(tmp_path / name, BASE)
    _code, lines, _err = run(capsys, gold, gold)
    assert lines[0] == expected
