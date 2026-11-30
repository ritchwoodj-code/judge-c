"""task_prompt(tools): the task prompt an agent receives, read from task.json beside the workspace.

The prompt is given to every agent up front, so reading it costs no tool call.
"""

from __future__ import annotations

import json


def task_prompt(tools) -> str:
    task = json.loads((tools.workspace.parent / "task.json").read_text(encoding="utf-8"))
    return task["prompt"]
