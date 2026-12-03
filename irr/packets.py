"""Build one grading packet per sampled note: the task prompt, its truth and the facts each criterion needs.

    uv run --frozen --project environments/judge_c_construction python -I irr/packets.py \
        --key irr/key/key.csv --out irr/sample/packets.json --work <empty scratch folder>

Every rater gets the same packet beside the note: rater J, Judge A and Judge B. A packet holds the task id,
the template, the prompt, truth.json without its canary, the correct party, the required action and the
id-to-number lookups for submittals and RFIs. It never holds the model name. The script regenerates each
public task from its manifest seed with the public generator, once per task. It refuses a holdout task and
never prints its id. It never overwrites the output.

    uv run --frozen --project environments/judge_c_construction python -I irr/packets.py \
        --key irr/key/key.csv --data --match-v1 irr/sample/packets.json \
        --out irr/sample/packets-v2.json --work <empty scratch folder>

--data adds each task's data to its packet: every database table but meta, with its columns and its rows in
id order, and every workspace file by its workspace path. The canary line comes out of each file, and the run
stops when the word canary still appears anywhere in the output. --data needs --match-v1, which stops the run
when any v1 field of a regenerated packet differs from the stored v1 packet, so v2 packets carry the same truth.

Exit 0 on a run. Exit 2 on bad input, with one line on stderr.
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
# The required action for each template's outgoing transmittal, in the words of the task prompts.
REQUIRED_ACTION = {
    "T01": "revise the access-panel count", "T02": "reject each listed submittal", "T03": "close each listed RFI",
    "T04": "correct each listed change-order line", "T05": "reject each listed submittal",
    "T06": "reject each listed submittal", "T07": "reject each listed submittal",
    "T08": "send a review reminder for each listed submittal", "T09": "update each listed item to its new room",
    "T10": "file an RFI for each missing closeout document",
}
# The architect gets review reminders and closeout RFIs. The contractor gets every other transmittal.
ARCHITECT_TEMPLATES = {"T08", "T10"}
LOOKUP_TABLES = ("submittal_log", "rfis")
# The fields every packet held in v1. --match-v1 compares exactly these.
V1_FIELDS = ("task_id", "template", "prompt", "truth", "correct_party", "required_action", "lookups")
# The start of the canary line the generator writes first in every workspace data file.
CANARY_PREFIX = "judge-c-generated canary"


def make_task(template: str, seed: int, tier: str, out: Path) -> Path:
    from judge_c_construction.generator import generate

    return generate(template, seed, tier, out, preflight=False)


def manifest_rows(manifest: Path) -> dict[str, dict]:
    with manifest.open(encoding="utf-8", newline="") as fh:
        return {r["task_id"]: r for r in csv.DictReader(x for x in fh if x.strip() and not x.startswith("#"))}


def task_data(task_dir: Path) -> dict:
    """Every table but meta and every workspace file of one task, with each canary line removed."""
    con = sqlite3.connect(f"file:{task_dir / 'judge_c.db'}?mode=ro", uri=True)
    try:
        names = sorted(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'"))
        tables = {}
        for name in names:
            if name == "meta":
                continue
            cur = con.execute(f"SELECT * FROM {name} ORDER BY id")
            tables[name] = {"columns": [d[0] for d in cur.description], "rows": [list(r) for r in cur.fetchall()]}
    finally:
        con.close()
    workspace = task_dir / "workspace"
    files = {}
    for path in (p for p in workspace.rglob("*") if p.is_file()):
        text = path.read_text(encoding="utf-8")
        files[path.relative_to(workspace).as_posix()] = "".join(
            line for line in text.splitlines(keepends=True) if CANARY_PREFIX not in line)
    return {"tables": tables, "files": dict(sorted(files.items()))}


def packet(task_dir: Path, task_id: str, template: str, data: bool = False) -> dict:
    truth = json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))
    truth.pop("_canary", None)
    prompt = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))["prompt"]
    con = sqlite3.connect(f"file:{task_dir / 'judge_c.db'}?mode=ro", uri=True)
    try:
        architect, contractor = con.execute("SELECT architect, contractor FROM projects ORDER BY id LIMIT 1").fetchone()
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        lookups = {t: {str(i): n for i, n in con.execute(f"SELECT id, number FROM {t} ORDER BY id")}
                   for t in LOOKUP_TABLES if t in tables}
    finally:
        con.close()
    out = {"task_id": task_id, "template": template, "prompt": prompt, "truth": truth,
           "correct_party": architect if template in ARCHITECT_TEMPLATES else contractor,
           "required_action": REQUIRED_ACTION[template], "lookups": lookups}
    if data:
        out["data"] = task_data(task_dir)
    return out


def v1_mismatches(out: dict, v1: dict) -> list[str]:
    """Each note whose regenerated v1 fields differ from the stored v1 packet, or that the v1 file lacks."""
    def norm(p):
        return json.loads(json.dumps({k: p.get(k) for k in V1_FIELDS}, sort_keys=True))
    return [note for note, p in out.items() if note not in v1 or norm(p) != norm(v1[note])]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--key", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--work", required=True, type=Path, help="an empty folder for the regenerated tasks")
    ap.add_argument("--manifest", type=Path, default=REPO / "evals" / "task-manifest.csv")
    ap.add_argument("--data", action="store_true", help="add every table and workspace file of each task")
    ap.add_argument("--match-v1", type=Path, help="stored v1 packets.json that the regenerated v1 fields must match")
    args = ap.parse_args(argv)
    try:
        if args.data and not args.match_v1:
            raise ValueError("--data needs --match-v1, so the v2 packets provably carry the v1 truth")
        if args.out.exists():
            raise ValueError(f"{args.out.name} already exists, and this script never overwrites")
        rows = manifest_rows(args.manifest)
        with args.key.open(encoding="utf-8-sig", newline="") as fh:
            notes = [(r["note"], r["task_id"]) for r in csv.DictReader(fh)]
        # This check runs before anything prints a task id, so a holdout id never reaches output.
        if any(rows.get(t, {}).get("split") != "public" for _n, t in notes):
            raise ValueError("the key holds a task that is not public in the manifest")
        built: dict[str, dict] = {}
        out = {}
        for note, task_id in notes:
            if task_id not in built:
                row = rows[task_id]
                task_dir = make_task(row["template"], int(row["seed"]), row["tier"], args.work / task_id)
                built[task_id] = packet(task_dir, task_id, row["template"], args.data)
            out[note] = built[task_id]
        if args.match_v1:
            bad = v1_mismatches(out, json.loads(args.match_v1.read_text(encoding="utf-8")))
            if bad:
                raise ValueError(f"v1 fields differ from {args.match_v1.name} on {', '.join(bad)}")
        text = json.dumps(out, indent=1, sort_keys=True) + "\n"
        if args.data and "canary" in text.lower():
            raise ValueError("the output still holds the word canary, so nothing was written")
        args.out.write_text(text, encoding="utf-8", newline="\n")
    except (ValueError, OSError, KeyError, json.JSONDecodeError, sqlite3.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"PACKETS {len(out)} notes, {len(built)} tasks")
    if args.match_v1:
        print(f"MATCH-V1 {len(out)} of {len(out)} notes match {args.match_v1.name} on {', '.join(V1_FIELDS)}")
    if args.data:
        sizes = {note: len(json.dumps(p, indent=1, sort_keys=True)) for note, p in out.items()}
        top = max(sizes, key=sizes.get)
        print(f"PACKET CHARS max {sizes[top]} on {top}, total {sum(sizes.values())} over {len(sizes)} notes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
