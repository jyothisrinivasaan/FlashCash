#!/usr/bin/env bash
# One-time setup (macOS/Linux). Requires Python 3.11+ and Node 20+.
set -e
cd "$(dirname "$0")/backend"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
.venv/bin/python -m app.ml.forecaster
cd ../frontend && npm install
echo "Setup done. Add OPENROUTER_API_KEY to backend/.env, then run: bash start.sh"
