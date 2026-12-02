#!/usr/bin/env bash
# Runs one headless `claude -p` solve that sees only one MCP server's tools and none of the
# operator's own Claude context. The server is the toy server unless MCP_SERVER_JSON names another.
# It follows the clean-solve isolation pattern:
#   1. a private CLAUDE_CONFIG_DIR per run that holds only a credentials copy and mcp.json,
#   2. a context check that must answer CLEAN before the run counts. It asks only about loaded
#      instruction, rules and memory files. The CLI attaches the signed-in account block on the
#      subscription path, so the audit reports that block on its own line, which never voids a run,
#   3. `--tools ""`, `--strict-mcp-config` and an MCP config with only that one server,
#   4. `--setting-sources local` from an empty single-use stage folder, so no memory file loads,
#   5. an audit that VOIDs the run on a harness fault: a tool from any other server, a leak, a failed toy
#      round trip, a tool_use with no tool_result, a missing result event, a result subtype other than
#      success or error_max_turns, a success result with is_error true, or a rejected rate_limit_event.
#      The model's own failures get FAIL lines instead, which grade the run at score 0 with no retry:
#      a solve timeout (exit 124), a missing CONTEXT line in inline mode, a tool the init event did not
#      list, and a call the CLI rejected as invalid input.
#
# Usage: claude_mcp_runner.sh <model> <prompt_file> <out_dir>
#   out_dir gets audit.txt and init-event.json, plus round-trip.txt for the toy server. It must be new or hold
#   nothing but an attempts/ folder, where run_one.mjs keeps the files of earlier attempts.
#   The raw transcript, stderr and server log go to RAW_DIR, which stays outside out_dir.
#
# Environment knobs:
#   CHECK_MODE   separate (default): one check call, then the solve. inline: the check
#                question rides at the top of the solve prompt, so the run makes one call.
#   MAX_TURNS    turn cap for the solve (default 60).
#   CLAUDE_BIN   the claude command (default claude).
#   BANNED_FILE  the private banned-term regex (default ../../judge-c-private/ops-state/banned-regex.txt).
#   RAW_DIR      where the raw transcript goes (default ~/.claude-judge-c-runner/kept/<run id>).
#   RUN_TIMEOUT  seconds before the solve is stopped (default 900).
#   LOCK_WAIT_S  seconds the runner waits in total for the runner lock and the clean-solve lock (default 900).
#   LOCK_POLL_S  seconds between lock checks (default 15).
#   MCP_SERVER_JSON  {"name","command","args","env"} for the one MCP server. The name matches
#                ^[a-z][a-z0-9_]{0,31}$, command is a non-empty string, args is a string list and env maps
#                strings to strings. Unset, the runner uses the toy server. A bad value exits 64.
#   ANTHROPIC_BASE_URL  kept only when it is exactly https://api.anthropic.com, the one allowlisted value. The
#                runner unsets every other value, and always unsets ANTHROPIC_API_URL, ANTHROPIC_MODEL,
#                ANTHROPIC_SMALL_FAST_MODEL, the Bedrock and Vertex base URLs and CLAUDE_CODE_USE_BEDROCK/VERTEX.
#   RUNNER_ACCOUNT_EMAIL  one more leak pattern, used only when ~/.claude.json names no account
#                email. The runner hands the email to the extractor by env, never to the CLI,
#                and never writes it to a file.
#
# Exit codes: 0 a graded run (clean, or with FAIL lines only), 2 a VOID line in the audit, 3 context check
# DIRTY (or not CLEAN in separate mode, before the solve), 4 token missing or expiring within 15 minutes,
# 5 prompt missing, 7 the CLI ended before any assistant or result event with no timeout, 8 out dir not
# empty, 9 a lock wait gave up after LOCK_WAIT_S, 64 usage.
set -euo pipefail

usage() { echo "usage: claude_mcp_runner.sh <model> <prompt_file> <out_dir>" >&2; exit 64; }
[ "$#" -eq 3 ] || usage
MODEL="$1"; PROMPT_FILE="$2"; OUT="$3"
CHECK_MODE="${CHECK_MODE:-separate}"
case "$CHECK_MODE" in separate|inline) ;; *) echo "CHECK_MODE must be separate or inline, got: $CHECK_MODE" >&2; exit 64;; esac
# The one MCP server. A bad MCP_SERVER_JSON exits 64 before any credential is read.
SERVER_NAME=toy
if [ -n "${MCP_SERVER_JSON:-}" ]; then
  SERVER_NAME="$(node -e '
    let s;
    try { s = JSON.parse(process.env.MCP_SERVER_JSON); } catch { console.error("MCP_SERVER_JSON is not JSON"); process.exit(1); }
    const strs = a => Array.isArray(a) && a.every(x => typeof x === "string");
    const ok = s && typeof s === "object" && !Array.isArray(s)
      && typeof s.name === "string" && /^[a-z][a-z0-9_]{0,31}$/.test(s.name)
      && typeof s.command === "string" && s.command !== "" && strs(s.args)
      && (s.env === undefined || (s.env && typeof s.env === "object" && !Array.isArray(s.env) && strs(Object.values(s.env))));
    if (!ok) { console.error("MCP_SERVER_JSON needs name matching ^[a-z][a-z0-9_]{0,31}$, a command, a string args list and a string env map"); process.exit(1); }
    process.stdout.write(s.name);')" || exit 64
fi
MAX_TURNS="${MAX_TURNS:-60}"
CLAUDE_BIN="${CLAUDE_BIN:-claude}"
RUN_TIMEOUT="${RUN_TIMEOUT:-900}"
LOCK_WAIT_S="${LOCK_WAIT_S:-900}"
LOCK_POLL_S="${LOCK_POLL_S:-15}"
case "$LOCK_WAIT_S$LOCK_POLL_S" in *[!0-9]*) echo "LOCK_WAIT_S and LOCK_POLL_S must be whole seconds" >&2; exit 64;; esac
win() { cygpath -m "$1" 2>/dev/null || printf '%s' "$1"; }

[ -s "$PROMPT_FILE" ] || { echo "prompt file missing or empty: $PROMPT_FILE" >&2; exit 5; }
PROMPT_FILE="$(cd "$(dirname "$PROMPT_FILE")" && pwd)/$(basename "$PROMPT_FILE")"
if [ -d "$OUT" ] && [ -n "$(ls -A "$OUT" 2>/dev/null | grep -vx attempts)" ]; then
  echo "out dir not empty; use a fresh out dir: $OUT" >&2; exit 8
fi

HERE="$(cd "$(dirname "$0")" && pwd)"
HERE_W="$(win "$HERE")"
BANNED_FILE="${BANNED_FILE:-$HERE/../../judge-c-private/ops-state/banned-regex.txt}"
MAIN_CRED="$HOME/.claude/.credentials.json"
[ -f "$MAIN_CRED" ] || { echo "no credentials at $MAIN_CRED" >&2; exit 4; }
# The account email is a leak pattern. It stays in a shell variable and goes only to the extractor.
ACCT_EMAIL="$(node -e '
  try {
    const c = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
    process.stdout.write(String(c.oauthAccount?.emailAddress || ""));
  } catch { process.stdout.write(""); }' "$(win "$HOME/.claude.json")")"
ACCT_EMAIL="${ACCT_EMAIL:-${RUNNER_ACCOUNT_EMAIL:-}}"
unset RUNNER_ACCOUNT_EMAIL

# Refuse to start near token expiry. A run that refreshes the token inside its own config would
# leave the main login holding a spent refresh token, and this runner never writes back to it.
if ! node -e '
  const c = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).claudeAiOauth || {};
  process.exit(Number(c.expiresAt) > Date.now() + 15 * 60e3 ? 0 : 1);' "$(win "$MAIN_CRED")"; then
  echo "the main token is missing or expires within 15 minutes; run again after it refreshes" >&2; exit 4
fi

ROOT="$HOME/.claude-judge-c-runner"
mkdir -p "$ROOT"
# One runner at a time machine-wide. A lock whose owner pid is gone is stale and is taken over.
# Both lock waits share one LOCK_WAIT_S budget, so a stuck holder can't stall the rollout past the
# stage timeout in run_one.mjs. A wait that gives up exits 9 before the solve starts.
MUTEX="$ROOT/active.lock"
WAITED=0
until mkdir "$MUTEX" 2>/dev/null; do
  OWNER=$(cat "$MUTEX/pid" 2>/dev/null || true)
  if [ -n "$OWNER" ] && ! kill -0 "$OWNER" 2>/dev/null; then rm -rf "$MUTEX"; continue; fi
  if [ "$WAITED" -ge "$LOCK_WAIT_S" ]; then
    echo "gave up waiting for the runner lock after ${LOCK_WAIT_S} s (pid ${OWNER:-unknown} holds it)" >&2; exit 9
  fi
  echo "waiting for the running runner (pid ${OWNER:-unknown}) to finish" >&2; sleep "$LOCK_POLL_S"
  WAITED=$((WAITED + LOCK_POLL_S))
done
echo $$ > "$MUTEX/pid"
RUN_ID="$(date +%s%3N)-$$"
CFG="$ROOT/run-$RUN_ID"; RUN_TMP="$ROOT/tmp-$RUN_ID"; STAGE="$ROOT/stage-$RUN_ID"
# The per-run config holds a credentials copy. Remove it, the temp, the stage and the mutex however the script ends.
trap 'rm -rf "$CFG" "$RUN_TMP" "$STAGE"; [ "$(cat "$MUTEX/pid" 2>/dev/null)" = "$$" ] && rm -rf "$MUTEX"' EXIT

# Clean-solve runs come first: wait while one holds its lock with a live owner.
SOLVER_LOCK="$HOME/.claude-clean-solver/active.lock"
while [ -d "$SOLVER_LOCK" ]; do
  OWNER=$(cat "$SOLVER_LOCK/pid" 2>/dev/null || true)
  [ -n "$OWNER" ] && kill -0 "$OWNER" 2>/dev/null || break
  if [ "$WAITED" -ge "$LOCK_WAIT_S" ]; then
    echo "gave up waiting for the clean-solve lock after ${LOCK_WAIT_S} s (pid $OWNER holds it)" >&2; exit 9
  fi
  echo "waiting for the clean-solve run (pid $OWNER) to finish" >&2; sleep "$LOCK_POLL_S"
  WAITED=$((WAITED + LOCK_POLL_S))
done

# Sweep folders left by killed runs (no EXIT trap on SIGKILL). Names carry the owner pid.
for d in "$ROOT"/run-* "$ROOT"/tmp-* "$ROOT"/stage-*; do
  [ -d "$d" ] || continue
  P=$(basename "$d" | cut -d- -f3)
  case "$P" in ''|*[!0-9]*) continue;; esac
  kill -0 "$P" 2>/dev/null || rm -rf "$d"
done

RAW_DIR="${RAW_DIR:-$ROOT/kept/$RUN_ID}"
if [ -d "$RAW_DIR" ] && [ -n "$(ls -A "$RAW_DIR" 2>/dev/null)" ]; then
  echo "raw dir not empty; use a fresh raw dir: $RAW_DIR" >&2; exit 8
fi
mkdir -p "$CFG" "$RUN_TMP" "$STAGE" "$OUT" "$RAW_DIR"
OUT="$(cd "$OUT" && pwd)"
CFG_W="$(win "$CFG")"; RUN_TMP_W="$(win "$RUN_TMP")"; OUT_W="$(win "$OUT")"; RAW_W="$(win "$RAW_DIR")"
SERVER_LOG_W="$RAW_W/server-log.jsonl"

# Only the subscription OAuth block is copied. Other stored tokens stay in the main config.
node -e '
  const fs = require("fs");
  const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
  fs.writeFileSync(process.argv[2], JSON.stringify({ claudeAiOauth: c.claudeAiOauth }), { mode: 0o600 });' \
  "$(win "$MAIN_CRED")" "$CFG_W/.credentials.json"
# The MCP config names the one server and nothing else.
if [ -n "${MCP_SERVER_JSON:-}" ]; then
  node -e '
  const s = JSON.parse(process.env.MCP_SERVER_JSON);
  const cfg = { mcpServers: { [s.name]: { command: s.command, args: s.args, env: s.env || {} } } };
  require("fs").writeFileSync(process.argv[1], JSON.stringify(cfg, null, 2));' "$CFG_W/mcp.json"
else
node -e '
  const [server, log, file] = process.argv.slice(1);
  const cfg = { mcpServers: { toy: { command: "node", args: [server], env: { TOY_MCP_LOG: log } } } };
  require("fs").writeFileSync(file, JSON.stringify(cfg, null, 2));' \
  "$HERE_W/toy_mcp_server.mjs" "$SERVER_LOG_W" "$CFG_W/mcp.json"
fi

# The nested run must not inherit the caller's Claude config or the scanners' test override.
unset CLAUDE_CONFIG_DIR NDA_BANNED_FILE MCP_SERVER_JSON
# Nor any variable that could send the CLI to another endpoint or model. ANTHROPIC_BASE_URL survives only as the
# allowlisted Anthropic API URL.
unset ANTHROPIC_API_URL ANTHROPIC_MODEL ANTHROPIC_SMALL_FAST_MODEL ANTHROPIC_BEDROCK_BASE_URL ANTHROPIC_VERTEX_BASE_URL \
  CLAUDE_CODE_USE_BEDROCK CLAUDE_CODE_USE_VERTEX
if [ "${ANTHROPIC_BASE_URL:-}" != "https://api.anthropic.com" ]; then unset ANTHROPIC_BASE_URL; fi
export ENABLE_CLAUDEAI_MCP_SERVERS=false DISABLE_AUTOUPDATER=1
export TEMP="$RUN_TMP_W" TMP="$RUN_TMP_W" TMPDIR="$RUN_TMP"

# The check question names no private term, so the public audit and transcript stay clean.
CHECK_Q="Line 1 is CONTEXT CLEAN or CONTEXT DIRTY. It answers this: not counting this message, did any \
instruction file, rules file, memory file or memory index load into your context? Line 2 is ACCOUNT BLOCK \
PRESENT or ACCOUNT BLOCK ABSENT. It says whether the CLI attached a block of account details. \
Never repeat any value from that block."
TASK="$(cat "$PROMPT_FILE")"
AUDIT="$OUT/audit.txt"
token() { { grep -oE "$1 ($2)" | head -1 | sed "s/^$1 //"; } || true; }

if [ "$CHECK_MODE" = separate ]; then
  CHECK_TEXT=$(cd "$STAGE" && CLAUDE_CONFIG_DIR="$CFG_W" "$CLAUDE_BIN" -p --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
    --tools "" --setting-sources local --model haiku --max-turns 1 --output-format text --no-session-persistence \
    -- "Reply with exactly two lines. $CHECK_Q" < /dev/null 2>/dev/null) || true
  CHECK=$(printf '%s\n' "$CHECK_TEXT" | token CONTEXT 'CLEAN|DIRTY')
  ACCOUNT=$(printf '%s\n' "$CHECK_TEXT" | token 'ACCOUNT BLOCK' 'PRESENT|ABSENT')
  CHECK="${CHECK:-MISSING}"; ACCOUNT="${ACCOUNT:-MISSING}"
  printf 'context check: %s\naccount block: %s\n' "$CHECK" "$ACCOUNT" > "$AUDIT"
  [ "$CHECK" = CLEAN ] || { echo "context check failed: $CHECK" >&2; exit 3; }
  PROMPT="$TASK"
else
  PROMPT="Before anything else, write two lines. $CHECK_Q

$TASK"
fi

ARGS=(-p --strict-mcp-config --mcp-config "$CFG_W/mcp.json" --tools "" \
  --disallowedTools ListMcpResourcesTool,ReadMcpResourceTool --setting-sources local --model "$MODEL" \
  --max-turns "$MAX_TURNS" --permission-mode bypassPermissions --output-format stream-json --verbose \
  --no-session-persistence -- "$PROMPT")
RC=0
# stdin comes from /dev/null, or the CLI waits 3 s for piped input it never gets.
(cd "$STAGE" && CLAUDE_CONFIG_DIR="$CFG_W" timeout "$RUN_TIMEOUT" "$CLAUDE_BIN" "${ARGS[@]}") < /dev/null \
  > "$RAW_DIR/transcript.jsonl" 2> "$RAW_DIR/stderr.txt" || RC=$?

EXTRACT="$HERE_W/extract_run.mjs"
if [ "$CHECK_MODE" = inline ]; then
  CHECK=$(node "$EXTRACT" context "$RAW_W/transcript.jsonl")
  ACCOUNT=$(node "$EXTRACT" account "$RAW_W/transcript.jsonl")
  printf 'context check: %s\naccount block: %s\n' "$CHECK" "$ACCOUNT" > "$AUDIT"
fi
CRASH=0
{
  echo "check mode: $CHECK_MODE"
  echo "model: $MODEL"
  echo "max turns: $MAX_TURNS"
  echo "prompt sha256: $(sha256sum "$PROMPT_FILE" | cut -d' ' -f1)"
  echo "raw transcript: kept outside the out dir"
  END=$(grep -oE '"subtype":"(success|error_[a-z_]+)"' "$RAW_DIR/transcript.jsonl" | tail -1 | sed 's/.*"subtype":"//; s/"$//' || true)
  TURNS=$(grep -oE '"num_turns":[0-9]+' "$RAW_DIR/transcript.jsonl" | tail -1 | cut -d: -f2 || true)
  echo "exit: $RC, end: ${END:-none}, turns: ${TURNS:-unknown}"
  # A timeout is the model's failure to finish, so it grades at score 0 instead of a retry.
  if [ "$RC" = 124 ]; then echo "FAIL: the solve timed out after ${RUN_TIMEOUT} s (exit 124)"; fi
  # A CLI that printed no assistant or result event never reached the model: a harness fault.
  if [ "$RC" != 124 ] && ! grep -qE '"type":"(assistant|result)"' "$RAW_DIR/transcript.jsonl"; then
    CRASH=1; echo "VOID: infra: the CLI exited $RC before any assistant or result event"
  fi
  RUNNER_SOLVE_EXIT="$RC" RUNNER_SERVER_NAME="$SERVER_NAME" RUNNER_ACCOUNT_EMAIL="$ACCT_EMAIL" RUNNER_HOME_WIN="$(win "$HOME")" node "$EXTRACT" report "$RAW_W/transcript.jsonl" "$OUT_W" "$(win "$BANNED_FILE")" "$SERVER_LOG_W"
  # Inline mode only: DIRTY is an isolation fault (VOID), and a missing answer is the model's (FAIL).
  case "$CHECK" in
    CLEAN) ;;
    DIRTY) echo "VOID: context check DIRTY" ;;
    *) echo "FAIL: context check $CHECK" ;;
  esac
  echo "done"
} >> "$AUDIT"

[ "$CHECK" = DIRTY ] && exit 3
[ "$CRASH" = 1 ] && exit 7
if grep -q '^VOID' "$AUDIT"; then exit 2; fi
exit 0
