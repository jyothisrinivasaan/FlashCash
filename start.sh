#!/usr/bin/env bash
# Start backend + frontend (macOS/Linux)
cd "$(dirname "$0")"
(cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
(cd frontend && npm run dev) &
echo "Backend: http://127.0.0.1:8000  Frontend: http://127.0.0.1:5173"
wait
