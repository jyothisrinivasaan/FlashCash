"""Autonomous watcher: the desk re-researches a stock on its own when new evidence appears.

Every WATCH_SECONDS it checks NSE filings and news for each stock the desk covers. If it finds
evidence the last run didn't have (and that run is older than MIN_GAP), it re-runs the stock and
posts a desk update. Updates are polled by the chat UI.
"""

from __future__ import annotations

import logging
import threading
import time

from ..errors import DATA_ERRORS
from . import runtime

log = logging.getLogger(__name__)

WATCH_SECONDS = 600
MIN_GAP = 1200
UPDATES: list[dict] = []
_started = False


def _evidence_ids(symbol: str) -> set[str]:
    from ..data.news import company_news
    from ..data.official import nse_announcements

    ids = set()
    for fn in (lambda: nse_announcements(symbol), lambda: company_news(symbol)):
        try:
            ids |= {d.doc_id for d in fn()}
        except DATA_ERRORS:
            log.info("watcher evidence source unavailable for %s", symbol, exc_info=True)
    return ids


def check_once() -> list[dict]:
    from ..agents.chat import start_run

    posted = []
    for sym, hist in list(runtime.HISTORY.items()):
        last = hist[-1]
        if time.time() - last.get("_ts", 0) < MIN_GAP:
            continue
        new = _evidence_ids(sym) - set(last.get("evidence_ids", []))
        if new:
            rid = start_run(sym)
            u = {
                "ts": time.time(),
                "symbol": sym,
                "run_id": rid,
                "new_items": len(new),
                "prev_prob": last["final_prob"],
                "reason": f"{len(new)} new filing/news item(s) since the last run",
            }
            UPDATES.append(u)
            posted.append(u)
    return posted


def start() -> None:
    global _started
    if _started:
        return
    _started = True

    def loop() -> None:
        while True:
            time.sleep(WATCH_SECONDS)
            try:
                check_once()
            except Exception:
                log.warning("[watcher] check failed", exc_info=True)  # thread boundary: keep watching

    threading.Thread(target=loop, daemon=True).start()
