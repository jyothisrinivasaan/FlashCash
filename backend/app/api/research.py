"""Desk runs: start an analysis, follow it live, add feed items, read the memo."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from ..agents.memo import build_memo
from ..graph import runtime
from .runs import start_analysis
from .schemas import FeedItem

router = APIRouter(prefix="/api", tags=["research"])

STREAM_POLL_SECONDS = 0.3


@router.post("/analyze/{symbol}")
def analyze(symbol: str, lang: str = "en") -> dict:
    try:
        return {"run_id": start_analysis(symbol, lang)}
    except KeyError as e:
        raise HTTPException(404, str(e)) from e


@router.get("/runs/{run_id}")
def get_run(run_id: str) -> dict:
    r = runtime.RUNS.get(run_id)
    if not r:
        raise HTTPException(404, "unknown run")
    return {"status": r["status"], "events": r["events"], "result": r["result"]}


@router.get("/runs/{run_id}/stream")
async def stream_run(run_id: str) -> EventSourceResponse:
    """Server-Sent Events: every agent step as it happens, then a final `done` event."""
    if run_id not in runtime.RUNS:
        raise HTTPException(404, "unknown run")

    async def events() -> AsyncIterator[dict]:
        sent = 0
        while True:
            run = runtime.RUNS[run_id]
            pending = run["events"]
            while sent < len(pending):
                yield {"event": "progress", "data": json.dumps(pending[sent])}
                sent += 1
            if run["status"] != "running":
                yield {"event": "done", "data": json.dumps({"status": run["status"]})}
                return
            await asyncio.sleep(STREAM_POLL_SECONDS)

    return EventSourceResponse(events())


@router.get("/latest/{symbol}")
def latest(symbol: str) -> dict:
    h = runtime.HISTORY.get(symbol.upper())
    if not h:
        raise HTTPException(404, "no analysis yet")
    return h[-1]


@router.post("/feed")
def add_feed(item: FeedItem) -> dict:
    """Add an item to the feed; it passes the guard, and affected stocks re-run live."""
    d = runtime.add_feed_item(item.title, item.text, item.source, item.url, item.tickers, item.provenance)
    targets = item.tickers or list(runtime.HISTORY)
    runs = {t: start_analysis(t, item.lang) for t in targets} if item.rerun else {}
    return {"doc_id": d.doc_id, "reruns": runs}


@router.get("/feed")
def list_feed() -> dict:
    return {"items": [d.to_dict() for d in runtime.FEED]}


@router.get("/memo/{run_id}")
def memo(run_id: str) -> dict:
    try:
        return build_memo(run_id)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e
