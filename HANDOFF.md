# Handoff: FlashCash (AI research desk)

## Run it (Windows)
```powershell
./setup.ps1      # first time only: Python venv + packages, npm install, trains the forecaster
./start.ps1      # starts backend (http://127.0.0.1:8000) + frontend (http://127.0.0.1:5173)
```
macOS/Linux: `bash setup.sh` then `bash start.sh`.

## LLM
- Put `OPENROUTER_API_KEY` in `backend/.env` (copy from `backend/.env.example`). Models: `anthropic/claude-haiku-5.5` (agents), `anthropic/claude-sonnet-5.5` (Judge, memo).
- With no key, the agents use the local Claude Code CLI (`claude -p`) if it's installed; otherwise offline stand-ins.

## Test
`backend/.venv/Scripts/python backend/tests/test_market_shocks.py` runs the real / fake / poisoned Market Shock tests (backend must be running).

## Where things are
- `backend/app/graph/pipeline.py`: LangGraph desk (ingest → guard → research → debate → judge → verify → explain)
- `backend/app/agents/`: chat router, desk agents, memo, copilot, discovery
- `backend/app/metrics/`: ~80-metric engine, company story, road ahead, macro
- `backend/app/ml/`: LightGBM forecaster, FinBERT sentiment, features
- `backend/app/guard/`: injection defence, source verification
- `backend/app/kg/`: knowledge graph · `backend/app/risk/`: portfolio + stress tests
- `frontend/src/pages/Chat.tsx`: chat home · `frontend/src/components/chat/`: live analysis, memo, theatre

## Known issues / next steps
1. Speed: a full run takes ~100 s on `claude -p`. Use the OpenRouter key, cap max_tokens, merge the debate into one call, and show the code-computed answer first.
2. Memo PDF: printing clips inside the chat card. Move the memo to its own `/memo/:id` page with a white print style.
3. Opening tone of timing answers should be positive (move the disclaimer to the end).

Docs: README.md · PLAN.md · METRICS.md · SYSTEM_IO.md · DATA_SOURCES.md · HANDBOOK_NOTES.md
