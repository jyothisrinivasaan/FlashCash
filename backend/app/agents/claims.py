"""Fact-check the numbers in a pasted news item against the company's filed financials.

"TATA reported a 42% jump in net profit and zero debt" -> compare 42% with the latest-quarter profit growth
and "zero debt" with the debt-to-equity ratio from the metric engine (sourced data), claim by claim.
"""

from __future__ import annotations

import logging
import re

from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)

PCT = r"(\d+(?:\.\d+)?)\s*(?:%|per\s*cent|percent)"
CLAIMS = [
    (
        "profit",
        rf"{PCT}[^.]{{0,45}}?\b(net profit|profit|pat|earnings|net income)\b|\b(net profit|profit|pat|earnings|net income)\b[^.]{{0,45}}?{PCT}",
        "eps_yoy_q",
        "Profit growth, latest quarter vs a year ago",
    ),
    (
        "revenue",
        rf"{PCT}[^.]{{0,45}}?\b(revenue|sales|topline|turnover)\b|\b(revenue|sales|topline|turnover)\b[^.]{{0,45}}?{PCT}",
        "rev_yoy_q",
        "Revenue growth, latest quarter vs a year ago",
    ),
    ("roe", rf"{PCT}[^.]{{0,25}}?\b(roe|return on equity)\b|\b(roe|return on equity)\b[^.]{{0,25}}?{PCT}", "roe", "Return on equity"),
]
DEBT_FREE = re.compile(r"\b(zero debt|debt[- ]free|no debt|without any debt)\b", re.I)
OPINION = re.compile(
    r"\b((?:the\s+)?(?:strongest|best|safest|greatest)\s+(?:compounder|stock|company|bet|pick)(?:\s+in\s+the\s+(?:index|market|sector))?"
    r"|biggest winner|top pick|must[- ]buy|undervalued gem|compounder of the decade|strongest|best|safest)\b",
    re.I,
)


def _first_number(m: re.Match) -> float | None:
    for g in m.groups():
        if g and re.fullmatch(r"\d+(?:\.\d+)?", g):
            return float(g)
    return None


def check_claims(msg: str, symbol: str) -> list[dict]:
    from ..metrics.engine import compute_cached

    try:
        metrics = {m["id"]: m for m in compute_cached(symbol)["metrics"]}
    except DATA_ERRORS:
        log.info("metrics unavailable for %s; claims left unchecked", symbol, exc_info=True)
        return []
    out = []
    for _kind, pattern, metric_id, label in CLAIMS:
        m = re.search(pattern, msg, re.I)
        if not m:
            continue
        claimed = _first_number(m)
        met = metrics.get(metric_id)
        if claimed is None:
            continue
        if not met or met.get("value") is None:
            out.append(
                {
                    "claim": m.group(0).strip(),
                    "what": label,
                    "claimed": f"{claimed:g}%",
                    "actual": "not available",
                    "verdict": "unknown",
                    "source": None,
                    "url": None,
                }
            )
            continue
        actual = float(met["value"]) * 100
        close = abs(claimed - actual) <= max(2.0, 0.15 * abs(actual))
        out.append(
            {
                "claim": m.group(0).strip(),
                "what": label,
                "claimed": f"{claimed:g}%",
                "actual": f"{actual:.1f}%",
                "verdict": "matches" if close else "does_not_match",
                "source": met["source"],
                "url": met["source_url"],
                "as_of": met.get("as_of", ""),
            }
        )
    if DEBT_FREE.search(msg):
        met = metrics.get("debt_equity")
        if met and met.get("value") is not None:
            v = float(met["value"])
            out.append(
                {
                    "claim": DEBT_FREE.search(msg).group(0),
                    "what": "Debt-to-equity (0 means no debt)",
                    "claimed": "0 (no debt)",
                    "actual": f"{v:.2f}",
                    "verdict": "matches" if v < 0.05 else "does_not_match",
                    "source": met["source"],
                    "url": met["source_url"],
                    "as_of": met.get("as_of", ""),
                }
            )
    op = OPINION.search(msg)
    if op:
        out.append(
            {
                "claim": op.group(0),
                "what": "Opinion, not a fact",
                "claimed": op.group(0),
                "actual": "can't be verified",
                "verdict": "opinion",
                "source": None,
                "url": None,
            }
        )
    return out
