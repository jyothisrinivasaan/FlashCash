"""Document model shared by every data source.

Every piece of evidence gets a stable doc_id and a source tier so agents can
cite it and the Fact-Checker can weigh it.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

# Tier 1 = official (exchange, regulator, central bank)
# Tier 2 = established news outlet
# Tier 3 = unknown / social / user-submitted until verified
TIER_OFFICIAL, TIER_MAJOR, TIER_UNVERIFIED = 1, 2, 3

MAJOR_OUTLETS = (
    "economictimes",
    "moneycontrol",
    "livemint",
    "business-standard",
    "reuters",
    "bloomberg",
    "thehindubusinessline",
    "financialexpress",
    "cnbctv18",
    "ndtvprofit",
    "hindustantimes",
    "timesofindia",
    "businesstoday",
)
OFFICIAL_DOMAINS = ("nseindia.com", "bseindia.com", "rbi.org.in", "sebi.gov.in")


def tier_for(url: str, source: str = "") -> int:
    u = (url or "").lower() + " " + (source or "").lower()
    if any(d in u for d in OFFICIAL_DOMAINS):
        return TIER_OFFICIAL
    if any(o in u.replace(" ", "") for o in MAJOR_OUTLETS):
        return TIER_MAJOR
    return TIER_UNVERIFIED


def make_doc_id(*parts: str) -> str:
    h = hashlib.sha1("|".join(p or "" for p in parts).encode("utf-8"), usedforsecurity=False).hexdigest()
    return h[:10]


@dataclass
class Document:
    doc_id: str
    kind: str  # filing | news | macro | price | feed
    title: str
    text: str
    source: str  # e.g. "NSE", "Economic Times", "Judge feed"
    url: str = ""
    published: str = ""  # ISO timestamp
    tier: int = TIER_UNVERIFIED
    tickers: list[str] = field(default_factory=list)
    status: str = "pending"  # pending | accepted | quarantined | blocked
    flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
