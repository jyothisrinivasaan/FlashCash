"""Curated demo universe: NIFTY stocks chosen so shocks hit sectors differently.

Rate-sensitive (banks, NBFC, realty, auto), defensive (FMCG, pharma),
global (IT), commodity (energy, metals) and telecom.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass

from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Stock:
    symbol: str  # NSE symbol
    name: str
    sector: str
    search: str  # news search phrase

    @property
    def yf(self) -> str:
        return f"{self.symbol}.NS"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["yf"] = self.yf
        return d


UNIVERSE: list[Stock] = [
    Stock("HDFCBANK", "HDFC Bank", "Banking", "HDFC Bank"),
    Stock("ICICIBANK", "ICICI Bank", "Banking", "ICICI Bank"),
    Stock("SBIN", "State Bank of India", "Banking", "State Bank of India SBI"),
    Stock("KOTAKBANK", "Kotak Mahindra Bank", "Banking", "Kotak Mahindra Bank"),
    Stock("BAJFINANCE", "Bajaj Finance", "NBFC", "Bajaj Finance"),
    Stock("TCS", "Tata Consultancy Services", "IT", "TCS Tata Consultancy"),
    Stock("INFY", "Infosys", "IT", "Infosys"),
    Stock("HCLTECH", "HCL Technologies", "IT", "HCL Technologies"),
    Stock("HINDUNILVR", "Hindustan Unilever", "FMCG", "Hindustan Unilever HUL"),
    Stock("ITC", "ITC", "FMCG", "ITC Limited"),
    Stock("NESTLEIND", "Nestle India", "FMCG", "Nestle India"),
    Stock("SUNPHARMA", "Sun Pharmaceutical", "Pharma", "Sun Pharma"),
    Stock("DRREDDY", "Dr. Reddy's Laboratories", "Pharma", "Dr Reddy's Laboratories"),
    Stock("RELIANCE", "Reliance Industries", "Energy", "Reliance Industries"),
    Stock("ONGC", "Oil & Natural Gas Corp", "Energy", "ONGC"),
    Stock("MARUTI", "Maruti Suzuki", "Auto", "Maruti Suzuki"),
    Stock("M&M", "Mahindra & Mahindra", "Auto", "Mahindra and Mahindra"),
    Stock("TATASTEEL", "Tata Steel", "Metals", "Tata Steel"),
    Stock("BHARTIARTL", "Bharti Airtel", "Telecom", "Bharti Airtel"),
    Stock("DLF", "DLF", "Realty", "DLF real estate"),
]
# The fixed research universe (ensure() later appends other listed companies to UNIVERSE).
CORE_SYMBOLS: frozenset[str] = frozenset(s.symbol for s in UNIVERSE)

BENCHMARK = "^NSEI"  # NIFTY 50

BY_SYMBOL = {s.symbol: s for s in UNIVERSE}
SECTORS = sorted({s.sector for s in UNIVERSE})
DYNAMIC: dict[str, Stock] = {}  # any other NSE-listed stock researched on demand


def register(symbol: str, name: str, sector: str = "Other") -> Stock:
    s = Stock(symbol.upper(), name, sector, name)
    DYNAMIC[s.symbol] = s
    return s


def get_stock(symbol: str) -> Stock:
    sym = symbol.upper()
    if sym in BY_SYMBOL:
        return BY_SYMBOL[sym]
    if sym in DYNAMIC:
        return DYNAMIC[sym]
    raise KeyError(f"{symbol} is not a stock the desk has resolved yet")


def ensure(symbol: str) -> Stock:
    """Get or register any NSE-listed symbol (validated against NSE's official equity list)."""
    try:
        return get_stock(symbol)
    except KeyError:
        from .listing import equities

        try:
            rows = equities()
        except DATA_ERRORS as e:
            # the official list is the only proof a symbol is listed; without it, do not guess
            raise KeyError(f"{symbol} could not be checked against NSE's official list right now; try again shortly") from e
        row = next((r for r in rows if r["symbol"] == symbol.upper()), None)
        if not row:
            raise
        sector = "Other"
        try:
            import yfinance as yf

            sector = (yf.Ticker(f"{row['symbol']}.NS").info or {}).get("sector") or "Other"
        except DATA_ERRORS:
            log.info("sector lookup failed for %s; using Other", row["symbol"], exc_info=True)
        return register(row["symbol"], row["name"].replace(" Limited", ""), sector)
