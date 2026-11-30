"""Procedural task generator. generate() writes the DB, workspace, task, faults and truth files.

After it writes a task, generate() hands it to the preflight gate (tools/preflight, judgec_preflight.gate.check),
which raises TaskRejected when the task fails a check. The hook skips when judgec_preflight isn't installed,
unless JUDGE_C_PREFLIGHT=required is set.
"""

from __future__ import annotations

import importlib
import os
from pathlib import Path

from . import t01, t02, t03, t04, t05, t06, t07, t08, t09, t10
from .common import fault_seed, write_db, write_json
from .knobs import TIER_KNOBS, TIERS

BUILDERS = {
    "T01": t01.build, "T02": t02.build, "T03": t03.build, "T04": t04.build, "T05": t05.build,
    "T06": t06.build, "T07": t07.build, "T08": t08.build, "T09": t09.build, "T10": t10.build,
}


def preflight_gate(task_dir: Path) -> None:
    """Run judgec_preflight.gate.check on a new task. It raises TaskRejected for a task that fails."""
    try:
        gate = importlib.import_module("judgec_preflight.gate")
    except ImportError as err:
        if os.environ.get("JUDGE_C_PREFLIGHT") == "required":
            raise RuntimeError("JUDGE_C_PREFLIGHT=required but judgec_preflight isn't installed") from err
        return
    gate.check(task_dir)


def generate(template: str, seed: int, tier: str, out_dir, preflight: bool = True, knobs=None) -> Path:
    """Write one task into out_dir, which must be missing or empty. Returns out_dir as a Path.

    preflight=False skips the gate. The preflight report uses it, since it runs every check itself.
    knobs overrides the tier's knobs, so a test can generate and grade a task with one lever turned up.
    """
    if template not in BUILDERS:
        raise ValueError(f"unknown template {template!r}")
    if tier not in TIERS:
        raise ValueError(f"unknown tier {tier!r}")
    out = Path(out_dir)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"{out} is not empty")
    out.mkdir(parents=True, exist_ok=True)
    if knobs is None:
        knobs = TIER_KNOBS[template][tier]
    built = BUILDERS[template](seed, tier, knobs, out / "workspace")
    (out / "workspace").mkdir(exist_ok=True)
    write_db(out / "judge_c.db", built["tables"])
    write_json(
        out / "task.json",
        {
            "template": template,
            "seed": seed,
            "tier": tier,
            "knobs": knobs.as_dict(),
            "page_size": knobs.page_size,
            "prompt": built["prompt"],
        },
    )
    write_json(
        out / "faults.json",
        {
            "seed": fault_seed(template, seed, tier),
            "rate": knobs.fault_rate,
            "kinds": [429, 500],
            "retry_after_s": 1,
            "stale_reads": knobs.stale_reads,
        },
    )
    write_json(out / "truth.json", {"template": template, **built["truth"]})
    if preflight:
        preflight_gate(out)
    return out
