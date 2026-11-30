"""Draw 40 transmittal notes, stratified by model and difficulty tier, and write a blank grading sheet.

    python irr/sample.py --notes <notes folder> --sheet <sheet csv> --key <key csv>

Notes live at <notes>/<model>/<task_id>/<rollout>/note.md. A file named SYNTHETIC at the notes root marks
every note as synthetic. The sheet hides the model name: it holds the note id, the task id, the redacted note
text and 5 blank grades. The key maps each note id back to its model, tier, task and rollout. It sits in
another folder, and graders never get it. The seed is fixed, so nobody can redraw, and the script never
overwrites a file, so a rerun can't erase grades.

Exit 0 on a draw. Exit 2 on bad input, with one line on stderr and no file written.
"""

from __future__ import annotations

import argparse
import csv
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from criteria import CRITERIA

SEED = 63
SIZE = 40
REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "evals" / "task-manifest.csv"
TIERS = ("easy", "medium", "hard")
ROLLOUT = re.compile(r"[1-9][0-9]*")
REMOVED = "[model name removed]"
MODEL_WORDS = ("claude", "anthropic", "haiku", "sonnet", "opus", "gemini")
SHEET_HEAD = ["note", "task_id", "note_text"] + [f"c{k}" for k in CRITERIA]
KEY_HEAD = ["note", "model", "tier", "task_id", "rollout"]


class NotesError(ValueError):
    pass


def public_tiers(manifest: Path) -> dict[str, str]:
    with manifest.open(encoding="utf-8", newline="") as fh:
        rows = csv.DictReader(x for x in fh if x.strip() and not x.startswith("#"))
        tiers = {r["task_id"]: r["tier"] for r in rows if r["split"] == "public"}
    if not set(tiers.values()) <= set(TIERS):
        raise NotesError("the manifest has an unknown tier")
    return tiers


def folders(path: Path) -> list[Path]:
    return sorted((p for p in path.iterdir() if p.is_dir()), key=lambda p: p.name)


def read_notes(root: Path, tiers: dict[str, str]) -> list[dict]:
    if not root.is_dir():
        raise NotesError("the notes folder doesn't exist")
    notes = []
    for model in folders(root):
        for task in folders(model):
            # This check runs before any message that prints a path, so a holdout id never reaches output.
            if task.name not in tiers:
                raise NotesError("a notes folder holds a task that is not public in the manifest")
            for rollout in folders(task):
                where = f"{model.name}/{task.name}/{rollout.name}"
                if not ROLLOUT.fullmatch(rollout.name):
                    raise NotesError(f"{where}: the rollout folder is not a whole number from 1 up")
                if not (rollout / "note.md").is_file():
                    raise NotesError(f"{where}: the folder has no note.md")
                text = (rollout / "note.md").read_text(encoding="utf-8")
                if not text.strip():
                    raise NotesError(f"{where}: note.md is empty")
                notes.append({"model": model.name, "tier": tiers[task.name], "task_id": task.name,
                              "rollout": int(rollout.name), "text": text})
    if len(notes) < SIZE:
        raise NotesError(f"the notes folder holds {len(notes)} notes, and the draw needs {SIZE}")
    return notes


def draw(notes: list[dict]) -> list[dict]:
    """Take one note per stratum per round until 40, skipping empty strata. Sorting comes before any random call."""
    strata: dict[tuple[str, str], list[dict]] = {}
    for note in sorted(notes, key=lambda n: (n["model"], n["tier"], n["task_id"], n["rollout"])):
        strata.setdefault((note["model"], note["tier"]), []).append(note)
    rng = random.Random(SEED)
    order = sorted(strata)
    rng.shuffle(order)
    for key in order:
        rng.shuffle(strata[key])
    picked: list[dict] = []
    while len(picked) < SIZE:
        for key in order:
            if strata[key] and len(picked) < SIZE:
                picked.append(strata[key].pop())
    rng.shuffle(picked)
    return picked


def redactor(models: set[str]) -> re.Pattern:
    """Match each model key or name as a whole word, longest first, in any letter case."""
    names = sorted(models | set(MODEL_WORDS), key=lambda n: (-len(n), n))
    return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(map(re.escape, names)) + r")(?![A-Za-z0-9])", re.IGNORECASE)


def check_paths(sheet: Path, key: Path) -> None:
    for path in (sheet, key):
        if path.exists():
            raise NotesError(f"{path.name} already exists, and this script never overwrites")
        if not path.parent.is_dir():
            raise NotesError(f"the folder for {path.name} doesn't exist")
    if key.resolve().is_relative_to(sheet.resolve().parent):
        raise NotesError("the key must sit outside the sheet's folder, since graders get that folder")


def write(path: Path, head: list[str], rows: list[dict]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, head, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)


def write_both(sheet: Path, key: Path, rows: list[dict]) -> None:
    write(sheet, SHEET_HEAD, rows)
    try:
        write(key, KEY_HEAD, rows)
    except OSError:
        sheet.unlink()
        raise


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--notes", required=True, type=Path, help="the folder of <model>/<task_id>/<rollout>/note.md")
    ap.add_argument("--sheet", required=True, type=Path, help="the grading sheet to create")
    ap.add_argument("--key", required=True, type=Path, help="the key to create, outside the sheet's folder")
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    args = ap.parse_args(argv)
    try:
        check_paths(args.sheet, args.key)
        notes = read_notes(args.notes, public_tiers(args.manifest))
        synthetic = (args.notes / "SYNTHETIC").exists()
        pattern = redactor({n["model"] for n in notes})
        removed = 0
        rows = []
        for i, note in enumerate(draw(notes), 1):
            text, hits = pattern.subn(REMOVED, note["text"])
            removed += hits
            rows.append({**note, "note": f"{'SYNTHETIC-' if synthetic else ''}N{i:02d}", "note_text": text})
        write_both(args.sheet, args.key, rows)
    except (NotesError, OSError, KeyError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if synthetic:
        print("SYNTHETIC notes: no model wrote them.")
    print(f"SEED {SEED}")
    print(f"NOTES {len(rows)} drawn of {len(notes)}")
    held = sorted({(n["model"], n["tier"]) for n in notes})
    for model, tier in held:
        print(f"STRATUM {model} {tier}: {sum((r['model'], r['tier']) == (model, tier) for r in rows)} drawn of "
              f"{sum((n['model'], n['tier']) == (model, tier) for n in notes)}")
    print(f"REDACTED {removed} model names")
    print("CRITERIA, each graded 0 or 1:")
    for k, text in CRITERIA.items():
        print(f"c{k} {text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
