"""Rumour check: a pasted news item about a company that is NOT on NSE (or names no listed company).

There is no stock to re-run, so the desk answers the question that matters: should anyone trust this?
  1. Listing proof for each named company (NSE's official equity list)
  2. Red flags in the wording itself (classic pump-and-dump patterns), each explained
  3. Corroboration: does any official filing or established outlet report it?
  4. A verdict, and the item is recorded in the feed as quarantined (it touches no forecast)
"""

from __future__ import annotations

import logging
import re

from ..data.documents import TIER_MAJOR, TIER_OFFICIAL
from ..data.listing import EQUITY_LIST_URL, equities
from ..errors import DATA_ERRORS
from ..graph import runtime
from ..guard.injection import scan

log = logging.getLogger(__name__)


RED_FLAGS = [
    (
        r"\b(reportedly|sources (say|said|suggest)|speculation|rumou?red?|it is (said|believed)|unconfirmed|allegedly)\b",
        "Unnamed sources",
        "No one on record says it. Real deals are announced by the company to the exchange.",
    ),
    (
        r"\b(confidential|secret|insider|behind closed doors|hush|exclusive tip)\b",
        "Secrecy",
        "If it were confidential you wouldn't be reading it in a forward. 'Secret' information is a classic hook.",
    ),
    (
        r"\b(\d+\s*x|ten|five|three|two)?fold\b|\b\d+x\b|\b(multibagger|double|triple|skyrocket|to the moon|guaranteed)\b",
        "Extraordinary promise",
        "Claims of 2×–10× growth are designed to create greed. Nobody can promise that.",
    ),
    (
        r"\b(expected soon|any day now|before (the )?announcement|last chance|hurry|don'?t miss|buy now|before monday)\b",
        "Urgency",
        "Pressure to act fast is how pumps work: early buyers sell to late ones.",
    ),
    (
        r"\b(little.known|small.?cap|penny|hidden gem|under the radar|unknown company)\b",
        "Obscure target",
        "Small, little-known companies are easiest to manipulate because few people check them.",
    ),
    (
        r"\b(could|might|may)\s+(potentially|possibly)?\s*(increase|rise|grow|double|jump|soar)",
        "Hedged prediction",
        "'Could potentially' is a forecast dressed up as news.",
    ),
    (
        r"\b(major|big|leading|top)\s+(american|us|global|foreign)\s+(tech|technology)?\s*(giant|company|firm)\b",
        "Unnamed big partner",
        "A real partnership names the partner. 'A major American giant' cannot be checked.",
    ),
]


def red_flags(text: str) -> list[dict]:
    out = []
    for pattern, label, why in RED_FLAGS:
        m = re.search(pattern, text, re.I)
        if m:
            out.append({"label": label, "quote": m.group(0), "why": why})
    return out


def _corroboration(name: str) -> dict:
    from ..data.news import search_news

    try:
        news = search_news(name, limit=20)
    except DATA_ERRORS:
        log.info("corroboration search failed for %r", name, exc_info=True)
        news = []
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) > 2]
    relevant = [d for d in news if words and sum(w in d.title.lower() for w in words) >= max(1, len(words) - 1)]
    strong = [d for d in relevant if d.tier in (TIER_OFFICIAL, TIER_MAJOR)]
    return {
        "query": name,
        "found": len(relevant),
        "established": len(strong),
        "items": [
            {"title": d.title, "source": d.source, "url": d.url, "tier": d.tier, "published": d.published[:16]} for d in relevant[:4]
        ],
    }


def rumour_check(msg: str, companies: list[str], provenance: str | None) -> dict:
    inj = scan(msg)
    flags = red_flags(msg)
    n_eq = len(equities())
    checks = []
    for name in companies[:3]:
        checks.append(
            {"company": name, "listed": False, "checked": n_eq, "list_url": EQUITY_LIST_URL, "corroboration": _corroboration(name)}
        )
    corroborated = any(c["corroboration"]["established"] >= 2 for c in checks) or provenance == "official"
    blocked = inj.flagged
    verdict = "blocked" if blocked else "corroborated" if corroborated else "unverified"
    risk = "very_high" if (len(flags) >= 3 or blocked) else "high" if flags else "medium"

    title = re.split(r"(?<=[.!?])\s", msg, maxsplit=1)[0][:200]
    d = runtime.add_feed_item(
        title,
        msg,
        source={
            "official": "Official source (operator-declared)",
            "major_outlet": "News outlet",
            "social": "Social media / forward",
            "unknown": "Unknown source",
        }.get(provenance or "unknown", "Chat"),
        tickers=[],
        provenance=provenance or "unknown",
    )
    d.status = "blocked" if blocked else "accepted" if corroborated else "quarantined"
    d.flags = (d.flags or []) + [f"red-flag:{f['label']}" for f in flags] + (inj.reasons if blocked else [])

    names = ", ".join(c["company"] for c in checks) or "this company"
    articles = sum(c["corroboration"]["found"] for c in checks)
    established = sum(c["corroboration"]["established"] for c in checks)
    facts = [
        {"value": "0" if provenance != "official" else "1", "label": "official filings"},
        {"value": str(articles), "label": "news articles found"},
        {"value": str(established), "label": "from established outlets"},
        {"value": str(len(flags)), "label": "red flags in the wording"},
        {"value": "No", "label": "listed on NSE"},
    ]
    bottom_line = {
        "unverified": "Treat this as a rumour, not news. Don't buy, sell or forward anything based on it.",
        "blocked": "This message tried to manipulate the AI. It was rejected and influences nothing.",
        "corroborated": f"Credible sources confirm it, but {names} isn't listed, so there is nothing to buy on the exchange.",
    }[verdict]
    if verdict == "unverified":
        summary = (
            f"{names} is not listed on NSE, no official filing or established outlet confirms this, and the wording has "
            f"{len(flags)} classic pump-and-dump red flag{'s' if len(flags) != 1 else ''}. The desk keeps it out of every forecast."
        )
    elif verdict == "blocked":
        summary = "This text contains hidden instructions aimed at the AI. It was rejected before any agent read it."
    else:
        summary = f"Established sources do report this about {names}. It's recorded as evidence, but {names} isn't listed, so there's no stock to forecast."
    return {
        "type": "rumour",
        "doc_id": d.doc_id,
        "title": title,
        "provenance": provenance or "unknown",
        "tier": d.tier,
        "verdict": verdict,
        "risk": risk,
        "red_flags": flags,
        "checks": checks,
        "summary": summary,
        "bottom_line": bottom_line,
        "facts": facts,
        "injection": {"flagged": blocked, "reasons": inj.reasons},
        "advice": [
            "Check the company's own filings on NSE/BSE before believing any deal.",
            "Ask: who exactly said this, and where is it officially announced?",
            "Never buy because a message says 'soon' or 'before the announcement'.",
        ],
        "text": "Rumour check: I verified this before letting it anywhere near a forecast.",
    }
