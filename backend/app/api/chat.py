"""Chat front door and the autonomous watcher's desk updates."""

from __future__ import annotations

import time

from fastapi import APIRouter

from ..agents.chat import route
from ..graph import watcher
from .schemas import ChatReq

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
def chat(req: ChatReq) -> dict:
    return route(req.message, req.lang, req.provenance, req.mode, req.symbols)


@router.get("/updates")
def updates(since: float = 0) -> dict:
    return {"updates": [u for u in watcher.UPDATES if u["ts"] > since], "now": time.time()}


@router.post("/updates/check")
def updates_check() -> dict:
    """Run the autonomous watcher now (it also runs by itself every 10 minutes)."""
    return {"posted": watcher.check_once()}
