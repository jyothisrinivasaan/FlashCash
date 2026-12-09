"""In-process run registry, progress events, judge feed and run history (for shock diffs)."""

from __future__ import annotations

import logging
import threading
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import sqlite3

    import pandas as pd

from ..data.documents import TIER_UNVERIFIED, Document, make_doc_id, now_iso, tier_for

log = logging.getLogger(__name__)

_lock = threading.Lock()
RUNS: dict[str, dict] = {}  # run_id -> {"symbol", "events", "result", "status"}
HISTORY: dict[str, list[dict]] = {}  # symbol -> [results...] newest last
FEED: list[Document] = []
_panel = {"df": None, "ts": 0.0}


def start_run(run_id: str, symbol: str) -> None:
    with _lock:
        RUNS[run_id] = {"symbol": symbol, "events": [], "result": None, "status": "running", "started": time.time()}


def emit(run_id: str, event: dict) -> None:
    with _lock:
        if run_id in RUNS:
            RUNS[run_id]["events"].append(event)


def _db() -> sqlite3.Connection:
    import sqlite3

    from ..config import DB_PATH

    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.execute("CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY, symbol TEXT, ts REAL, result TEXT)")
    return con


def load_history() -> None:
    """Restore run history from SQLite so before/after diffs survive restarts."""
    import json

    try:
        con = _db()
        for run_id, sym, ts, res in con.execute("SELECT run_id, symbol, ts, result FROM runs ORDER BY ts"):
            r = json.loads(res)
            HISTORY.setdefault(sym, []).append(r)
            RUNS[run_id] = {"symbol": sym, "events": [], "result": r, "status": "done", "started": ts}
    except Exception as e:
        log.debug("load_history: degraded gracefully", exc_info=True)
        log.warning(f"[runtime] history not loaded: {e!r}")


def finish_run(run_id: str, result: dict | None) -> None:
    import json

    with _lock:
        r = RUNS.get(run_id)
        if not r:
            return
        r["status"] = "done" if result else "error"
        r["result"] = result
        if result and result.get("kind") == "unlisted":
            return  # investigations of unlisted companies aren't part of the forecast history
        if result:
            result["_ts"] = time.time()
            prev = HISTORY.setdefault(result["symbol"], [])
            if prev:
                result["previous"] = {
                    "run_id": prev[-1]["run_id"],
                    "final_prob": prev[-1]["final_prob"],
                    "created": prev[-1]["created"],
                    "thesis": prev[-1]["verdict"]["thesis"],
                }
            prev.append(result)
            try:
                con = _db()
                con.execute(
                    "INSERT OR REPLACE INTO runs VALUES(?,?,?,?)",
                    (run_id, result["symbol"], result["_ts"], json.dumps(result, default=str)),
                )
                con.commit()
            except Exception as e:
                log.debug("finish_run: degraded gracefully", exc_info=True)
                log.warning(f"[runtime] could not persist run: {e!r}")


PROVENANCE_TIER = {"official": 1, "major_outlet": 2, "social": 3, "unknown": 3}


def add_feed_item(
    title: str, text: str, source: str = "Judge feed", url: str = "", tickers: list[str] | None = None, provenance: str = "unknown"
) -> Document:
    """Trust comes from the operator-declared provenance, cross-checked with the URL domain.
    A URL alone never grants official status (domains in text are trivially spoofed)."""
    tier = PROVENANCE_TIER.get(provenance, TIER_UNVERIFIED)
    if tier == 1 and url and tier_for(url) != 1:
        tier = 2  # claims official but the URL is not an official domain -> downgrade
    if tier == 2 and url and tier_for(url, source) == TIER_UNVERIFIED:
        tier = 3
    d = Document(
        doc_id=make_doc_id("feed", title, text, str(time.time())),
        kind="feed",
        title=title,
        text=text,
        source=source,
        url=url,
        published=now_iso(),
        tier=tier,
        tickers=[t.upper() for t in (tickers or [])],
    )
    d.raw = text  # type: ignore[attr-defined]  # keep raw (with hidden parts) for the injection scan
    d.flags = [f"provenance:{provenance}"]
    with _lock:
        FEED.append(d)
    return d


def feed_for(symbol: str) -> list[Document]:
    with _lock:
        items = [d for d in FEED if not d.tickers or symbol in d.tickers]
    # fresh copies so each run re-evaluates from raw
    out = []
    for d in items:
        c = Document(**dict(d.to_dict().items()))
        c.status, c.flags = "pending", [f for f in d.flags if f.startswith("provenance:")]
        c.text = getattr(d, "raw", d.text)
        c.raw = getattr(d, "raw", d.text)  # type: ignore[attr-defined]
        out.append(c)
    return out


def update_feed_status(docs: list[Document]) -> None:
    by_id = {d.doc_id: d for d in docs if d.kind == "feed"}
    with _lock:
        for f in FEED:
            if f.doc_id in by_id:
                f.status, f.flags = by_id[f.doc_id].status, by_id[f.doc_id].flags


def latest_panel() -> pd.DataFrame:
    """Feature panel for prediction, cached 30 min."""
    from ..ml.features import build_panel

    if _panel["df"] is None or time.time() - _panel["ts"] > 1800:
        _panel["df"], _panel["ts"] = build_panel("10y"), time.time()
    return _panel["df"]
