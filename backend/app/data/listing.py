"""Resolve any company name to an NSE-listed equity, using NSE's official master list (EQUITY_L.csv).

If a company is not in the list, it is not listed on NSE: that fact itself is evidence (tier 1).
"""

from __future__ import annotations

import csv
import io
import re

import requests
from rapidfuzz import fuzz, process

from ..config import USER_AGENT
from .cache import cached

EQUITY_LIST_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"

# Popular brand names that differ from the listed company name.
BRANDS = {
    "zomato": "ETERNAL",
    "blinkit": "ETERNAL",
    "paytm": "PAYTM",
    "nykaa": "NYKAA",
    "policybazaar": "POLICYBZR",
    "jio": "RELIANCE",
    "dmart": "DMART",
    "airtel": "BHARTIARTL",
    "lic": "LICI",
    "irctc": "IRCTC",
    "hal": "HAL",
    "bel": "BEL",
    "ola electric": "OLAELEC",
    "swiggy": "SWIGGY",
    "tata motors": "TMPV",
    "indigo": "INDIGO",
    "zee": "ZEEL",
    "vodafone": "IDEA",
    "vi ": "IDEA",
    "hdfc life": "HDFCLIFE",
    "sbi life": "SBILIFE",
}
STOP = {
    "is",
    "it",
    "a",
    "an",
    "the",
    "right",
    "good",
    "time",
    "to",
    "invest",
    "in",
    "into",
    "buy",
    "sell",
    "should",
    "i",
    "me",
    "my",
    "about",
    "for",
    "of",
    "on",
    "what",
    "how",
    "why",
    "now",
    "today",
    "stock",
    "stocks",
    "share",
    "shares",
    "company",
    "forecast",
    "analyse",
    "analyze",
    "research",
    "tell",
    "price",
    "outlook",
    "worth",
    "news",
    "latest",
    "any",
    "can",
    "you",
    "please",
    "give",
    "view",
    "think",
    "will",
    "go",
    "up",
    "down",
    "this",
    "that",
    "do",
    "does",
}


def equities() -> list[dict]:
    def fetch() -> list[dict]:
        r = requests.get(EQUITY_LIST_URL, headers={"User-Agent": USER_AGENT}, timeout=30)
        r.raise_for_status()
        rows = list(csv.DictReader(io.StringIO(r.text)))
        return [
            {
                "symbol": x["SYMBOL"].strip(),
                "name": x["NAME OF COMPANY"].strip(),
                "series": x.get(" SERIES", "").strip(),
                "listed": x.get(" DATE OF LISTING", "").strip(),
                "isin": x.get(" ISIN NUMBER", "").strip(),
            }
            for x in rows
        ]

    return cached("nse_equity_list", "all", 86400, fetch)


def _norm(s: str) -> str:
    s = re.sub(r"\b(limited|ltd|india|industries|corporation|company|the)\b", " ", s.lower())
    return re.sub(r"[^a-z0-9& ]", " ", re.sub(r"\s+", " ", s)).strip()


def candidate_phrase(message: str) -> str:
    """The company-ish part of a message: words left after removing question/intent words."""
    words = [w for w in re.findall(r"[A-Za-z0-9&.'-]+", message) if w.lower().strip(".'") not in STOP]
    return " ".join(words).strip()


def resolve(message: str) -> dict | None:
    rows = equities()
    low = " " + message.lower() + " "
    for brand, sym in BRANDS.items():
        if re.search(rf"(?<![a-z]){re.escape(brand.strip())}(?![a-z])", low):
            hit = next((r for r in rows if r["symbol"] == sym), None)
            if hit:
                return {**hit, "match": f"brand '{brand.strip()}'"}
    phrase = candidate_phrase(message)
    if not phrase:
        return None
    by_sym = {r["symbol"].lower(): r for r in rows}
    for w in phrase.split():
        if w.lower() in by_sym and len(w) >= 3:
            return {**by_sym[w.lower()], "match": "symbol"}
    names = {i: _norm(r["name"]) for i, r in enumerate(rows)}
    m = process.extractOne(_norm(phrase), names, scorer=fuzz.token_set_ratio)
    if m and m[1] >= 90 and len(_norm(phrase)) >= 3:
        return {**rows[m[2]], "match": f"name ({m[1]:.0f}%)"}
    return None
