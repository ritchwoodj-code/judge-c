"""Run Judge A or Judge B on sampled notes with the same prompt and the same public rule text as rater J.

    python irr/raters.py --rater A --notes N01 --out irr/grades/smoke/rater-a-N01.json
    python irr/raters.py --rater B --notes all --out irr/grades/rater-b.json
    python irr/raters.py --strip irr/grades/rater-b.json
    python irr/raters.py --rater A --notes all --rules irr/rules/joseph-rule-set-v2.md \
        --packets irr/sample/packets-v2.json --out irr/grades/rater-a-v2.json

Judge A is claude-sonnet-5-5 through the Claude Code CLI. Each call runs in an empty folder with its own config
folder that holds only the subscription login, no tools, no MCP server and no settings, so no instruction file
reaches the grader. Judge B is gemini-3.8-flash on the OpenAI-compatible endpoint, with gemini-3.6-flash as the
fallback when the first model is missing, out of quota or overloaded. Judge B reads GEMINI_API_KEY from the environment,
or from the Windows user environment, and never prints it.

Both judges get the prompt build_prompt() writes: the rule set, the note's grading packet and the note text. A v2
packet's task data follows the packet JSON as its own TASK DATA block, so a v1 packet still yields its v1 prompt.
The script builds every prompt before the first call. It sends nothing when any prompt runs past MAX_PROMPT_CHARS,
or when a packet carries task data from a task the manifest doesn't list as public. The grade file records the
rule set and packet paths the run actually read.
The output file has rater J's shape, plus one entry per call with the served model and the fallback flag. The grade file
is public, so tokens and cost go to a private sidecar of the same name under ops/state/irr-usage/ instead, with
their totals. Stdout names the note count and the served models only, so a captured log carries no tokens or cost.
The script never overwrites the output. When every Judge B model still in play answers 503 (overloaded), it waits
30, 60, 120, then 240 seconds between passes. Any other failure stops the run. Each graded note goes to a private
partial file beside the sidecar as soon as it finishes, and the same command resumes after them. The public grade
file appears only when every note is graded, so a free tier's daily cap spreads a run over days, not lost work.

Judge B may run on a free tier, which may train on its inputs. Before any Judge B call, the script checks the rule set,
packet and sheet paths against the globs in ops/release-allowlist.txt and stops when any one falls outside them.

--strip FILE rewrites a grade file an older run wrote with tokens and cost in it. It moves those fields to the
sidecar, keeps the grades byte-for-byte equal, and refuses when a different sidecar already sits there.

Exit 0 on a run. Exit 2 on bad input or a failed call, with one line on stderr.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from packets import manifest_rows

REPO = Path(__file__).resolve().parents[1]
JUDGE_A_MODEL = "claude-sonnet-5-5"
JUDGE_B_MODELS = ("gemini-3.8-flash", "gemini-3.6-flash")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
# A fallback fires only when the first model is missing, out of quota or overloaded, never on a bad request.
FALLBACK_STATUS = {404, 429, 503}
# Seconds to wait before each new pass when every model still in play answers 503 (overloaded).
OVERLOAD_WAITS = (30, 60, 120, 240)
# Paid-tier list price in USD per 1M tokens (input, output), checked 3 Dec 2026. The 3.x Flash prices come from
# ai.google.dev/gemini-api/docs/pricing and hold through 31 Dec 2026. That page no longer lists 2.5 Flash, so its
# price comes from cloud.google.com/model-garden/pricing.
GEMINI_PRICE_PER_M = {"gemini-3.8-flash": (0.75, 3.75), "gemini-3.6-flash": (0.75, 3.75),
                      "gemini-2.5-flash": (0.30, 2.50)}
# --model may also pin the stable 2.5 Flash, which kept capacity on 3 Dec 2026 while both 3.x Flash models gave 503.
# It stays out of the default fallback chain, so a pinned run never mixes raters.
PINNABLE_MODELS = (*JUDGE_B_MODELS, "gemini-2.5-flash")


def gemini_cost(usage: dict, model: str) -> float:
    price_in, price_out = GEMINI_PRICE_PER_M[model]
    return ((usage.get("prompt_tokens") or 0) * price_in + (usage.get("completion_tokens") or 0) * price_out) / 1_000_000


# Only these call fields reach the public grade file. Tokens and cost stay in the private sidecar.
PUBLIC_CALL_KEYS = ("note", "served_model", "fallback")
USAGE_DIR = REPO / "ops" / "state" / "irr-usage"
ALLOWLIST = REPO / "ops" / "release-allowlist.txt"
MANIFEST = REPO / "evals" / "task-manifest.csv"
# run() builds every prompt first and sends none when any one runs past this many characters.
MAX_PROMPT_CHARS = 64_000
csv.field_size_limit(10_000_000)


class ReplyError(ValueError):
    pass


def task_data_text(data: dict) -> str:
    """Each table as a header line and one compact JSON array per row, then each workspace file under its path."""
    lines = []
    for name, table in data.get("tables", {}).items():
        lines.append(f"-- table {name} ({', '.join(table['columns'])})")
        lines.extend(json.dumps(row, separators=(",", ":"), ensure_ascii=False) for row in table["rows"])
    for path, text in data.get("files", {}).items():
        lines.append(f"-- file {path}")
        lines.append(text.rstrip("\n"))
    return "\n".join(lines)


def build_prompt(rules: str, note_id: str, note_text: str, packet: dict) -> str:
    """The one prompt both judges get. It names no model, so neither judge learns who wrote the note."""
    reply = {"note": note_id, **{f"c{k}": {"value": 0, "rule": "rule ids joined by +", "reason": "one line"}
                                 for k in range(1, 6)}}
    # A v2 packet's task data renders as its own block after the JSON, so a v1 packet's prompt stays byte-identical.
    packet = dict(packet)
    data = packet.pop("data", None)
    block = ["=== TASK DATA ===", task_data_text(data), ""] if data is not None else []
    return "\n".join([
        "You grade one transmittal note on 5 binary criteria. Follow the rule set below exactly.",
        "", "=== RULE SET ===", rules.strip(), "",
        "=== GRADING PACKET (JSON) ===", json.dumps(packet, indent=1, sort_keys=True), "",
        *block,
        f"=== NOTE {note_id} ===", note_text.strip(), "",
        "=== REPLY ===",
        "Reply with one JSON object and nothing else, in this shape:",
        json.dumps(reply),
        "Each value is the integer 0 or 1. Each rule lists the rule ids from the rule set that drove the call, "
        "joined by +. Each reason is one line that points at the note text or the data it rests on.",
    ])


def parse_reply(text: str, note_id: str) -> dict:
    """The 5 calls from a reply, which may sit inside a code fence. Raises ReplyError on any bad field."""
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        raise ReplyError(f"{note_id}: the reply holds no JSON object")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ReplyError(f"{note_id}: the reply's JSON doesn't parse: {exc.msg}") from None
    if data.get("note") != note_id:
        raise ReplyError(f"{note_id}: the reply grades note {data.get('note')!r}")
    out = {}
    for k in range(1, 6):
        call = data.get(f"c{k}")
        if not isinstance(call, dict) or call.get("value") not in (0, 1) or isinstance(call.get("value"), bool):
            raise ReplyError(f"{note_id}: c{k} isn't a call with value 0 or 1")
        out[f"c{k}"] = {"value": call["value"], "rule": str(call.get("rule", "")),
                        "reason": " ".join(str(call.get("reason", "")).split())}
    return out


def claude_command() -> list[str]:
    return ["claude", "-p", "--model", JUDGE_A_MODEL, "--tools", "", "--strict-mcp-config", "--mcp-config",
            '{"mcpServers":{}}', "--setting-sources", "local", "--max-turns", "1", "--output-format", "json",
            "--no-session-persistence"]


def read_claude_output(stdout: str) -> tuple[str, dict]:
    data = json.loads(stdout)
    if data.get("subtype") != "success":
        raise ReplyError(f"Judge A ended with {data.get('subtype')!r}")
    usage = data.get("usage") or {}
    return data.get("result", ""), {"served_model": JUDGE_A_MODEL, "cost_usd": data.get("total_cost_usd"),
                                    "input_tokens": usage.get("input_tokens"),
                                    "output_tokens": usage.get("output_tokens")}


def call_claude(prompt: str) -> tuple[str, dict]:
    """One isolated Judge A call. The config folder holds a copy of the login only, and it's removed after."""
    cred = json.loads((Path.home() / ".claude" / ".credentials.json").read_text(encoding="utf-8"))
    work = Path(tempfile.mkdtemp(prefix="judgec-judge-a-"))
    try:
        (work / "cfg").mkdir()
        (work / "stage").mkdir()
        (work / "cfg" / ".credentials.json").write_text(json.dumps({"claudeAiOauth": cred["claudeAiOauth"]}),
                                                        encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "ANTHROPIC_API_KEY")}
        env.update(CLAUDE_CONFIG_DIR=str(work / "cfg"), ENABLE_CLAUDEAI_MCP_SERVERS="false", DISABLE_AUTOUPDATER="1")
        exe = shutil.which("claude")
        if not exe:
            raise ReplyError("the claude CLI isn't on PATH")
        proc = subprocess.run([exe] + claude_command()[1:], input=prompt, capture_output=True, text=True,
                              encoding="utf-8", cwd=work / "stage", env=env, timeout=600)
        if proc.returncode != 0:
            raise ReplyError(f"Judge A exited {proc.returncode}: {proc.stderr.strip()[:200]}")
        return read_claude_output(proc.stdout)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def gemini_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key and sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                key = winreg.QueryValueEx(reg, "GEMINI_API_KEY")[0]
        except OSError:
            key = ""
    if not key:
        raise ReplyError("GEMINI_API_KEY isn't set in the environment or the Windows user environment")
    return key


def http_post(url: str, body: dict, key: str) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return exc.code, {}
    except (TimeoutError, urllib.error.URLError) as exc:
        # A dropped or slow connection must stop the run like a quota error does, so run() saves the
        # notes already graded instead of losing them to an uncaught exception.
        raise ReplyError(f"Judge B network failure: {str(exc)[:200]}") from None


def error_message(data, key: str) -> str:
    # The endpoint sometimes wraps its error object in a one-item list.
    if isinstance(data, list):
        data = data[0] if data and isinstance(data[0], dict) else {}
    return str((data.get("error") or {}).get("message", ""))[:120].replace(key, "[key]")


def call_gemini(prompt: str, key: str, post=http_post, sleep=time.sleep,
                models: tuple[str, ...] = JUDGE_B_MODELS) -> tuple[str, dict]:
    # Each pass tries the models in order. A 404 or 429 drops that model for the rest of this note, because
    # waiting won't bring it back and each retry could spend daily quota. A 503 means a model is briefly
    # overloaded, so when any model in a pass gave 503, the chain waits and runs another pass.
    # Any other status, such as a bad request, stops at once.
    live = list(models)
    seen: dict[str, str] = {}
    for wait in (*OVERLOAD_WAITS, None):
        overloaded = False
        for i, model in enumerate(models):
            if model not in live:
                continue
            status, data = post(GEMINI_URL, {"model": model, "temperature": 0,
                                             "messages": [{"role": "user", "content": prompt}]}, key)
            if status == 200:
                usage = data.get("usage") or {}
                return data["choices"][0]["message"]["content"], {
                    "served_model": data.get("model", model), "fallback": i > 0, "cost_usd": gemini_cost(usage, model),
                    "input_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens")}
            seen[model] = f"{model}: HTTP {status} {error_message(data, key)}".rstrip()
            if status not in FALLBACK_STATUS:
                raise ReplyError(f"Judge B got {seen[model]}")
            if status == 503:
                overloaded = True
            else:
                live.remove(model)
        if not (overloaded and live and wait is not None):
            break
        sleep(wait)
    if not seen:
        raise ReplyError("Judge B has no model to try")
    raise ReplyError("Judge B got " + "; ".join(seen.values()))


def outside_allowlist(paths: list[Path], allowlist: Path = ALLOWLIST) -> list[str]:
    """Each path that no release-allowlist line selects. Lines are an exact repo path or dir/**, as the exporter
    reads them. A path outside the repo is reported in full, a path inside it as its repo-relative form."""
    exact, dirs = set(), []
    for raw in allowlist.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.endswith("/**"):
            dirs.append(line[:-2])
        elif line:
            exact.add(line)
    bad = []
    for p in paths:
        try:
            rel = Path(p).resolve().relative_to(REPO).as_posix()
        except ValueError:
            bad.append(str(p))
            continue
        if rel not in exact and not any(rel.startswith(d) for d in dirs):
            bad.append(rel)
    return bad


def public_calls(calls: list[dict]) -> list[dict]:
    return [{k: c[k] for k in PUBLIC_CALL_KEYS if k in c} for c in calls]


def write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write a temp file beside the target, then swap it in, so a kill mid-write never leaves a half file.
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def strip(path: Path, usage_dir: Path = USAGE_DIR) -> int:
    """Move tokens and cost out of a grade file into its sidecar. Exit 0 on success or nothing to strip, else 2."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        calls = doc.get("calls") or []
        if calls == public_calls(calls):
            print(f"STRIP {path.name}: nothing to strip")
            return 0
        side = usage_dir / path.name
        usage = {"rater": doc.get("rater"), "grade_file": path.name, "calls": calls}
        if side.exists() and json.loads(side.read_text(encoding="utf-8")) != usage:
            raise ReplyError(f"{side.name} already exists with different content, and strip never overwrites it")
        write_json(side, usage)
        write_json(path, {**doc, "calls": public_calls(calls)})
        if json.loads(path.read_text(encoding="utf-8")).get("grades") != doc.get("grades"):
            raise ReplyError(f"{path.name}: the rewritten grades differ from the originals")
    except (ReplyError, OSError, json.JSONDecodeError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"STRIP {path.name}: {len(calls)} calls, private fields moved to the sidecar {side.name}")
    return 0


def repo_path(path: Path) -> str:
    """The repo-relative form a grade file records for an input. An input outside the repo records only its file
    name, so a public grade file never carries a local folder path."""
    try:
        return Path(path).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return Path(path).name


def run(rater: str, notes: list[str], sheet: Path, packets: Path, rules: Path, out: Path, model,
        usage_dir: Path = USAGE_DIR, allowlist: Path = ALLOWLIST, manifest: Path = MANIFEST) -> int:
    try:
        if out.exists():
            raise ReplyError(f"{out.name} already exists, and this script never overwrites")
        if rater == "B":
            bad = outside_allowlist([rules, packets, sheet], allowlist)
            if bad:
                raise ReplyError(f"Judge B input outside the public allowlist, nothing sent: {', '.join(bad)}")
        with sheet.open(encoding="utf-8-sig", newline="") as fh:
            texts = {r["note"]: r["note_text"] for r in csv.DictReader(fh)}
        pack = json.loads(packets.read_text(encoding="utf-8"))
        rule_text = rules.read_text(encoding="utf-8")
        wanted = list(texts) if notes == ["all"] else notes
        # Task data may only come from a public task. This check names no task id, so a holdout id never prints.
        if any("data" in pack[n] for n in wanted):
            split = {t: r.get("split") for t, r in manifest_rows(manifest).items()}
            if any(split.get(pack[n]["task_id"]) != "public" for n in wanted if "data" in pack[n]):
                raise ReplyError("a packet carries task data from a task that is not public in the manifest, "
                                 "nothing sent")
        # Every prompt is built before the first call, so an oversized one stops the run with nothing sent.
        prompts = {n: build_prompt(rule_text, n, texts[n], pack[n]) for n in wanted}
        over = [n for n in wanted if len(prompts[n]) > MAX_PROMPT_CHARS]
        if over:
            raise ReplyError(f"prompts over {MAX_PROMPT_CHARS} characters, nothing sent: {', '.join(over)}")
        # A free tier can stop a run partway. Finished notes wait in a private partial file beside the
        # sidecar, and the same command resumes after them. The public grade file appears only when all are done.
        partial = usage_dir / f"{out.stem}.partial.json"
        saved = json.loads(partial.read_text(encoding="utf-8")) if partial.exists() else {"grades": [], "calls": []}
        grades, calls = saved["grades"], saved["calls"]
        done = {g["note"] for g in grades}
        for note in wanted:
            if note in done:
                continue
            try:
                text, meta = model(prompts[note])
                grade = {"note": note, "task_id": pack[note]["task_id"], **parse_reply(text, note)}
            except (ReplyError, subprocess.TimeoutExpired):
                if grades:
                    write_json(partial, {"grades": grades, "calls": calls})
                    print(f"{len(grades)} of {len(wanted)} notes saved; rerun the same command to resume",
                          file=sys.stderr)
                raise
            grades.append(grade)
            calls.append({"note": note, **meta})
            # Save after every note, so a killed process loses at most the note in flight.
            write_json(partial, {"grades": grades, "calls": calls})
        summary = {"tokens": sum((c.get("input_tokens") or 0) + (c.get("output_tokens") or 0) for c in calls),
                   "cost_usd": sum(c.get("cost_usd") or 0 for c in calls)}
        write_json(usage_dir / out.name, {"rater": rater, "grade_file": out.name, "calls": calls,
                                          "summary": summary})
        write_json(out, {"rater": rater, "rules": repo_path(rules), "packets": repo_path(packets), "grades": grades,
                         "calls": public_calls(calls)})
        partial.unlink(missing_ok=True)
    except (ReplyError, OSError, KeyError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"RATER {rater}: {len(grades)} notes, models {sorted({c['served_model'] for c in calls})}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rater", choices=["A", "B"])
    ap.add_argument("--notes", help="comma-separated note ids, or all")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--strip", type=Path, help="move tokens and cost out of this grade file, then stop")
    ap.add_argument("--usage-dir", type=Path, default=USAGE_DIR, help="private folder for the tokens and cost sidecar")
    ap.add_argument("--sheet", type=Path, default=REPO / "irr" / "sample" / "sheet.csv")
    ap.add_argument("--packets", type=Path, default=REPO / "irr" / "sample" / "packets.json")
    ap.add_argument("--rules", type=Path, default=REPO / "irr" / "rules" / "joseph-rule-set.md")
    ap.add_argument("--manifest", type=Path, default=MANIFEST,
                    help="task manifest that must list each task-data packet's task as public")
    ap.add_argument("--model", help="Judge B only: pin one model from the fallback list, so every note gets the same rater")
    args = ap.parse_args(argv)
    if args.strip:
        return strip(args.strip, args.usage_dir)
    if not (args.rater and args.notes and args.out):
        ap.error("--rater, --notes and --out are required unless --strip is given")
    if args.model and (args.rater != "B" or args.model not in PINNABLE_MODELS):
        print(f"error: --model takes one of {', '.join(PINNABLE_MODELS)}, for Judge B only", file=sys.stderr)
        return 2
    pinned = (args.model,) if args.model else JUDGE_B_MODELS
    if args.rater == "A":
        model = call_claude
    else:
        try:
            key = gemini_key()
        except ReplyError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        def model(prompt):
            return call_gemini(prompt, key, models=pinned)
    return run(args.rater, args.notes.split(","), args.sheet, args.packets, args.rules, args.out, model,
               usage_dir=args.usage_dir, manifest=args.manifest)


if __name__ == "__main__":
    raise SystemExit(main())
