"""Seeded fault schedule: 429s with Retry-After, 500s and one stale read."""

from __future__ import annotations

import json
import os
import random
import threading
from dataclasses import dataclass, field


@dataclass
class FaultConfig:
    seed: int = 0
    rate: float = 0.0
    kinds: list[int] = field(default_factory=lambda: [429, 500])
    retry_after_s: int = 1
    stale_reads: int = 0

    def __post_init__(self) -> None:
        if not 0.0 <= self.rate <= 1.0:
            raise ValueError("rate must be between 0 and 1")
        if not self.kinds or any(k not in (429, 500) for k in self.kinds):
            raise ValueError("kinds must be a non-empty subset of [429, 500]")
        if self.stale_reads not in (0, 1):
            raise ValueError("stale_reads must be 0 or 1")


def _fields(data: dict) -> dict:
    """Drop reserved keys that start with "_", such as the generator's "_canary" key."""
    return {k: v for k, v in data.items() if not k.startswith("_")}


def load_config(source: str | None = "env") -> FaultConfig | None:
    """Read the config from the JUDGE_C_FAULTS file. No file means no faults."""
    if source is None:
        return None
    path = os.environ.get("JUDGE_C_FAULTS") if source == "env" else source
    if not path:
        return None
    with open(path, encoding="utf-8") as fh:
        return FaultConfig(**_fields(json.load(fh)))


def coerce(value: FaultConfig | dict | None) -> FaultConfig | None:
    if value is None or isinstance(value, FaultConfig):
        return value
    return FaultConfig(**_fields(value))


class FaultSchedule:
    """Request n draws from random.Random(f"{seed}:{n}"). A third fault in a row is skipped."""

    def __init__(self, config: FaultConfig | None) -> None:
        self.config = config
        self.n = 0
        self._run = 0
        self._lock = threading.Lock()

    def decide(self, n: int) -> int | None:
        cfg = self.config
        if cfg is None or cfg.rate <= 0.0:
            return None
        rng = random.Random(f"{cfg.seed}:{n}")
        if rng.random() >= cfg.rate:
            return None
        return rng.choice(cfg.kinds)

    def next(self) -> int | None:
        """Return the fault for the next request, or None."""
        return self.next_numbered()[1]

    def next_numbered(self) -> tuple[int, int | None]:
        with self._lock:
            n = self.n
            self.n += 1
            kind = self.decide(n)
            if kind is not None and self._run >= 2:
                kind = None
            self._run = self._run + 1 if kind is not None else 0
            return n, kind
