"""List a run's failed rollouts and draw the 20 percent sample that Joseph confirms.

    python taxonomy/sample.py --run evals/runs/pilot

The run folder holds status.json, whose keys name the planned <model>/<task>/<rollout> folders. A rollout
fails when its score is below 1.0. The script skips and counts VOID rollouts, and never reads attempts/.
The sample size is 20 percent of the failures, rounded up. The seed is fixed, so nobody can redraw.
The script writes no file and no label.

Exit 0 on a draw. Exit 2 on bad input, with one line on stderr.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import re
import sys
from pathlib import Path

SEED = 63
REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "evals" / "task-manifest.csv"
# The same 5 files that runners/analyze.mjs requires of a finished rollout.
INPUTS = ("done.json", "score.json", "usage.json", "tools.jsonl", "audit.txt")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,60}")
ROLLOUT = re.compile(r"[1-9][0-9]*")


class RunError(ValueError):
    pass


def public_tasks(manifest: Path) -> set[str]:
    with manifest.open(encoding="utf-8", newline="") as fh:
        rows = csv.DictReader(x for x in fh if x.strip() and not x.startswith("#"))
        return {r["task_id"] for r in rows if r["split"] == "public"}


def load_json(path: Path, where: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise RunError(f"{where}: {path.name} is not readable JSON") from exc


def planned(root: Path, public: set[str]) -> list[tuple[str, str, int]]:
    path = root / "status.json"
    if not path.is_file():
        raise RunError("the run folder has no status.json")
    status = load_json(path, "run root")
    if not isinstance(status, dict) or not status:
        raise RunError("status.json plans no rollout")
    out = []
    for key in status:
        parts = key.split("/")
        if len(parts) != 3 or not all(NAME.fullmatch(p) for p in parts[:2]) or not ROLLOUT.fullmatch(parts[2]):
            raise RunError("a status.json key is not model/task/rollout")
        # This check runs before any message that prints a key, so a holdout id never reaches output.
        if parts[1] not in public:
            raise RunError("a planned task is not a public task in the manifest")
        out.append((parts[0], parts[1], int(parts[2])))
    return sorted(out)


def check_strays(root: Path, keys: set[str]) -> None:
    folders = {"/".join(p.relative_to(root).parts) for p in root.glob("*/*/*") if p.is_dir()}
    stray = len(folders - keys)
    if stray:
        raise RunError(f"{stray} rollout folders have no status key")


def read_score(folder: Path, key: str, task: str) -> float:
    data = load_json(folder / "score.json", key)
    score = data.get("score") if isinstance(data, dict) else None
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 1:
        raise RunError(f"{key}: score.json has no score from 0 to 1")
    if data.get("task_id") != task:
        raise RunError(f"{key}: score.json has the wrong task_id")
    return score


def survey(root: Path, public: set[str]):
    """The failures with their scores, plus the counts of scored, VOID, missing and planned rollouts."""
    plan = planned(root, public)
    check_strays(root, {f"{m}/{t}/{r}" for m, t, r in plan})
    failures, scored, voids, missing = [], 0, 0, 0
    for model, task, number in plan:
        key = f"{model}/{task}/{number}"
        folder = root / model / task / str(number)
        audit = folder / "audit.txt"
        if audit.is_file() and any(x.startswith("VOID") for x in audit.read_text(encoding="utf-8").splitlines()):
            voids += 1
        elif not all((folder / f).is_file() for f in INPUTS):
            missing += 1
        else:
            scored += 1
            score = read_score(folder, key, task)
            if score < 1:
                failures.append((key, score))
    return failures, scored, voids, missing, len(plan)


def draw(failures: list) -> list:
    """20 percent of the failures rounded up, drawn with the fixed seed and kept in list order."""
    picked = random.Random(SEED).sample(range(len(failures)), (len(failures) + 4) // 5)
    return [failures[i] for i in sorted(picked)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, type=Path, help="the run folder that holds status.json")
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    ap.add_argument("--partial", action="store_true", help="accept a run with missing rollouts")
    args = ap.parse_args(argv)
    try:
        failures, scored, voids, missing, total = survey(args.run, public_tasks(args.manifest))
        if missing and not args.partial:
            raise RunError(f"{missing} of {total} planned rollouts are missing; pass --partial to draw anyway")
    except (RunError, OSError, KeyError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if (args.run / "SYNTHETIC").exists():
        print("SYNTHETIC run: no model produced these rollouts.")
    if missing:
        print(f"PARTIAL {missing} of {total} planned rollouts are missing")
    print(f"SEED {SEED}")
    print(f"POPULATION scored {scored}, failures {len(failures)}, VOID {voids}, missing {missing}, planned {total}")
    for key, score in failures:
        print(f"FAILURE {key} score {score}")
    sample = draw(failures)
    print(f"SAMPLE {len(sample)} of {len(failures)} failures")
    for key, score in sample:
        print(f"DRAWN {key} score {score}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
