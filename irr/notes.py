"""Pull each public rollout's closing report out of its raw transcript, as the note that raters grade.

    python irr/notes.py --kept <kept root> --out <notes folder> [--runs-root evals/runs/full]

The v1 tasks never ask the agent for a separate transmittal note. The one free-text message every rollout
writes is its closing report: the last `result` event in the Claude Code transcript. This script writes that
text to <out>/<model>/<task_id>/<rollout>/note.md, the layout irr/sample.py reads.

The kept root holds one folder per launch, U-full-<model>-<task>-<rollout>-<YYYYMMDD-HHMMSS>, each with
raw/transcript.jsonl. The latest stamp wins per rollout, as in evals/body_fields.py. Rollout keys come from
<runs-root>/status.json. Keys on tasks that are not public in the manifest are skipped, and no skipped id
reaches the output. A rollout with no transcript, no result event, an error ending or an empty result gets
no note, and the script counts it by reason.

Exit 0 on a run. Exit 2 on bad input, with one line on stderr.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LAUNCH_RX = re.compile(r"^U-full-(claude-[a-z]+-\d+-\d+)-(T\d\d-\d+)-(\d+)-(\d{8}-\d{6})$")


def public_tasks(manifest: Path) -> set[str]:
    with manifest.open(encoding="utf-8", newline="") as fh:
        rows = csv.DictReader(x for x in fh if x.strip() and not x.startswith("#"))
        return {r["task_id"] for r in rows if r["split"] == "public"}


def latest_transcripts(kept: Path) -> dict[tuple[str, str, str], Path]:
    latest = {}
    for d in kept.iterdir():
        m = LAUNCH_RX.match(d.name)
        if not d.is_dir() or not m:
            continue
        key, stamp = m.group(1, 2, 3), m.group(4)
        if key not in latest or stamp > latest[key][0]:
            latest[key] = (stamp, d / "raw" / "transcript.jsonl")
    return {k: v[1] for k, v in latest.items()}


def closing_report(transcript: Path) -> tuple[str | None, str]:
    """(report text, reason). The text is None when the rollout left no report, and reason says why."""
    if not transcript.is_file():
        return None, "no transcript"
    last = None
    for line in transcript.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get("type") == "result":
            last = event
    if last is None:
        return None, "no result event"
    if last.get("subtype") != "success":
        return None, str(last.get("subtype"))
    text = last.get("result")
    if not isinstance(text, str) or not text.strip():
        return None, "empty result"
    return text.strip() + "\n", "ok"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kept", required=True, type=Path, help="the folder of launch folders")
    ap.add_argument("--out", required=True, type=Path, help="the notes folder to create")
    ap.add_argument("--runs-root", type=Path, default=REPO / "evals" / "runs" / "full")
    ap.add_argument("--manifest", type=Path, default=REPO / "evals" / "task-manifest.csv")
    args = ap.parse_args(argv)
    try:
        if args.out.exists() and any(args.out.iterdir()):
            raise ValueError(f"{args.out.name} is not empty, and this script never overwrites")
        public = public_tasks(args.manifest)
        keys = json.loads((args.runs_root / "status.json").read_text(encoding="utf-8"))
        transcripts = latest_transcripts(args.kept)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    written, skipped, missing = 0, 0, collections.Counter()
    for key in sorted(keys):
        model, task, rollout = key.split("/")
        if task not in public:
            skipped += 1
            continue
        path = transcripts.get((model, task, rollout))
        text, reason = closing_report(path) if path else (None, "no transcript")
        if text is None:
            missing[reason] += 1
            continue
        target = args.out / model / task / rollout / "note.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        written += 1
    print(f"NOTES {written} written")
    for reason, count in sorted(missing.items()):
        print(f"NO NOTE {reason} {count}")
    if skipped:
        print(f"SKIPPED {skipped} rollouts on tasks that are not public")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
