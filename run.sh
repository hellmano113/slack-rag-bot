#!/bin/bash
cd "$(dirname "$0")"
set -a; . ./.env; set +a
while true; do
  .venv/bin/python bot.py
  echo "[run.sh] bot exited, restart in 5s"
  sleep 5
done
