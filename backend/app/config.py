"""Central configuration loaded from environment (.env)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

CACHE_DIR = BACKEND_DIR / "cache"
MODELS_DIR = BACKEND_DIR / "models"
SNAPSHOT_DIR = BACKEND_DIR / "snapshot"  # committed fallback data for the demo
for d in (CACHE_DIR, MODELS_DIR, SNAPSHOT_DIR):
    d.mkdir(exist_ok=True)

DB_PATH = CACHE_DIR / "desk.db"

# DATA_MODE=frozen runs the desk on one provided dataset only (see data/frozen.py, docs/DATASET_SCHEMA.md)
DATA_MODE = os.getenv("DATA_MODE", "live").lower()
FROZEN = DATA_MODE == "frozen"
DATASET_PATH = os.getenv("FROZEN_DATASET", "")

# A DeepSeek key may be supplied as DEEPSEEK_API; it only takes effect together with MODEL_FAST
# (and LLM_PROVIDER is not forced to claude_code), so nothing is billed unless you opt in.
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY") or os.getenv("DEEPSEEK_API", "")
if not os.getenv("OPENROUTER_API_KEY") and os.getenv("DEEPSEEK_API") and not os.getenv("LLM_BASE_URL"):
    os.environ["LLM_BASE_URL"] = "https://api.deepseek.com"
# Any OpenAI-compatible endpoint works: OpenRouter (default) or DeepSeek (https://api.deepseek.com).
# The key goes in OPENROUTER_API_KEY either way; set MODEL_FAST / MODEL_STRONG to that provider's model ids.
OPENROUTER_BASE_URL = os.getenv("LLM_BASE_URL") or "https://openrouter.ai/api/v1"
MODEL_FAST = os.getenv("MODEL_FAST", "")
MODEL_STRONG = os.getenv("MODEL_STRONG", "") or MODEL_FAST

# Risk limits (defaults; the user's risk profile can tighten them)
MAX_POSITION = 0.20
MAX_SECTOR = 0.35
MAX_DRAWDOWN = 0.15
CASH_FLOOR = 0.10

# Forecast
HORIZON_DAYS = 20  # ~4 weeks of trading days
JUDGE_MAX_LOGIT_SHIFT = 0.4  # LLM may nudge ML probability by at most this in log-odds

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

# Browser origins allowed to call the API cross-origin (comma-separated). The deployed app is same-origin.
CORS_ORIGINS = [o.strip() for o in (os.getenv("CORS_ORIGINS") or "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

DISCLOSURE = (
    "Education, not investment advice. Forecasts are probabilities, not promises; "
    "markets can fall and you can lose money. Paper trades only — no real money is used."
)
