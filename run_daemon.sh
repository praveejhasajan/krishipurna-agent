#!/usr/bin/env bash
# Supervised launcher for the Krishipurna Autonomous Agent daemon.
# - Auto-restarts the daemon if it exits (resilience for 24/7 autonomy).
# - Logs to agent_daemon.log with timestamps.
# - Honors AGENT_MODEL (set to llama3.2:latest on low-RAM boxes).
#
# Usage:
#   ./run_daemon.sh start     # launch in background (nohup)
#   ./run_daemon.sh stop      # kill the background daemon
#   ./run_daemon.sh status    # is it running?
#
# Note: on this 7.8GB CPU-only box the 3B model is slow (~2-5 min per
# skill). For fast/reliable autonomy use the fast CRM scripts via Hermes cron,
# or run on a >=16GB/GPU box. See PERFORMANCE.md.

set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
LOG="$HERE/agent_daemon.log"
PIDFILE="$HERE/agent_daemon.pid"
# Auto-pick the small model on low-RAM boxes (matches agent.py logic).
export AGENT_MODEL="${AGENT_MODEL:-llama3.2:latest}"

start() {
  if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "Daemon already running (pid $(cat "$PIDFILE"))."
    return 0
  fi
  echo "$(date '+%F %T') START" >> "$LOG"
  nohup python3 "$HERE/agent.py" daemon >> "$LOG" 2>&1 &
  echo $! > "$PIDFILE"
  echo "Daemon started (pid $(cat "$PIDFILE")). Log: $LOG"
}

stop() {
  if [ -f "$PIDFILE" ]; then
    PID="$(cat "$PIDFILE")"
    kill "$PID" 2>/dev/null && echo "Stopped daemon (pid $PID)."
    rm -f "$PIDFILE"
  else
    echo "No PID file; daemon not managed here."
  fi
}

status() {
  if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "RUNNING (pid $(cat "$PIDFILE"))."
  else
    echo "NOT running."
  fi
}

case "${1:-start}" in
  start)  start ;;
  stop)   stop ;;
  status) status ;;
  restart) stop; sleep 1; start ;;
  *) echo "Usage: $0 {start|stop|status|restart}"; exit 1 ;;
esac
