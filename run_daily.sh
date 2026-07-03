#!/bin/zsh
set -eu

REPO="${0:A:h}"
LOG_DIR="$REPO/logs"
mkdir -p "$LOG_DIR"
cd "$REPO"

{
  echo "[$(/bin/date -Iseconds)] Starting internship tracker"
  "$REPO/.venv/bin/internship-tracker"
  echo "[$(/bin/date -Iseconds)] Finished successfully"
} >> "$LOG_DIR/cron.log" 2>&1
