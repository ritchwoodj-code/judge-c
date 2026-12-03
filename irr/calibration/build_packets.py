"""Write sheet.csv and packets.json so Judge A can grade the 10 calibration notes like the IRR notes.

Each packet has the shape irr/packets.py gives the IRR notes: prompt, truth, correct party, required action
and lookups. The task behind each note is the one its facts file names. The notes were written against the
generator as of 18 Nov 2026, and a later difficulty change rebuilt the T08-2 packet, so --tree must point at a
checkout of that generator. The script refuses when a rebuilt task's conflicts differ from its facts file.
It reads those conflicts with the private preflight rubric, so only a checkout that holds
tools/preflight/judgec_preflight can rerun it. The committed sheet.csv and packets.json are the public record.

    python irr/calibration/build_packets.py --tree <checkout of the 18 Nov 2026 generator>

Then grade and score:
    python irr/raters.py --rater A --notes all --sheet irr/calibration/sheet.csv \
        --packets irr/calibration/packets.json --out irr/calibration/judge-a.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tree", required=True, type=Path, help="checkout of judge-c with the 18 Nov 2026 generator")
    args = ap.parse_args(argv)
    sys.path[:0] = [str(args.tree / "environments"), str(args.tree / "tools" / "preflight"), str(REPO / "irr")]
    from judge_c_construction.generator import generate
    from judgec_preflight import rubric
    import packets as irr_packets

    scratch = Path(tempfile.mkdtemp())
    sheet, pack = [], {}
    for facts_path in sorted((HERE / "facts").glob("T*.json")):
        facts = json.loads(facts_path.read_text(encoding="utf-8"))
        note = facts_path.stem
        task_dir = generate(facts["template"], facts["seed"], facts["tier"], scratch / facts["task_id"], preflight=False)
        if [label for label, _cite in rubric.conflicts(task_dir)] != facts["conflicts"]:
            print(f"error: {facts['task_id']} conflicts differ from facts/{note}.json; wrong generator tree", file=sys.stderr)
            return 2
        pack[note] = irr_packets.packet(task_dir, facts["task_id"], facts["template"])
        text = (HERE / "outputs" / f"{note}.md").read_text(encoding="utf-8")
        sheet.append({"note": note, "task_id": facts["task_id"], "note_text": text})
    with (HERE / "sheet.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["note", "task_id", "note_text"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(sheet)
    (HERE / "packets.json").write_text(json.dumps(pack, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote sheet.csv and packets.json for {len(sheet)} notes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
