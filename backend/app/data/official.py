"""Tier-1 official sources: NSE corporate announcements and RBI press releases."""

from __future__ import annotations

import time

import feedparser
import requests

from ..config import USER_AGENT
from .cache import cached
from .documents import TIER_OFFICIAL, Document, make_doc_id
from .news import _clean
from .universe import get_stock

_nse_session: requests.Session | None = None
_nse_session_at = 0.0


def _nse() -> requests.Session:
    """NSE's API needs cookies from the homepage; refresh every 10 minutes."""
    global _nse_session, _nse_session_at
    if _nse_session is None or time.time() - _nse_session_at > 600:
        s = requests.Session()
        s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"})
        s.get("https://www.nseindia.com", timeout=15)
        _nse_session, _nse_session_at = s, time.time()
    return _nse_session


def nse_announcements(symbol: str, limit: int = 15) -> list[Document]:
    stock = get_stock(symbol)

    def fetch() -> list[dict]:
        url = f"https://www.nseindia.com/api/corporate-announcements?index=equities&symbol={quote(stock.symbol)}"
        r = _nse().get(url, timeout=20)
        r.raise_for_status()
        rows = r.json()
        keep = ("symbol", "desc", "an_dt", "sort_date", "attchmntText", "voiceSummary", "attchmntFile", "seq_id")
        return [{k: row.get(k) for k in keep} for row in rows[:60]]

    rows = cached("nse_ann", stock.symbol, 3600, fetch)[:limit]
    docs = []
    for row in rows:
        body = " ".join(x for x in (row.get("attchmntText"), row.get("voiceSummary")) if x)
        docs.append(
            Document(
                doc_id=make_doc_id("nse", str(row.get("seq_id")), row.get("attchmntFile") or ""),
                kind="filing",
                title=f"{stock.name}: {row.get('desc') or 'Announcement'}",
                text=_clean(body),
                source="NSE corporate announcement",
                url=row.get("attchmntFile") or "https://www.nseindia.com",
                published=row.get("sort_date") or row.get("an_dt") or "",
                tier=TIER_OFFICIAL,
                tickers=[stock.symbol],
                status="accepted",
            )
        )
    return docs


def rbi_press_releases(limit: int = 20) -> list[Document]:
    url = "https://www.rbi.org.in/pressreleases_rss.xml"

    def fetch() -> list[dict]:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        r.raise_for_status()
        return [dict(e) for e in feedparser.parse(r.content).entries]

    docs = []
    for e in cached("rbi", url, 3600, fetch)[:limit]:
        title = _clean(e.get("title", ""))
        docs.append(
            Document(
                doc_id=make_doc_id("rbi", e.get("link", ""), title),
                kind="macro",
                title=title,
                text=f"{title}. {_clean(e.get('summary', ''))}"[:2000],
                source="Reserve Bank of India",
                url=e.get("link", ""),
                published=e.get("published", ""),
                tier=TIER_OFFICIAL,
                status="accepted",
            )
        )
    return docs


def quote(s: str) -> str:
    from urllib.parse import quote as q

    return q(s, safe="")
