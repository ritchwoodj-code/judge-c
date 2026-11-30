#!/usr/bin/env bash
# Runs vf-validate --only-gold, then --only-noop, on the Judge-C taskset under the docker runtime.
# Extra arguments pass through to vf-validate, and EXPECT sets the task count to check (40 by default).
# Each container gets 2 CPUs, 2 GB of memory and the judge-c-unit label, set by JUDGE_C_UNIT (judge-c-manual by default).
# The vf-validate flags match the queue verify command, and the script prints each mode's summary.json.
# Cleanup removes only containers with both the unit label and the verifiers vf- name prefix.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
UNIT="${JUDGE_C_UNIT:-judge-c-manual}"
export PATH="$HOME/.local/bin:$PATH"

free_gb="$(df -BG --output=avail /mnt/c | tail -1 | tr -dc '0-9')"
echo "== disk: ${free_gb} GB free on C:"
if [ "$free_gb" -lt 5 ]; then
  echo "validate-docker.sh: stopping, C: has under 5 GB free" >&2
  exit 1
fi

echo '$ docker image inspect judge-c-construction:dev --format {{.Id}}'
if ! docker image inspect judge-c-construction:dev --format '{{.Id}}'; then
  echo '$ docker build -f image/Dockerfile -t judge-c-construction:dev app'
  (cd environments/judge_c_construction && docker build -f image/Dockerfile -t judge-c-construction:dev app) || exit 1
fi

# The verifiers docker backend sets only its own label, so this shim adds the unit label.
SHIM_DIR="$(mktemp -d)"
REAL_DOCKER="$(command -v docker)"
cat > "$SHIM_DIR/docker" <<SHIM
#!/usr/bin/env bash
if [ "\${1:-}" = "run" ]; then
  shift
  exec "$REAL_DOCKER" run --label judge-c-unit=$UNIT "\$@"
fi
exec "$REAL_DOCKER" "\$@"
SHIM
chmod +x "$SHIM_DIR/docker"
cleanup() {
  rm -rf "$SHIM_DIR"
  left="$("$REAL_DOCKER" ps -aq --filter "label=judge-c-unit=$UNIT" --filter name=vf-)"
  [ -n "$left" ] && "$REAL_DOCKER" rm -f $left >/dev/null
  echo "== leftover $UNIT containers: $("$REAL_DOCKER" ps -aq --filter "label=judge-c-unit=$UNIT" | wc -l)"
  echo "== leftover vf-* containers: $("$REAL_DOCKER" ps -aq --filter name=vf- | wc -l)"
}
trap cleanup EXIT
export PATH="$SHIM_DIR:$PATH"

check_summary() {
  EXPECT="${EXPECT:-40}" python3 -c '
import os
import json, sys
text = sys.stdin.read()
summary = json.loads(text[text.index("\n{") + 1 :])
valid, total = summary["outcomes"]["valid"], summary["total"]
print(f"summary check: valid={valid} total={total}")
assert total == int(os.environ["EXPECT"]) and valid == total, "vf-validate did not pass every task"
'
}

status=0
for mode in gold noop; do
  outdir="$(mktemp -d)"
  echo "\$ uv run --project environments/judge_c_construction vf-validate judge-c-construction --only-$mode --runtime.type docker --runtime.cpu 2 --runtime.memory 2 -o $outdir"
  start=$(date +%s)
  out="$(uv run --project environments/judge_c_construction vf-validate judge-c-construction "--only-$mode" \
    --runtime.type docker --runtime.cpu 2 --runtime.memory 2 -o "$outdir" "$@" 2>&1)"
  code=$?
  printf '%s\n' "$out"
  echo "exit=$code elapsed=$(( $(date +%s) - start ))s"
  echo "\$ find $outdir -name summary.json -exec cat {} +"
  find "$outdir" -name summary.json -exec cat {} +
  echo
  [ "$code" -eq 0 ] || status=1
  printf '%s\n' "$out" | check_summary || status=1
done
echo "validate-docker.sh status=$status"
exit $status
