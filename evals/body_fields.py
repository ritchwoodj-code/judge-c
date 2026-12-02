"""Audit the POST bodies that agents sent in the v1 public run for fields the app never declared.

Usage (from the repo root):
  uv run --project environments/judge_c_construction python -I evals/body_fields.py --transcripts <kept root>
      [--runs-root evals/runs/full] [--out evals/full/undeclared-body-fields.csv]

The kept root holds one folder per launch, U-full-<model>-<task>-<rollout>-<YYYYMMDD-HHMMSS>, each
with raw/transcript.jsonl (Claude Code stream-json). The latest stamp wins per rollout. Every
api_post tool_use in that transcript is read once per tool_use id; its body may be an object or a
JSON string. The route comes from the POST routes of the v1 app's route table, and the declared fields
come from the pydantic model_fields of each route's body model, imported read-only from
judge_c_construction.app.main. The app's pydantic models ignore undeclared fields, so an undeclared
key never reaches the database or the grader.

Each public rollout in <runs-root>/status.json gets one CSV row per route it posted to, or one row
with route `none` when it posted nothing. The script exits 1, and writes no CSV, when a rollout has
no transcript, when its api_post count differs from the api_post lines in its tools.jsonl, when a
body is neither an object nor a JSON object string, or when a post hits no POST route. The CSV
holds no paths.
"""

import argparse
import csv
import inspect
import io
import json
import re
import sys
from pathlib import Path

from judge_c_construction.app import main as app_main

REPO = Path(__file__).resolve().parents[1]
LAUNCH_RX = re.compile(r"^U-full-(claude-[a-z]+-\d+-\d+)-(T\d\d-\d+)-(\d+)-(\d{8}-\d{6})$")
HEADER = ["model", "task", "rollout", "score", "route", "posts", "posts_with_undeclared", "undeclared_keys"]


def route_models():
    """{route label: body model name} for the POST routes of the v1 app (no write contract, no faults).

    The routes come from the app's own route table, so they follow app/main.py however it registers them.
    """
    app = app_main.create_app(contract=None, faults=None)
    out = {}
    for route in app.routes:
        if "POST" not in (getattr(route, "methods", None) or ()):
            continue
        body = inspect.signature(route.endpoint).parameters.get("body")
        if body is not None:
            # app/main.py postpones annotations, so the body model arrives as its name.
            ann = body.annotation
            out[re.sub(r"\{[^}]+\}", "{id}", route.path)] = ann if isinstance(ann, str) else ann.__name__
    return out


def declared_fields():
    """{body model name: set of declared field names}."""
    return {name: set(getattr(app_main, name).model_fields) for name in set(route_models().values())}


def route_of(path, routes):
    """The route label a request path hits, or None when no route matches."""
    p = "/" + str(path).split("?")[0].strip("/")
    for label in routes:
        if re.fullmatch(re.escape(label).replace(re.escape("{id}"), "[^/]+"), p):
            return label
    return None


def latest_transcripts(kept):
    """{(model, task, rollout): transcript path} for the latest stamp of each rollout key."""
    latest = {}
    for d in Path(kept).iterdir():
        m = LAUNCH_RX.match(d.name)
        if not d.is_dir() or not m:
            continue
        key, stamp = m.group(1, 2, 3), m.group(4)
        if key not in latest or stamp > latest[key][0]:
            latest[key] = (stamp, d / "raw" / "transcript.jsonl")
    return {k: v[1] for k, v in latest.items()}


def posts_in(transcript):
    """[(path, body keys)] for each api_post tool_use, once per tool_use id, in transcript order.
    Body keys are None when the body is neither an object nor a JSON string holding one."""
    seen = set()
    posts = []
    for line in Path(transcript).read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict) or event.get("type") != "assistant":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use" or not str(block.get("name", "")).endswith("api_post"):
                continue
            if block.get("id") in seen:
                continue
            seen.add(block.get("id"))
            args = block.get("input") or {}
            body = args.get("body")
            if isinstance(body, str):
                try:
                    body = json.loads(body)
                except json.JSONDecodeError:
                    body = None
            posts.append((args.get("path", ""), sorted(body) if isinstance(body, dict) else None))
    return posts


def tools_post_count(rollout_dir):
    count = 0
    for line in (rollout_dir / "tools.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            if json.loads(line).get("tool") == "api_post":
                count += 1
        except (json.JSONDecodeError, AttributeError):
            continue
    return count


def audit(kept, runs_root):
    """(rows, problems) for every rollout key in <runs_root>/status.json."""
    routes = route_models()
    fields = declared_fields()
    transcripts = latest_transcripts(kept)
    status = json.loads((runs_root / "status.json").read_text(encoding="utf-8"))
    rows, problems = [], []
    for key in sorted(status, key=lambda k: (k.split("/")[0], k.split("/")[1], int(k.split("/")[2]))):
        model, task, rollout = key.split("/")
        rdir = runs_root / model / task / rollout
        path = transcripts.get((model, task, rollout))
        if not path or not path.is_file():
            problems.append(f"NO-TRANSCRIPT {key}")
            continue
        posts = posts_in(path)
        want = tools_post_count(rdir)
        if len(posts) != want:
            problems.append(f"COUNT-MISMATCH {key} transcript={len(posts)} tools.jsonl={want}")
            continue
        score = float(json.loads((rdir / "score.json").read_text(encoding="utf-8"))["score"])
        per_route = {}
        broken = []
        for req_path, keys in posts:
            label = route_of(req_path, routes)
            if label is None:
                broken.append(f"UNMATCHED-ROUTE {key} {req_path}")
                continue
            if keys is None:
                broken.append(f"BAD-BODY {key} {label}")
                continue
            extra = sorted(set(keys) - fields[routes[label]])
            agg = per_route.setdefault(label, {"posts": 0, "with": 0, "keys": set()})
            agg["posts"] += 1
            agg["with"] += 1 if extra else 0
            agg["keys"].update(extra)
        if broken:
            problems.extend(broken)
            continue
        if not per_route:
            rows.append([model, task, rollout, str(score), "none", 0, 0, ""])
        for label in sorted(per_route):
            a = per_route[label]
            rows.append([model, task, rollout, str(score), label, a["posts"], a["with"], ";".join(sorted(a["keys"]))])
    return rows, problems


def main(argv):
    ap = argparse.ArgumentParser(description="Audit undeclared POST body fields in the v1 public run.")
    ap.add_argument("--transcripts", type=Path, required=True)
    ap.add_argument("--runs-root", type=Path, default=REPO / "evals" / "runs" / "full")
    ap.add_argument("--out", type=Path, default=REPO / "evals" / "full" / "undeclared-body-fields.csv")
    args = ap.parse_args(argv)
    rows, problems = audit(args.transcripts, args.runs_root)
    for p in problems:
        print(p)
    if problems:
        print(f"RESULT FAIL problems={len(problems)}")
        return 1
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(buf.getvalue(), encoding="utf-8", newline="\n")
    rollouts = len({tuple(r[:3]) for r in rows})
    flagged = len({tuple(r[:3]) for r in rows if r[6]})
    print(f"RESULT PASS rollouts={rollouts} rows={len(rows)} rollouts_with_undeclared={flagged}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
