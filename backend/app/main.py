"""FastAPI application: middleware, startup and the API routers.

The routes live in `app/api/`, one module per area of the product:

    meta       health, covered universe, LLM cost log
    research   desk runs, the live SSE stream, the feed, the memo
    forecasts  ML forecasts, the model card, the paper portfolio
    market     evidence catalogue, pillar scores, macro, smart money, company, Road Ahead,
               Time Machine, crash simulator
    knowledge  knowledge graph and the Graph-RAG copilot
    chat       chat front door and the watcher's desk updates
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response

from .api import chat, forecasts, knowledge, market, meta, research
from .api.frontend import mount_frontend
from .config import CORS_ORIGINS, FROZEN
from .graph import runtime, watcher
from .jsonsafe import SafeJSONResponse
from .kg import graph as kg
from .metrics.engine import universe_scores

log = logging.getLogger(__name__)

DISCLOSURE_HEADER = "Research and education. Paper trading only."
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


def _warm_caches() -> None:
    """Build the universe scores and the knowledge graph so the first page loads are fast."""
    try:
        t = time.time()
        universe_scores()
        kg.build()
        log.info("[warmup] metrics + KG ready in %.0fs", time.time() - t)
    except Exception:  # thread boundary: pages build lazily on first request instead
        log.warning("[warmup] failed", exc_info=True)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    runtime.load_history()
    if not FROZEN:  # a frozen dataset has no live watcher and no live metric / graph builds
        watcher.start()
        threading.Thread(target=_warm_caches, daemon=True).start()
        from .data.logos import prewarm
        from .data.universe import UNIVERSE

        prewarm([s.symbol for s in UNIVERSE])  # real company logos for the core stocks, one at a time
    yield


app = FastAPI(title="FlashCash research desk", version="1.0.0", default_response_class=SafeJSONResponse, lifespan=lifespan)
# Production serves the UI from this same origin, so CORS is only needed for the Vite dev server.
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


@app.middleware("http")
async def disclosure_and_security_headers(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    resp = await call_next(request)
    resp.headers["X-Disclosure"] = DISCLOSURE_HEADER
    for k, v in SECURITY_HEADERS.items():
        resp.headers.setdefault(k, v)
    return resp


for module in (meta, research, forecasts, market, knowledge, chat):
    app.include_router(module.router)

mount_frontend(app)  # last: its catch-all must not shadow the API routes
