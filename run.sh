#!/bin/bash
cd "$(dirname "$0")"
set -a; . ./.env; set +a
exec .venv/bin/python bot.py
