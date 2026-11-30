#!/usr/bin/env bash
# Proves the verifiers docker runtime on this laptop with the one-task spike taskset.
# The script runs three checks, one after another, and prints each one's output:
#   1. vf-validate --only-gold under the docker runtime
#   2. vf-validate --only-noop under the docker runtime
#   3. vf-run -n 1 -r 1 against the local scripted stub, with the null harness
set -euo pipefail

if ! grep -qi microsoft /proc/version 2>/dev/null; then
  export MSYS_NO_PATHCONV=1
  win_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -W)"
  wsl_dir="$(wsl -d Ubuntu -e wslpath -a "$win_dir" | tr -d '\r')"
  exec wsl -d Ubuntu -- bash "$wsl_dir/prove.sh" "$@"
fi

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"
export PATH="$HOME/.local/bin:$PATH"
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/judge-c-spike"
export SPIKE_STUB_KEY="local-stub-no-secret"

free_gb="$(df -BG --output=avail /mnt/c | tail -1 | tr -dc '0-9')"
echo "== disk: ${free_gb} GB free on C:"
if [ "$free_gb" -lt 5 ]; then
  echo "prove.sh: stopping, C: has under 5 GB free" >&2
  exit 1
fi

# The verifiers docker backend sets only its own label, so this shim adds the unit label.
SHIM_DIR="$(mktemp -d)"
REAL_DOCKER="$(command -v docker)"
cat > "$SHIM_DIR/docker" <<SHIM
#!/usr/bin/env bash
if [ "\${1:-}" = "run" ]; then
  shift
  exec "$REAL_DOCKER" run --label judge-c-unit=U05 "\$@"
fi
exec "$REAL_DOCKER" "\$@"
SHIM
chmod +x "$SHIM_DIR/docker"
export PATH="$SHIM_DIR:$PATH"

STUB_PID=""
cleanup() {
  if [ -n "$STUB_PID" ]; then
    kill "$STUB_PID" 2>/dev/null || true
    wait "$STUB_PID" 2>/dev/null || true
  fi
  rm -rf "$SHIM_DIR"
}
trap cleanup EXIT

echo "== uv sync"
uv sync --quiet

check_summary() {
  python3 -c '
import json, sys
text = sys.stdin.read()
summary = json.loads(text[text.index("\n{") + 1 :])
valid, total = summary["outcomes"]["valid"], summary["total"]
print(f"summary check: valid={valid} total={total}")
assert total >= 1 and valid == total, "vf-validate did not pass every task"
'
}

for mode in gold noop; do
  echo "== vf-validate --only-$mode (docker runtime)"
  out="$(uv run --no-sync vf-validate judge-c-spike "--only-$mode" \
    --runtime.type docker --runtime.cpu 2 --runtime.memory 2 -o "$(mktemp -d)" 2>&1)"
  printf '%s\n' "$out"
  printf '%s\n' "$out" | check_summary
done

echo "== stub server"
STUB_OUT="$(mktemp)"
"$UV_PROJECT_ENVIRONMENT/bin/python" stub_server.py --port 0 > "$STUB_OUT" &
STUB_PID=$!
for _ in $(seq 1 100); do
  [ -s "$STUB_OUT" ] && break
  sleep 0.1
done
PORT="$(head -1 "$STUB_OUT")"
echo "stub listening on 127.0.0.1:$PORT"

echo "== vf-run -n 1 -r 1 against the stub (docker runtime, null harness)"
run_out="$(uv run --no-sync vf-run judge-c-spike -m stub/scripted -n 1 -r 1 \
  --client.base-url "http://127.0.0.1:$PORT/v1" --client.api-key-var SPIKE_STUB_KEY \
  --env.agent.harness.id null \
  --env.agent.runtime.type docker --env.agent.runtime.cpu 2 --env.agent.runtime.memory 2 \
  -o "$(mktemp -d)" 2>&1)"
printf '%s\n' "$run_out"
printf '%s\n' "$run_out" | grep -E '^1/1 episodes ok, mean reward 1\.000'

echo "== prove.sh: all three checks passed"
