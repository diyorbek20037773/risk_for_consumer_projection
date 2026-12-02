#!/usr/bin/env bash
# Run a long Python job (scraper / pipeline) in the background, detached from
# the terminal, with stdout+stderr in logs/<name>.stdout and the PID in
# logs/<name>.pid. Scrapers cache every response in data/raw/, so re-running
# the same command after a crash/reboot resumes where it stopped.
#
#   scripts/run_bg.sh start  etender_protocols  -m scraper.etender_protocols fetch
#   scripts/run_bg.sh status etender_protocols
#   scripts/run_bg.sh tail   etender_protocols
#   scripts/run_bg.sh stop   etender_protocols
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p logs
PY="${PYTHON:-$ROOT/.venv/Scripts/python}"
[ -x "$PY" ] || PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || PY="python"
export PYTHONIOENCODING=utf-8 PYTHONUNBUFFERED=1

cmd="${1:-}"; name="${2:-}"
[ -n "$cmd" ] && [ -n "$name" ] || { sed -n '2,12p' "$0"; exit 2; }
shift 2
pidf="logs/$name.pid"; out="logs/$name.stdout"
running() { [ -f "$pidf" ] && kill -0 "$(cat "$pidf")" 2>/dev/null; }

case "$cmd" in
  start)
    if running; then echo "$name already running (pid $(cat "$pidf"))"; exit 1; fi
    [ "$#" -gt 0 ] || { echo "usage: $0 start <name> <python args...>"; exit 2; }
    echo "=== $(date '+%F %T') start: $PY $*" >> "$out"
    nohup "$PY" "$@" >> "$out" 2>&1 &
    echo $! > "$pidf"
    echo "$name started (pid $!), log: $out" ;;
  status)
    if running; then echo "$name running (pid $(cat "$pidf"))"; else echo "$name not running"; fi
    tail -n 3 "$out" 2>/dev/null || true ;;
  tail) tail -n 50 -f "$out" ;;
  stop)
    if running; then kill "$(cat "$pidf")" && echo "$name stopped"; else echo "$name not running"; fi
    rm -f "$pidf" ;;
  *) echo "unknown command: $cmd"; exit 2 ;;
esac
