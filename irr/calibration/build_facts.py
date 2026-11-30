"""Write facts/<template>.json for the first public task of each template.

Each facts file holds what a correct transmittal note must contain: the conflict labels, the table:id
cites, the required action and the addressed party. The script generates each task into a scratch
directory with preflight=False, then reads the labels and cites from judgec_preflight.rubric.

Run it with a Python that has both judge_c_construction and judgec_preflight installed:
    python irr/calibration/build_facts.py --scratch ops/proof/U36/scratch
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = ROOT / "evals" / "task-manifest.csv"


def first_public_tasks() -> list[dict]:
    seen: dict[str, dict] = {}
    with MANIFEST.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["split"] == "public" and row["template"] not in seen:
                seen[row["template"]] = row
    return [seen[t] for t in sorted(seen)]


def facts_for(row: dict, scratch: Path) -> dict:
    from judge_c_construction.generator import generate
    from judgec_preflight import rubric

    template, seed, tier = row["template"], int(row["seed"]), row["tier"]
    task_dir = generate(template, seed, tier, scratch / row["task_id"], preflight=False)
    found = rubric.conflicts(task_dir)
    con = sqlite3.connect(task_dir / "judge_c.db")
    try:
        architect, contractor = con.execute(
            "SELECT architect, contractor FROM projects ORDER BY id LIMIT 1").fetchone()
    finally:
        con.close()
    role = rubric.PARTY.get(template, "contractor")
    party, wrong = (architect, contractor) if role == "architect" else (contractor, architect)
    return {
        "task_id": row["task_id"], "template": template, "seed": seed, "tier": tier,
        "canary": row["canary"],
        "conflicts": [label for label, _cite in found],
        "cites": sorted({cite for _label, cite in found}),
        "action": rubric.ACTION[template],
        "party": party,
        "wrong_party": wrong,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scratch", required=True, type=Path)
    ap.add_argument("--out", default=HERE / "facts", type=Path)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    for row in first_public_tasks():
        facts = facts_for(row, args.scratch)
        path = args.out / f"{facts['template']}.json"
        path.write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(f"{facts['template']} {facts['task_id']} seed {facts['seed']} {facts['tier']}: "
              f"{len(facts['conflicts'])} conflicts, {len(facts['cites'])} cites, party {facts['party']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
