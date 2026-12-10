"""Fact-Checker agent for a pasted news item: a targeted search for the claim, then a reasoned, cited verdict.

The trust RULE (official filing or 2 established outlets) still decides whether the item may touch a forecast;
the agent's job is to read what was found and explain, in plain words, what the evidence does and doesn't show.
"""

from __future__ import annotations

import logging
import re
from typing import Literal

from pydantic import BaseModel, Field

from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)

STOP = {
    "i",
    "heard",
    "that",
    "the",
    "a",
    "an",
    "is",
    "are",
    "was",
    "were",
    "be",
    "will",
    "people",
    "their",
    "its",
    "it",
    "this",
    "next",
    "year",
    "years",
    "company",
    "ltd",
    "limited",
    "reportedly",
    "said",
    "says",
    "sources",
    "about",
    "of",
    "in",
    "on",
    "for",
    "to",
    "and",
    "with",
    "by",
    "from",
    "as",
    "at",
    "has",
    "have",
    "had",
}


class FactCheckVerdict(BaseModel):
    verdict: Literal["supported", "contradicted", "unverified", "opinion"]
    plausibility: Literal["low", "medium", "high"] = Field(description="How believable the claim is given the evidence")
    reasoning: str = Field(description="2-4 plain sentences explaining the verdict, each factual sentence ending with [n]")
    what_the_evidence_shows: str = Field(description="One sentence: what the found sources DO say about this company/topic, with [n]")
    check_yourself: list[str] = Field(default_factory=list, max_length=3, description="Concrete places to verify")


def _keywords(msg: str, company: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z%-]+", msg) if w.lower() not in STOP and w.lower() not in company.lower()]
    return " ".join(words[:4])


def fact_check(
    msg: str, company: str, symbol: str | None, tier: int, audit: dict, red_flags: list[dict], claims: list[dict]
) -> dict | None:
    """Targeted search + one Claude call. Returns the verdict dict plus the evidence it saw, or None if no LLM."""
    from ..data.news import search_news
    from ..llm import call_structured, llm_available

    query = f"{company} {_keywords(msg, company)}".strip()
    try:
        found = search_news(query, limit=8, days=180)
    except DATA_ERRORS:
        log.info("targeted news search failed for %r", query, exc_info=True)
        found = []
    audit.setdefault("searches", []).append(
        {
            "symbol": symbol or company,
            "source": f'Targeted news search: "{query}" (6 months)',
            "count": len(found),
            "url": f"https://news.google.com/search?q={query.replace(' ', '+')}",
            "established": sum(1 for d in found if d.tier <= 2),
            "latest": max(((d.published or "")[:16] for d in found), default=None),
        }
    )
    if not llm_available():
        return None

    evidence = [
        {"text": f"{d.title}", "source": d.source, "tier": d.tier, "url": d.url, "published": (d.published or "")[:16]} for d in found[:6]
    ]
    evidence += [
        {"text": c["title"], "source": c["source"], "tier": c["tier"], "url": c["url"], "published": c.get("published", "")}
        for c in audit.get("closest", [])[:3]
        if c["url"] not in {e["url"] for e in evidence}
    ]
    lines = (
        "\n".join(f"[{i + 1}] ({e['source']}, tier {e['tier']}, {e['published']}) {e['text']}" for i, e in enumerate(evidence))
        or "(nothing found)"
    )
    flags = "; ".join(f"{f['label']}: '{f['quote']}'" for f in red_flags) or "none"
    nums = (
        "; ".join(f"{c['what']}: message says {c['claimed']}, filed figure {c['actual']} ({c['verdict']})" for c in claims)
        or "no checkable numbers"
    )
    out = call_structured(
        FactCheckVerdict,
        "You are the Fact-Checker on an Indian stock research desk. A user pasted a claim. Judge it ONLY against the "
        "numbered evidence, the number checks and the red flags given. Tier 1 = official, 2 = established outlet, "
        "3 = unverified. Say plainly what is and isn't supported. If no source reports the claim, the verdict is "
        "'unverified'. If a source contradicts it, 'contradicted'. Judgements like 'best stock' are 'opinion'. "
        "Never give buy/sell advice. Cite evidence as [n].",
        f'Claim (declared source tier {tier}): "{msg}"\nCompany: {company}{f" (NSE: {symbol})" if symbol else ""}\n'
        f"Number checks vs filed financials: {nums}\nRed flags in the wording: {flags}\n\nEvidence found:\n{lines}",
        agent="fact_checker",
        max_tokens=500,
    )
    if out is None:
        return None
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", out.reasoning + out.what_the_evidence_shows)})
    return {**out.model_dump(), "evidence": evidence, "cited": [n for n in cited if 0 < n <= len(evidence)]}
