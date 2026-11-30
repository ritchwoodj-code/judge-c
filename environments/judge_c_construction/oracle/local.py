"""local_client(task_dir): a ToolClient wired to an in-process copy of the app, for tests and the manifest."""

from __future__ import annotations

import json
from pathlib import Path

from .tools import ToolClient


def local_client(task_dir) -> ToolClient:
    from fastapi.testclient import TestClient

    from ..app.main import create_app

    task_dir = Path(task_dir)
    task = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    faults = json.loads((task_dir / "faults.json").read_text(encoding="utf-8"))
    app = create_app(task_dir / "judge_c.db", task_dir / "api_log.jsonl", task["page_size"], faults=faults)
    http = TestClient(app)

    def transport(method, path, params, body):
        resp = http.request(method, path, params=params, json=body if method == "POST" else None)
        try:
            payload = resp.json()
        except ValueError:
            payload = resp.text
        return {"status": resp.status_code, "retry_after": resp.headers.get("retry-after"), "body": payload}

    return ToolClient(task_dir / "workspace", task_dir / "judge_c.db", transport, sleep=lambda _s: None)
