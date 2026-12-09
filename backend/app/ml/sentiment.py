"""Financial news sentiment: FinBERT (ProsusAI/finbert) with a lexicon fallback.

Score in [-1, 1]. Aggregated with exponential recency decay (half-life 7 days).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

log = logging.getLogger(__name__)

POS = {
    "beat",
    "beats",
    "record",
    "growth",
    "surge",
    "surges",
    "jump",
    "jumps",
    "rise",
    "rises",
    "rally",
    "gain",
    "gains",
    "profit",
    "upgrade",
    "upgraded",
    "strong",
    "robust",
    "expansion",
    "wins",
    "win",
    "order",
    "orders",
    "bullish",
    "outperform",
    "raises",
    "raised",
    "approval",
    "approved",
    "dividend",
    "buyback",
    "recovery",
    "soars",
    "soar",
    "high",
    "highs",
}
NEG = {
    "miss",
    "misses",
    "fall",
    "falls",
    "drop",
    "drops",
    "plunge",
    "plunges",
    "decline",
    "declines",
    "loss",
    "losses",
    "downgrade",
    "downgraded",
    "weak",
    "fraud",
    "probe",
    "penalty",
    "ban",
    "default",
    "lawsuit",
    "slump",
    "slumps",
    "bearish",
    "cut",
    "cuts",
    "resigns",
    "resignation",
    "raid",
    "concern",
    "concerns",
    "risk",
    "crash",
    "slowdown",
    "lower",
    "low",
    "lows",
}

_pipe = None
_failed = False


def _finbert() -> Callable[..., list] | None:
    global _pipe, _failed
    if _pipe is None and not _failed:
        try:
            from transformers import pipeline

            _pipe = pipeline("text-classification", model="ProsusAI/finbert", truncation=True, max_length=256)
        except Exception as e:
            log.debug("_finbert: degraded gracefully", exc_info=True)
            log.info(f"[sentiment] FinBERT unavailable ({type(e).__name__}); using lexicon")
            _failed = True
    return _pipe


def _lexicon(text: str) -> float:
    words = re.findall(r"[a-z]+", text.lower())
    p = sum(w in POS for w in words)
    n = sum(w in NEG for w in words)
    return 0.0 if p + n == 0 else (p - n) / (p + n)


def score_texts(texts: list[str]) -> tuple[list[float], str]:
    pipe = _finbert()
    if pipe is not None:
        try:
            outs = pipe(texts, batch_size=16)
            m = {"positive": 1.0, "negative": -1.0, "neutral": 0.0}
            return [m.get(o["label"].lower(), 0.0) * o["score"] for o in outs], "FinBERT"
        except Exception:
            log.debug("score_texts: degraded gracefully", exc_info=True)
    return [_lexicon(t) for t in texts], "lexicon"


def _age_days(published: str) -> float:
    if not published:
        return 7.0
    try:
        dt = parsedate_to_datetime(published)
    except Exception:
        log.debug("_age_days: degraded gracefully", exc_info=True)
        try:
            dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        except Exception:
            log.debug("_age_days: degraded gracefully", exc_info=True)
            return 7.0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return max(0.0, (datetime.now(UTC) - dt).total_seconds() / 86400)


def aggregate(items: list[dict], half_life_days: float = 7.0) -> dict:
    """items: [{'text', 'published', 'doc_id'}] -> decayed mean sentiment + per-item scores."""
    if not items:
        return {
            "score": 0.0,
            "n": 0,
            "model": "none",
            "items": [],
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "half_life_days": half_life_days,
        }
    scores, model = score_texts([i["text"][:500] for i in items])
    w = [0.5 ** (_age_days(i.get("published", "")) / half_life_days) for i in items]
    total = sum(w) or 1.0
    agg = sum(s * wi for s, wi in zip(scores, w, strict=False)) / total
    per = [
        {
            "doc_id": i.get("doc_id"),
            "title": i.get("title") or i["text"][:140],
            "source": i.get("source", ""),
            "url": i.get("url", ""),
            "tier": i.get("tier"),
            "published": i.get("published", ""),
            "score": round(s, 3),
            "weight": round(wi, 3),
            "label": "positive" if s > 0.15 else "negative" if s < -0.15 else "neutral",
        }
        for i, s, wi in zip(items, scores, w, strict=False)
    ]
    per.sort(key=lambda x: x["weight"], reverse=True)
    pos = sum(1 for p in per if p["label"] == "positive")
    neg = sum(1 for p in per if p["label"] == "negative")
    return {
        "score": round(agg, 3),
        "n": len(items),
        "model": model,
        "items": per,
        "positive": pos,
        "negative": neg,
        "neutral": len(per) - pos - neg,
        "half_life_days": half_life_days,
    }
