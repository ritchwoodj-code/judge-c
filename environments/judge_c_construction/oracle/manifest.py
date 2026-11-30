"""Build the 50-task manifest: 5 slots per template, 40 public seeds and 10 holdout slots.

Public seeds are 4 * k + j, where k is the template's index (0 to 9) and j is its public slot (0 to 3).
public_rows() swaps in the replacement seed that generator/replacements.py lists for any rejected seed.
Holdout rows show only template, tier and difficulty. Their seeds come from a private file, and the full
holdout rows go only to the path given by --holdout-out.

Usage: python -m judge_c_construction.oracle.manifest --out evals/task-manifest.csv
       [--holdout-seeds seeds.json --holdout-out manifest.csv]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import tempfile
from pathlib import Path

from .. import grader
from ..generator import generate
from ..generator.canary import CANARY
from ..generator.difficulty import score, tier_of
from ..generator.knobs import TIER_KNOBS
from ..generator.replacements import replaced
from . import solve
from .local import local_client

TEMPLATES = ("T01", "T02", "T03", "T04", "T05", "T06", "T07", "T08", "T09", "T10")
TRADES = {
    "T01": "Mechanical terminal units", "T02": "Fire alarm", "T03": "All", "T04": "Electrical receptacles",
    "T05": "Doors and hardware", "T06": "Elevators", "T07": "Pumps", "T08": "All", "T09": "Multi-trade",
    "T10": "Closeout",
}
LONG_HORIZON_TEMPLATES = ("T01", "T05", "T08", "T09", "T10")
SLOT_TIERS_SHORT = ("easy", "easy", "medium", "medium", "hard")
SLOT_TIERS_LONG = ("easy", "medium", "medium", "hard", "hard")
HOLDOUT_TIER = {"T01": "medium", "T02": "easy", "T03": "medium", "T04": "hard", "T05": "hard", "T06": "easy",
                "T07": "medium", "T08": "easy", "T09": "medium", "T10": "hard"}
COLUMNS = ("task_id", "template", "trade", "split", "seed", "tier", "difficulty", "difficulty_score",
           "oracle_calls", "long_horizon", "canary")
LONG_HORIZON_CALLS = 15
PRIVATE = "private"


def slots():
    """Yield (template, slot, tier, split, seed_key) for all 50 slots in template order."""
    for k, template in enumerate(TEMPLATES):
        tiers = SLOT_TIERS_LONG if template in LONG_HORIZON_TEMPLATES else SLOT_TIERS_SHORT
        holdout_slot = tiers.index(HOLDOUT_TIER[template])
        j = 0
        for i, tier in enumerate(tiers):
            if i == holdout_slot:
                yield template, i + 1, tier, "holdout", k
            else:
                yield template, i + 1, tier, "public", 4 * k + j
                j += 1


def oracle_calls(template: str, seed: int, tier: str) -> int:
    """Run the real oracle on a fresh copy of the task and return its tool-call count."""
    with tempfile.TemporaryDirectory(prefix="judge-c-manifest-") as tmp:
        task_dir = generate(template, seed, tier, Path(tmp) / "task")
        trace = solve(template, local_client(task_dir))
        result = grader.grade(task_dir)
        if result["score"] != 1.0:
            raise RuntimeError(f"oracle scored {result['score']} on {template} {tier}")
        return trace.count


def _row(template, slot, tier, split, seed, calls) -> dict:
    knobs = TIER_KNOBS[template][tier]
    if calls == PRIVATE:
        long_horizon = PRIVATE
    else:
        long_horizon = "yes" if calls >= LONG_HORIZON_CALLS else "no"
    return {"task_id": f"{template}-{slot}", "template": template, "trade": TRADES[template], "split": split,
            "seed": seed, "tier": tier, "difficulty": tier_of(knobs), "difficulty_score": score(knobs),
            "oracle_calls": calls, "long_horizon": long_horizon, "canary": CANARY}


def public_rows() -> list[dict]:
    rows = []
    for template, slot, tier, split, key in slots():
        if split == "public":
            seed = replaced(template, tier, key)
            rows.append(_row(template, slot, tier, split, seed, oracle_calls(template, seed, tier)))
        else:
            rows.append(_row(template, slot, tier, split, PRIVATE, PRIVATE))
    return rows


def holdout_rows(seeds: list[int]) -> list[dict]:
    rows = []
    for template, slot, tier, split, key in slots():
        if split == "holdout":
            seed = seeds[key]
            rows.append(_row(template, slot, tier, split, seed, oracle_calls(template, seed, tier)))
    return rows


def render(rows: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--holdout-seeds", type=Path)
    parser.add_argument("--holdout-out", type=Path)
    args = parser.parse_args(argv)
    rows = public_rows()
    _write(args.out, render(rows))
    print(f"wrote {args.out} with {len(rows)} rows")
    if args.holdout_seeds and args.holdout_out:
        seeds = json.loads(args.holdout_seeds.read_text(encoding="utf-8"))
        held = holdout_rows(seeds)
        _write(args.holdout_out, render(held))
        print(f"wrote the holdout manifest with {len(held)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
