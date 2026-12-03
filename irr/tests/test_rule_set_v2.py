"""Checks that rubric v2's rule set keeps every v1 rule and only adds the rulings of 3 Dec 2026."""

import re
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "rules"
V1 = (RULES / "joseph-rule-set.md").read_text(encoding="utf-8")
V2 = (RULES / "joseph-rule-set-v2.md").read_text(encoding="utf-8")
RULE_LINE = re.compile(r"^(G\d+(?=\. )|C\d\.\d+(?= ))(.*)$", re.M)


def rules(text):
    return {m.group(1): m.group(0) for m in RULE_LINE.finditer(text)}


def test_every_v1_rule_id_survives():
    assert set(rules(V1)) <= set(rules(V2)), sorted(set(rules(V1)) - set(rules(V2)))


def test_v1_rules_keep_their_text_and_c21_only_adds_sources():
    v1, v2 = rules(V1), rules(V2)
    for rid, line in v1.items():
        if rid == "C2.1":
            assert v2[rid].startswith(line) and len(v2[rid]) > len(line)
        else:
            assert v2[rid] == line, rid


def test_c21_names_the_two_new_sources():
    line = rules(V2)["C2.1"]
    assert "bare `closeout_reqs` id" in line and "room-by-room breakdown" in line


def test_new_rules_exist():
    assert {"C1.6", "C4.6", "C4.7"} <= set(rules(V2))
    assert set(rules(V2)) - set(rules(V1)) == {"C1.6", "C4.6", "C4.7"}


def test_changes_from_v1_list_sits_at_the_top():
    head = V2.split("\n## ", 2)
    assert head[1].startswith("Changes from v1\n")
    assert "3 Dec 2026" in head[1]
    for rid in ("C2.1", "C1.6", "C4.6", "C4.7"):
        assert rid in head[1], rid


def test_packet_paragraph_names_the_task_data_block():
    assert "irr/sample/packets-v2.json" in V2 and "TASK DATA" in V2


def test_the_j_label_sentence_is_present():
    assert "The grades are published as \"graded with Joseph's rule set, spot-checked by Joseph\"." in V2


def test_no_em_dash():
    assert chr(0x2014) not in V2
