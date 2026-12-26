#!/usr/bin/env bash
# Stop processes started by scripts/start_all.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -d runtime/pids ]]; then
  echo "nothing to stop"
  exit 0
fi

for pidfile in runtime/pids/*.pid; do
  [[ -e "$pidfile" ]] || continue
  pid="$(cat "$pidfile")"
  if kill -0 "$pid" 2>/dev/null; then
    # setsid makes the recorded pid the process-group leader.
    kill -- "-$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true
    echo "stopped $(basename "$pidfile" .pid) (pid $pid)"
  fi
  rm -f "$pidfile"
done
