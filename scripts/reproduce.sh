#!/usr/bin/env bash
# Rebuilds one git ref from a clean clone and compares it with the evidence committed at that ref (plan section 22, L4).
#
# Usage: bash scripts/reproduce.sh <git ref>
#
# REPO_URL names the repo to clone. It defaults to the repo that holds this script.
# JUDGE_C_UNIT sets the judge-c-unit container label. It defaults to judge-c-reproduce.
# The script runs in WSL, works in a fresh /tmp/judge-c-reproduce.* folder, and prints one line per check:
#   setup, clone, uv-lock, image, manifest, validation, docker-gold, leftovers
# The last line is "REPRODUCE PASS <sha> (public rows only)" or "REPRODUCE FAIL at <check>: <reason>".
# The script checks only public rows, because the holdout rows need private seeds. It calls no model.
# A docker shim maps judge-c-construction:dev to a tag unique to the run, so the script never reads or moves :dev.
# Cleanup removes the run's containers, its image tag and its work folder on every exit except SIGKILL.
# Docker keeps its build cache, and uv keeps any Python it installs under ~/.local/share/uv.
# Don't overlap two runs with one JUDGE_C_UNIT, because validate-docker.sh removes vf- containers by that label.
set -Eeuo pipefail

if ! grep -qi microsoft /proc/version 2>/dev/null; then
  if ! command -v wsl >/dev/null 2>&1; then
    echo "REPRODUCE FAIL at setup: this script needs WSL"
    exit 1
  fi
  export MSYS_NO_PATHCONV=1
  win_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W)"
  wsl_dir="$(wsl -d Ubuntu -e wslpath -a "$win_dir" | tr -d '\r')"
  exec wsl -d Ubuntu -e env "REPO_URL=${REPO_URL:-}" "JUDGE_C_UNIT=${JUDGE_C_UNIT:-}" \
    bash "$wsl_dir/reproduce.sh" "$@"
fi

CHECK="setup"
FAILED=0
CLEANED=0
WORK=""
LOG=""
CHILD=""
RUN_ID=""
TAG=""
REAL_DOCKER=""
UNIT="${JUDGE_C_UNIT:-judge-c-reproduce}"
export PATH="$HOME/.local/bin:$PATH"

show_log() {
  if [ -n "$LOG" ] && [ -s "$LOG" ]; then
    echo "-- last 20 lines of the $CHECK log"
    tail -n 20 "$LOG" | sed "s#$WORK#<work>#g"
  fi
}
fail() {
  FAILED=1
  echo "REPRODUCE FAIL at $CHECK: $*"
  exit 1
}
fail_log() {
  show_log
  fail "$@"
}
on_err() {
  local rc=$? cmd="$BASH_COMMAND"
  # A subshell hits this trap too, and only the main shell may print the FAIL line.
  if [ "$FAILED" = 0 ] && [ "$BASH_SUBSHELL" = 0 ]; then
    FAILED=1
    show_log
    echo "REPRODUCE FAIL at $CHECK: command exited $rc: $cmd"
  fi
}
on_signal() {
  trap - ERR
  FAILED=1
  echo "REPRODUCE FAIL at $CHECK: stopped by $1"
  exit "$2"
}
cleanup() {
  local rc=$? left
  trap '' INT TERM HUP
  trap - ERR
  set +e
  if [ "$CLEANED" = 0 ]; then
    CLEANED=1
    if [ -n "$CHILD" ]; then
      kill -TERM "$CHILD" 2>/dev/null
      wait "$CHILD" 2>/dev/null
      CHILD=""
    fi
    if [ -n "$RUN_ID" ] && [ -n "$REAL_DOCKER" ]; then
      left="$("$REAL_DOCKER" ps -aq --filter "label=judge-c-reproduce=$RUN_ID" 2>/dev/null)"
      [ -n "$left" ] && "$REAL_DOCKER" rm -f $left >/dev/null 2>&1
      if [ -n "$TAG" ] && "$REAL_DOCKER" image inspect "$TAG" >/dev/null 2>&1; then
        "$REAL_DOCKER" rmi "$TAG" >/dev/null 2>&1
      fi
    fi
    case "$WORK" in
      /tmp/judge-c-reproduce.*) cd / && rm -rf -- "$WORK" ;;
    esac
  fi
  return "$rc"
}
trap on_err ERR
trap cleanup EXIT
trap 'on_signal SIGINT 130' INT
trap 'on_signal SIGTERM 143' TERM
trap 'on_signal SIGHUP 129' HUP

# Runs one command with a time limit, its output in the check's log and stdin closed.
# The command runs in the background, so a signal reaches the traps at once and cleanup can stop the command.
run() {
  local limit="$1" rc=0
  shift
  LOG="$WORK/logs/$CHECK.log"
  timeout -k 10 "$limit" "$@" >>"$LOG" 2>&1 </dev/null &
  CHILD=$!
  wait "$CHILD" || rc=$?
  CHILD=""
  if [ "$rc" = 124 ]; then echo "time limit of $limit s reached" >>"$LOG"; fi
  return "$rc"
}
ok() { echo "check $CHECK: PASS, $*"; }
sha_of() { sha256sum "$1" | cut -d' ' -f1; }

# --- setup
[ $# -eq 1 ] || fail "usage: bash scripts/reproduce.sh <git ref>"
REF="$1"
case "$REF" in
  ""|-*) fail "the git ref is empty or starts with -" ;;
esac
case "$UNIT" in
  *[!A-Za-z0-9_.-]*) fail "JUDGE_C_UNIT must be letters, digits, _, . or -" ;;
esac
for tool in git uv docker python3 timeout; do
  command -v "$tool" >/dev/null 2>&1 || fail "$tool is missing"
done
REAL_DOCKER="$(command -v docker)"
timeout 30 "$REAL_DOCKER" version --format '{{.Server.Version}}' >/dev/null 2>&1 </dev/null \
  || fail "docker gave no reply within 30 s"
c_gb="$(df -BG --output=avail /mnt/c | tail -1 | tr -dc '0-9')"
tmp_gb="$(df -BG --output=avail /tmp | tail -1 | tr -dc '0-9')"
if [ "$c_gb" -lt 5 ] || [ "$tmp_gb" -lt 5 ]; then fail "under 5 GB free: C: has $c_gb GB, /tmp has $tmp_gb GB"; fi

unset PYTHONPATH VIRTUAL_ENV UV_PROJECT_ENVIRONMENT GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
SRC="${REPO_URL:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
case "$SRC" in
  -*) fail "REPO_URL starts with -" ;;
  [A-Za-z]:[\\/]*) SRC="$(wslpath -a "$SRC")" ;;
esac

WORK="$(mktemp -d /tmp/judge-c-reproduce.XXXXXX)"
RUN_ID="$(date -u +%Y%m%d%H%M%S)-$$"
TAG="judge-c-construction:reproduce-$RUN_ID"
mkdir "$WORK/tmp" "$WORK/cache" "$WORK/uv-cache" "$WORK/logs" "$WORK/shim"
export TMPDIR="$WORK/tmp" XDG_CACHE_HOME="$WORK/cache" UV_CACHE_DIR="$WORK/uv-cache"
export PYTHONDONTWRITEBYTECODE=1 UV_FROZEN=1 UV_PYTHON=3.12 GIT_TERMINAL_PROMPT=0
CLONE="$WORK/repo"
PKG="$CLONE/environments/judge_c_construction"
ok "ref $REF, run $RUN_ID, unit label judge-c-unit=$UNIT, ${c_gb} GB free on C:, ${tmp_gb} GB free on /tmp"

# --- clone
CHECK="clone"
SHA=""
note="source is a URL"
if [ -d "$SRC" ]; then
  SHA="$(git -C "$SRC" rev-parse --verify --quiet --end-of-options "$REF^{commit}" || true)"
  [ -n "$SHA" ] || fail "the ref $REF names no commit in the source repo"
  changed="$(git --no-optional-locks -C "$SRC" status --porcelain | wc -l)"
  note="the local source has no uncommitted changes"
  if [ "$changed" -gt 0 ]; then note="uncommitted source changes are excluded ($changed paths)"; fi
fi
run 900 git clone --no-hardlinks --no-checkout -- "$SRC" "$CLONE" || fail_log "git clone failed"
if [ -z "$SHA" ]; then
  SHA="$(git -C "$CLONE" rev-parse --verify --quiet --end-of-options "$REF^{commit}" \
    || git -C "$CLONE" rev-parse --verify --quiet --end-of-options "origin/$REF^{commit}" || true)"
  [ -n "$SHA" ] || fail "the ref $REF names no commit in the clone"
fi
run 600 git -C "$CLONE" checkout --quiet --detach "$SHA" || fail_log "git checkout of $SHA failed"
[ "$(git -C "$CLONE" rev-parse HEAD)" = "$SHA" ] || fail "the clone isn't at $SHA"
ok "commit $SHA, $note"

# --- uv-lock
CHECK="uv-lock"
cd "$CLONE"
run 1200 uv sync --frozen --project "$PKG" || fail_log "uv sync --frozen failed"
run 600 env -u UV_FROZEN uv lock --check --project "$PKG" || fail_log "uv lock --check failed"
git diff --quiet "$SHA" -- environments/judge_c_construction/uv.lock || fail "uv.lock changed during the sync"
ok "uv sync --frozen and uv lock --check, uv.lock sha256 $(sha_of "$PKG/uv.lock")"

# --- image
CHECK="image"
run 1800 "$REAL_DOCKER" build --no-cache --label "judge-c-reproduce=$RUN_ID" \
  -f "$PKG/image/Dockerfile" -t "$TAG" "$PKG/app" || fail_log "docker build failed"
IMAGE_ID="$("$REAL_DOCKER" image inspect "$TAG" --format '{{.Id}}')"
base="$(sed -n 's/^FROM //p' "$PKG/image/Dockerfile" | head -1)"
case "$base" in
  *@sha256:*) pin="is pinned by digest" ;;
  *) pin="isn't pinned by digest" ;;
esac
ok "built $IMAGE_ID, base image $base $pin"

# --- manifest
CHECK="manifest"
git show "$SHA:evals/task-manifest.csv" > "$WORK/manifest-committed.csv"
run 1200 uv run --project "$PKG" python -m judge_c_construction.oracle.manifest --out "$WORK/manifest-fresh.csv" \
  || fail_log "the manifest generator failed"
fresh="$(sha_of "$WORK/manifest-fresh.csv")"
committed="$(sha_of "$WORK/manifest-committed.csv")"
[ "$fresh" = "$committed" ] || fail "regenerated sha256 $fresh, committed $committed"
cat > "$WORK/rows.py" <<'PY'
import collections
import csv
import sys

with open(sys.argv[1], newline="", encoding="utf-8") as fh:
    c = collections.Counter(r["split"] for r in csv.DictReader(fh))
print(c["public"], c["holdout"])
PY
rows="$(python3 -I "$WORK/rows.py" "$WORK/manifest-committed.csv")"
n_public="${rows% *}"
n_holdout="${rows#* }"
[ "$n_public" -gt 0 ] || fail "the manifest has no public rows"
ok "regenerated sha256 $fresh, committed $committed, $n_public public rows"
echo "holdout: not checked, the $n_holdout holdout rows need private seeds"

# --- validation
CHECK="validation"
git show "$SHA:validation/report.md" > "$WORK/report-committed.md"
# The generated report and results must be new files, so a run that writes nothing can't pass.
rm -f "$CLONE/validation/report.md" "$CLONE/validation/results.json"
run 1200 uv run --project "$PKG" python validation/run_validation.py || fail_log "run_validation.py failed"
cat > "$WORK/compare.py" <<'PY'
"""Compare every count in the committed report with counts recomputed from the fresh results."""
import json
import re
import sys

with open(sys.argv[1], encoding="utf-8") as fh:
    report = fh.read()
with open(sys.argv[2], encoding="utf-8") as fh:
    results = json.load(fh)
want, errors = {}, []


def grab(text, pattern, *keys):
    m = re.search(pattern, text, re.M)
    if not m:
        errors.append("the committed report lacks " + ", ".join(keys))
        return
    want.update(zip(keys, map(int, m.groups())))


def section(title):
    m = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", report, re.M | re.S)
    return m.group(1) if m else ""


TITLES = {"after": "Confusion matrix after the fixes", "first": "Confusion matrix on the first run"}
grab(report, r"^This report grades (\d+) answers .*: (\d+) good ones and (\d+) bad ones\.$", "answers", "good", "bad")
for name, title in TITLES.items():
    grab(section(title), r"^\| Good answer \| (\d+) \| (\d+) \|$", f"{name}_good_accepted", f"{name}_good_rejected")
    grab(section(title), r"^\| Bad answer \| (\d+) \| (\d+) \|$", f"{name}_bad_accepted", f"{name}_bad_rejected")
grab(report, r"^The grader misses (\d+) of (\d+) answers after", "after_misses", "after_total")
grab(report, r"^The first run graded (\d+) answers", "first_answers")
grab(report, r"those (\d+) cases have no first-run score", "added_cases")
grab(report, r"^The grader missed (\d+) of (\d+) answers on the first run", "first_misses", "first_total")
grab(report, r"^It rejected (\d+) good answers and accepted (\d+) bad", "first_rejected_good", "first_accepted_bad")
grab(report, r"^U10 made (\d+) grader fixes", "fixes")
want["case_rows"] = len(re.findall(r"^\| [GB]\d+ \|", section("Every case"), re.M))
if not want["case_rows"]:
    errors.append("the committed report lacks case_rows")

got = {"answers": len(results), "good": sum(r["kind"] == "good" for r in results),
       "bad": sum(r["kind"] == "bad" for r in results), "case_rows": len(results)}
for name, key in (("after", "score"), ("first", "before_score")):
    scored = [r for r in results if r[key] is not None]
    for kind in ("good", "bad"):
        passed = sum(r["kind"] == kind and r[key] == 1.0 for r in scored)
        got[f"{name}_{kind}_accepted"] = passed
        got[f"{name}_{kind}_rejected"] = sum(r["kind"] == kind for r in scored) - passed
    got[f"{name}_misses"] = got[f"{name}_good_rejected"] + got[f"{name}_bad_accepted"]
    got[f"{name}_total"] = len(scored)
got["first_answers"] = got["first_total"]
got["added_cases"] = len(results) - got["first_total"]
got["first_rejected_good"] = got["first_good_rejected"]
got["first_accepted_bad"] = got["first_bad_accepted"]
# One fix covers each bad T08 or T10 first-run miss, and one cents fix covers every good first-run miss.
first_bad = [r for r in results if r["kind"] == "bad" and r["before_score"] == 1.0]
got["fixes"] = sum(r["template"] in ("T08", "T10") for r in first_bad) + (got["first_good_rejected"] > 0)

for key in sorted(set(want) | set(got)):
    if want.get(key) != got.get(key):
        errors.append(f"{key} committed {want.get(key)} regenerated {got.get(key)}")
if errors:
    sys.exit("; ".join(errors))


def cells(name):
    return "/".join(str(got[f"{name}_{c}"]) for c in ("good_accepted", "good_rejected", "bad_accepted", "bad_rejected"))


print(f"{len(want)} counts match: answers {got['answers']}, good {got['good']}, bad {got['bad']}, "
      f"after the fixes {cells('after')} with {got['after_misses']} misses, "
      f"first run {cells('first')} with {got['first_misses']} misses, "
      f"added cases {got['added_cases']}, fixes {got['fixes']}")
PY
if ! counts="$(python3 -I "$WORK/compare.py" "$WORK/report-committed.md" "$CLONE/validation/results.json" 2>&1)"; then
  fail "$(printf '%s' "$counts" | tail -1)"
fi
cmp -s "$WORK/report-committed.md" "$CLONE/validation/report.md" || fail "the fresh report differs from the committed report"
ok "$counts (first-run scores come from the committed results-before.json), report.md matches byte for byte"

# --- docker-gold
CHECK="docker-gold"
cat > "$WORK/shim/docker" <<SHIM
#!/usr/bin/env bash
args=()
image="unmatched"
for a in "\$@"; do
  if [ "\$a" = "judge-c-construction:dev" ]; then a="$TAG"; fi
  if [ "\$a" = "$TAG" ]; then image="$TAG"; fi
  args+=("\$a")
done
if [ "\${args[0]:-}" = "run" ]; then
  echo "\$image" >> "$WORK/images.txt"
  exec "$REAL_DOCKER" run --label judge-c-reproduce=$RUN_ID --label judge-c-unit=$UNIT --cpus=2 --memory=2g "\${args[@]:1}"
fi
exec "$REAL_DOCKER" "\${args[@]}"
SHIM
chmod +x "$WORK/shim/docker"
: > "$WORK/images.txt"
# The log tail can hide the gold pass, so the FAIL line carries its summary lines and its first error line.
gold_reason() {
  grep '^summary check: ' "$LOG" | sed 's/^summary check: //' | paste -sd ';' | sed 's/;/, then /' || true
  grep -m1 -E '^[A-Za-z]+Error: ' "$LOG" | sed "s#$WORK#<work>#g" || true
}
run 1800 env "PATH=$WORK/shim:$PATH" "JUDGE_C_UNIT=$UNIT" EXPECT=2 bash "$CLONE/scripts/validate-docker.sh" -n 2 -c 1 \
  || fail_log "validate-docker.sh exited nonzero, $(gold_reason | paste -sd " ")"
n_ok="$(grep -c '^summary check: valid=2 total=2$' "$LOG" || true)"
[ "$n_ok" = 2 ] || fail_log "expected 2 summary lines with valid=2 total=2, found $n_ok"
n_runs="$(grep -c . "$WORK/images.txt" || true)"
n_tag="$(grep -cxF "$TAG" "$WORK/images.txt" || true)"
# Each of the 4 validations (2 gold, 2 noop) starts a task container and one verifiers proxy-listener container.
[ "$n_runs" = 8 ] || fail_log "expected 8 container runs, measured $n_runs"
[ "$n_tag" = "$n_runs" ] || fail_log "$((n_runs - n_tag)) of $n_runs container runs used another image"
ok "gold 2 of 2 valid, noop 2 of 2 valid, $n_tag of $n_runs container runs used the rebuilt image"

# --- leftovers
CHECK="leftovers"
left="$("$REAL_DOCKER" ps -aq --filter "label=judge-c-reproduce=$RUN_ID")"
left="$left$("$REAL_DOCKER" ps -aq --filter "label=judge-c-unit=$UNIT")"
[ -z "$left" ] || fail "containers left behind: $(echo $left)"
LOG=""
cleanup
set -e
left="$("$REAL_DOCKER" images -q "$TAG")" || fail "docker images failed after cleanup"
[ -z "$left" ] || fail "the image tag $TAG is still there"
[ ! -e "$WORK" ] || fail "the work folder is still there"
ok "no container, image tag or work folder remains"
echo "REPRODUCE PASS $SHA (public rows only)"
