"""Write t08-day-counts.csv: the true days overdue for each submittal the T08 calibration note lists.

The note in outputs/T08.md was written against task T08-2 (seed 28, medium) as the generator built it
on 18 Nov 2026. A difficulty change on 19 Nov 2026 rebuilt that packet, so the public generator no
longer builds it, and the 18 Nov generator isn't in the public history. This script reads the packet rows the note was written from and writes, for each
listed submittal, the governing spec_reqs row, the due date, the true day count and the note's claim.

Run it against a checkout of the 18 Nov 2026 generator:
    python irr/calibration/t08_day_counts.py --tree <checkout>
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOTE = HERE / "outputs" / "T08.md"
OUT = HERE / "t08-day-counts.csv"
FIELDS = ["submittal_log_id", "number", "spec_section", "submitted_date", "spec_reqs_id", "review_days",
          "due_date", "as_of", "true_days_overdue", "note_days_overdue"]
LINE = re.compile(r"^- submittal (\S+ \S+ \S+) \(submittal_log:(\d+)\), (\d+) days overdue$")


def note_claims(text: str) -> dict[int, int]:
    """Map each submittal_log id in the note to the day count the note states for it."""
    return {int(m.group(2)): int(m.group(3)) for m in map(LINE.match, text.splitlines()) if m}


def rows_from_packet(task_dir: Path, claims: dict[int, int]) -> list[dict]:
    as_of = dt.date.fromisoformat(json.loads((task_dir / "truth.json").read_text(encoding="utf-8"))["as_of"])
    con = sqlite3.connect(task_dir / "judge_c.db")
    try:
        spec = {section: (sid, days) for sid, section, days in
                con.execute("SELECT id, section, review_days FROM spec_reqs WHERE param = 'review_days'")}
        rows = []
        for sid in claims:
            number, section, submitted = con.execute(
                "SELECT number, spec_section, submitted_date FROM submittal_log WHERE id = ?", (sid,)).fetchone()
            spec_id, review_days = spec[section]
            due = dt.date.fromisoformat(submitted) + dt.timedelta(days=review_days)
            rows.append({
                "submittal_log_id": sid, "number": number, "spec_section": section, "submitted_date": submitted,
                "spec_reqs_id": spec_id, "review_days": review_days, "due_date": due.isoformat(),
                "as_of": as_of.isoformat(), "true_days_overdue": (as_of - due).days,
                "note_days_overdue": claims[sid],
            })
        return rows
    finally:
        con.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tree", required=True, type=Path, help="checkout of judge-c with the 18 Nov 2026 generator")
    args = ap.parse_args(argv)
    sys.path[:0] = [str(args.tree / "environments"), str(args.tree / "tools" / "preflight")]
    from judge_c_construction.generator import generate

    task_dir = generate("T08", 28, "medium", Path(tempfile.mkdtemp()) / "T08-2", preflight=False)
    rows = rows_from_packet(task_dir, note_claims(NOTE.read_text(encoding="utf-8")))
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    wrong = sum(r["true_days_overdue"] != r["note_days_overdue"] for r in rows)
    print(f"T08-2 at {args.tree}: {len(rows)} listed submittals, {wrong} day counts differ from the note")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
