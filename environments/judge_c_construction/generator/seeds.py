"""Seed sets. Public runs use seeds 0 to 39; JUDGE_C_SEED_FILE swaps in a private list."""

from __future__ import annotations

import json
import os

PUBLIC_SEEDS: tuple[int, ...] = tuple(range(40))


def load_seeds() -> tuple[int, ...]:
    path = os.environ.get("JUDGE_C_SEED_FILE")
    if not path:
        return PUBLIC_SEEDS
    with open(path, encoding="utf-8") as fh:
        seeds = json.load(fh)
    if not isinstance(seeds, list) or not all(isinstance(s, int) and not isinstance(s, bool) for s in seeds):
        raise ValueError("JUDGE_C_SEED_FILE must hold a JSON list of integers")
    return tuple(seeds)
