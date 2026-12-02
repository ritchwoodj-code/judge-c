"""Build Joseph's spot-check sheet: 10 of rater J's 40 notes, with blank boxes to agree or change each call.

    python irr/spotcheck.py --sheet irr/sample/sheet.csv --key irr/key/key.csv \
        --grades irr/grades/rater-j.json --out irr/grades/joseph-spotcheck.md

The pick is stratified and fixed. Each model and tier stratum gives its note with the most 0 calls, the lowest
note id on a tie, so the spot check lands on the calls most worth a second look. The 10th note is the one with
the most 0 calls left over. The sheet hides the model name. The script never overwrites the output.

Exit 0 on a run. Exit 2 on bad input, with one line on stderr.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

TIERS = ("easy", "medium", "hard")
SIZE = 10


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def pick(key: list[dict], grades: dict[str, dict]) -> list[str]:
    def zeros(note):
        return sum(grades[note][f"c{k}"]["value"] == 0 for k in range(1, 6))

    def best(notes):
        return min(notes, key=lambda n: (-zeros(n), n))

    strata: dict[tuple[str, int], list[str]] = {}
    for r in key:
        strata.setdefault((r["model"], TIERS.index(r["tier"])), []).append(r["note"])
    picked = [best(strata[s]) for s in sorted(strata)]
    rest = [r["note"] for r in key if r["note"] not in picked]
    while len(picked) < SIZE and rest:
        picked.append(best(rest))
        rest.remove(picked[-1])
    return picked


def render(picked: list[str], notes: dict[str, dict], grades: dict[str, dict]) -> str:
    out = ["# Joseph's spot check of rater J", "",
           "Rater J graded 40 notes with the rule set in `irr/rules/joseph-rule-set.md`. This sheet shows 10 of them.",
           "Each model and tier stratum gives the note with the most 0 calls, plus one more note.",
           "For each call, write agree, or write the value you'd give and the rule that drives it.",
           "The grading packet for each note sits in `irr/sample/packets.json` under the same note id.", ""]
    for note in picked:
        g = grades[note]
        out += [f"## {note} ({notes[note]['task_id']})", "", "Note text:", "", "````text",
                notes[note]["note_text"].rstrip(), "````", "",
                "| Criterion | Rater J | Rule | Reason | Joseph |", "|---|---|---|---|---|"]
        for k in range(1, 6):
            c = g[f"c{k}"]
            reason = c["reason"].replace("|", "/")
            out.append(f"| c{k} | {c['value']} | {c['rule']} | {reason} | agree / change to: |")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("--sheet", "--key", "--grades", "--out"):
        ap.add_argument(flag, required=True, type=Path)
    args = ap.parse_args(argv)
    try:
        if args.out.exists():
            raise ValueError(f"{args.out.name} already exists, and this script never overwrites")
        notes = {r["note"]: r for r in rows(args.sheet)}
        grades = {g["note"]: g for g in json.loads(args.grades.read_text(encoding="utf-8"))["grades"]}
        key = rows(args.key)
        picked = pick(key, grades)
        args.out.write_text(render(picked, notes, grades), encoding="utf-8", newline="\n")
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"SPOTCHECK {len(picked)} notes: {', '.join(picked)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
