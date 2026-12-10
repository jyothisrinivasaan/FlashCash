"""News via RSS: Google News per company + major Indian market feeds (cached)."""

from __future__ import annotations

import logging
import re
from html import unescape
from urllib.parse import quote_plus

import feedparser
import requests

from ..config import USER_AGENT
from ..errors import DATA_ERRORS
from .cache import cached
from .documents import Document, make_doc_id, tier_for
from .universe import get_stock

log = logging.getLogger(__name__)

MARKET_FEEDS = {
    "Economic Times": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "Moneycontrol": "https://www.moneycontrol.com/rss/business.xml",
    "Livemint": "https://www.livemint.com/rss/markets",
}

_TAG = re.compile(r"<[^>]+>")


def _clean(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(_TAG.sub(" ", html or ""))).strip()


def _parse(url: str) -> list[dict]:
    r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
    r.raise_for_status()
    feed = feedparser.parse(r.content)
    return [dict(e) for e in feed.entries]


def company_news(symbol: str, limit: int = 15) -> list[Document]:
    stock = get_stock(symbol)
    url = "https://news.google.com/rss/search?q=" + quote_plus(f'"{stock.search}" stock when:30d') + "&hl=en-IN&gl=IN&ceid=IN:en"
    entries = cached("news", url, 1800, lambda: _parse(url))[:limit]
    docs = []
    for e in entries:
        outlet = (e.get("source") or {}).get("title", "") if isinstance(e.get("source"), dict) else ""
        title = _clean(e.get("title", ""))
        docs.append(
            Document(
                doc_id=make_doc_id("news", e.get("link", ""), title),
                kind="news",
                title=title,
                text=title,  # Google News RSS gives headline only; summary is a link wrapper
                source=outlet or "Google News",
                url=e.get("link", ""),
                published=e.get("published", ""),
                tier=tier_for("", outlet),
                tickers=[stock.symbol],
            )
        )
    return docs


def search_news(query: str, limit: int = 25, days: int = 90) -> list[Document]:
    """Google News search for any company or topic (used for unlisted companies)."""
    url = "https://news.google.com/rss/search?q=" + quote_plus(f'"{query}" when:{days}d') + "&hl=en-IN&gl=IN&ceid=IN:en"
    entries = cached("news", url, 1800, lambda: _parse(url))[:limit]
    docs = []
    for e in entries:
        outlet = (e.get("source") or {}).get("title", "") if isinstance(e.get("source"), dict) else ""
        title = _clean(e.get("title", ""))
        docs.append(
            Document(
                doc_id=make_doc_id("news", e.get("link", ""), title),
                kind="news",
                title=title,
                text=title,
                source=outlet or "Google News",
                url=e.get("link", ""),
                published=e.get("published", ""),
                tier=tier_for("", outlet),
            )
        )
    return docs


def market_news(limit_per_feed: int = 20) -> list[Document]:
    docs = []
    for outlet, url in MARKET_FEEDS.items():
        try:
            entries = cached("news", url, 1800, lambda u=url: _parse(u))[:limit_per_feed]
        except DATA_ERRORS:
            log.info("market feed %s unavailable", outlet, exc_info=True)
            continue
        for e in entries:
            title = _clean(e.get("title", ""))
            summary = _clean(e.get("summary", ""))
            docs.append(
                Document(
                    doc_id=make_doc_id("news", e.get("link", ""), title),
                    kind="news",
                    title=title,
                    text=f"{title}. {summary}".strip(". "),
                    source=outlet,
                    url=e.get("link", ""),
                    published=e.get("published", ""),
                    tier=tier_for(url, outlet),
                )
            )
    return docs
