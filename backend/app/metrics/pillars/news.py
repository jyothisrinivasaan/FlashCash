"""News and attention pillar: what is being said, by whom, and how credibly?"""

from __future__ import annotations

import logging

from ...data.news import company_news
from ...data.universe import Stock
from ...errors import DATA_ERRORS
from ...guard.verify import HYPE
from ...ml.sentiment import aggregate
from ..common import AddMetric, fmt_pct

log = logging.getLogger(__name__)


def news_metrics(add: AddMetric, stock: Stock, sym: str) -> None:
    """Pillar 8: what is being said (news volume, tone, hype, source quality)?"""
    try:
        news = company_news(sym, limit=25)
        agg = aggregate(
            [
                {
                    "text": d.title,
                    "published": d.published,
                    "doc_id": d.doc_id,
                    "title": d.title,
                    "source": d.source,
                    "url": d.url,
                    "tier": d.tier,
                }
                for d in news
            ]
        )
        add(
            id="news_sentiment",
            pillar="news",
            name=f"News sentiment ({agg['model']}, recency-weighted)",
            value=agg["score"],
            display=f"{agg['score']:+.2f} · {agg.get('positive', 0)}↑ {agg.get('neutral', 0)}→ {agg.get('negative', 0)}↓",
            better="higher",
            why="The tone of the last 30 days of headlines, newer news counting more. Each headline links to its source.",
            research="Media tone predicts returns (Tetlock 2007); FinBERT (Araci 2019)",
            source="Google News RSS (30 days)",
            source_url=f"https://news.google.com/search?q={stock.search.replace(' ', '+')}",
            series=[{"x": i["title"][:90], "y": i["score"], "url": i["url"], "source": i["source"]} for i in agg["items"][:15]],
            flag="good" if agg["score"] > 0.15 else "bad" if agg["score"] < -0.15 else None,
        )
        add(
            id="news_volume",
            pillar="news",
            name="News volume (30 days)",
            value=float(len(news)),
            display=f"{len(news)} headlines",
            why="Sudden bursts of attention are often followed by reversals.",
            research="Attention-grabbing stocks (Barber & Odean 2008); attention (Da, Engelberg & Gao 2011)",
            source="Google News RSS",
            source_url=f"https://news.google.com/search?q={stock.search.replace(' ', '+')}",
        )
        hype = [d for d in news if HYPE.search(d.title)]
        v = len(hype) / len(news) if news else 0.0
        add(
            id="hype_share",
            pillar="news",
            name="Hype-language share of headlines",
            value=v,
            display=fmt_pct(v, 0),
            better="lower",
            why="'Multibagger', 'sure-shot', 'target in 5 days': hype language is a classic pump signal.",
            research="Pump-and-dump patterns; SEBI actions against tip channels",
            source="computed from Google News RSS",
            source_url="",
            flag="bad" if v > 0.2 else None,
        )
        major = sum(1 for d in news if d.tier <= 2)
        v = major / len(news) if news else 0.0
        add(
            id="source_quality",
            pillar="news",
            name="Share of news from established outlets",
            value=v,
            display=fmt_pct(v, 0),
            better="higher",
            why="Official and established sources are more reliable than unknown blogs.",
            research="Source-credibility rule (desk policy)",
            source="computed from Google News RSS",
            source_url="",
        )
    except DATA_ERRORS as e:
        log.warning("news metrics for %s unavailable: %r", sym, e)
