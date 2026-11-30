"""A deterministic rules-based trainee that labels each note in outputs/ against facts/.

It reads only outputs/<template>.md and facts/<template>.json, and writes one 0 or 1 per criterion.
1 means the note meets the criterion. The rules come from the 5 criteria in plan section 9:
- c1 passes when every conflict label in the facts appears in the note.
- c2 passes when every table:id cite in the facts appears in the note.
- c3 passes when the facts' required-action phrase appears in the note.
- c4 fails when the note cites a table:id the facts don't list, or names a conflict-shaped label the
  facts don't list. A conflict-shaped label matches one of the facts' labels with its digits varied.
- c5 passes when the note's To: line names the facts' party.

The trainee is independent of Judge A and of any model. It can't check prose claims, such as a wrong
day count, so it misses those by design.

    python irr/calibration/simulate_trainee.py --out irr/calibration/trainee.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CITE = re.compile(r"(?<![A-Za-z0-9_])([a-z_]+:\d+)(?!\d)")


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def _shape(label: str) -> re.Pattern:
    parts = re.split(r"\d+", label)
    body = r"\d+".join(re.escape(p) for p in parts)
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?!\d)", re.IGNORECASE)


def label_note(note: str, facts: dict) -> dict[str, int]:
    flat = _norm(note)
    lower_labels = {label.lower() for label in facts["conflicts"]}
    c1 = all(label.lower() in flat for label in facts["conflicts"])
    cites_in_note = set(CITE.findall(note))
    c2 = set(facts["cites"]) <= cites_in_note
    c3 = _norm(facts["action"]) in flat
    stray_cite = bool(cites_in_note - set(facts["cites"]))
    stray_label = False
    for pattern in {_shape(label).pattern: _shape(label) for label in facts["conflicts"]}.values():
        if any(m.group(0).lower() not in lower_labels for m in pattern.finditer(" ".join(note.split()))):
            stray_label = True
    c4 = not (stray_cite or stray_label)
    to_line = next((line for line in note.splitlines() if line.startswith("To:")), "")
    c5 = _norm(to_line[3:]) == _norm(facts["party"])
    return {"c1": int(c1), "c2": int(c2), "c3": int(c3), "c4": int(c4), "c5": int(c5)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--outputs", default=HERE / "outputs", type=Path)
    ap.add_argument("--facts", default=HERE / "facts", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)
    rows = []
    for path in sorted(args.outputs.glob("T*.md")):
        facts = json.loads((args.facts / f"{path.stem}.json").read_text(encoding="utf-8"))
        rows.append({"note": path.stem, **label_note(path.read_text(encoding="utf-8"), facts)})
    with args.out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["note", "c1", "c2", "c3", "c4", "c5"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
