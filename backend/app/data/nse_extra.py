"""NSE official data for smart-money, safety and governance pillars (tier 1, cached)."""

from __future__ import annotations

import logging
from typing import Any

from rapidfuzz import fuzz

from .cache import cached
from .official import _nse, quote
from .universe import get_stock

log = logging.getLogger(__name__)

BASE = "https://www.nseindia.com"
HOUR, DAY = 3600, 86400


def _get(path: str) -> Any:  # noqa: ANN401 - raw NSE JSON payload
    r = _nse().get(BASE + path, timeout=25)
    r.raise_for_status()
    return r.json()


def _f(x: object, default: float | None = None) -> float | None:
    try:
        return float(str(x).replace(",", "").strip())
    except Exception:
        log.debug("_f: degraded gracefully", exc_info=True)
        return default


def nse_url(kind: str, symbol: str) -> str:
    """Human-facing page where a judge can verify the data."""
    s = quote(symbol)
    return {
        "shareholding": f"https://www.nseindia.com/companies-listing/corporate-filings-shareholding-pattern?symbol={s}",
        "pit": f"https://www.nseindia.com/companies-listing/corporate-filings-insider-trading?symbol={s}",
        "pledge": f"https://www.nseindia.com/companies-listing/corporate-filings-pledged-data?symbol={s}",
        "sast": f"https://www.nseindia.com/companies-listing/corporate-filings-regulation-29?symbol={s}",
        "actions": f"https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol={s}",
        "board": f"https://www.nseindia.com/companies-listing/corporate-filings-board-meetings?symbol={s}",
        "results": f"https://www.nseindia.com/companies-listing/corporate-filings-financial-results?symbol={s}",
        "ratings": "https://www.nseindia.com/companies-listing/debt-centralised-database/crd",
        "deals": "https://www.nseindia.com/market-data/large-deals",
        "fiidii": "https://www.nseindia.com/reports/fii-dii",
        "asm": "https://www.nseindia.com/reports/asm",
    }.get(kind, "https://www.nseindia.com")


def shareholding(symbol: str) -> list[dict]:
    """Quarterly promoter / public split, newest first."""
    sym = get_stock(symbol).symbol

    def fetch() -> list[dict]:
        rows = _get(f"/api/corporate-share-holdings-master?index=equities&symbol={quote(sym)}")
        return [
            {
                "date": r.get("date"),
                "promoter": _f(r.get("pr_and_prgrp")),
                "public": _f(r.get("public_val")),
                "employee_trusts": _f(r.get("employeeTrusts"), 0.0),
                "broadcast": r.get("broadcastDate"),
            }
            for r in rows
        ]

    return cached("nse_shp", sym, DAY, fetch)


def insider_trades(symbol: str) -> list[dict]:
    sym = get_stock(symbol).symbol

    def fetch() -> list[dict]:
        d = _get(f"/api/corporates-pit?index=equities&symbol={quote(sym)}")
        out = []
        for r in d.get("data", []):
            out.append(
                {
                    "name": r.get("acqName"),
                    "category": r.get("personCategory"),
                    "type": r.get("tdpTransactionType"),
                    "mode": r.get("acqMode"),
                    "shares": _f(r.get("secAcq"), 0),
                    "value_inr": _f(r.get("secVal"), 0),
                    "date": r.get("acqfromDt") or r.get("date"),
                    "filed": r.get("date"),
                    "xbrl": r.get("xbrl"),
                }
            )
        return out

    return cached("nse_pit", sym, 6 * HOUR, fetch)


def pledge(symbol: str) -> dict:
    sym = get_stock(symbol).symbol

    def fetch() -> list[dict]:
        d = _get(f"/api/corporate-pledgedata?index=equities&symbol={quote(sym)}")
        rows = d.get("data", [])
        if not rows:
            return {}
        r = rows[0]
        return {
            "as_of": r.get("shp"),
            "promoter_holding_pct": _f(r.get("percPromoterHolding")),
            "pledged_pct_of_promoter": _f(r.get("percPromoterShares"), 0.0),
            "pledged_pct_of_total": _f(r.get("percTotShares"), 0.0),
            "encumbered_pct": _f(r.get("percSharesPledged"), 0.0),
        }

    return cached("nse_pledge", sym, DAY, fetch)


def sast(symbol: str) -> list[dict]:
    """Regulation 29 disclosures: an investor crossing 5% or changing a 5%+ stake by 2%."""
    sym = get_stock(symbol).symbol

    def fetch() -> list[dict]:
        d = _get(f"/api/corporate-sast-reg29?index=equities&symbol={quote(sym)}")
        return [
            {
                "acquirer": r.get("acquirerName"),
                "type": r.get("acqSaleType"),
                "promoter": r.get("promoterType") == "Y",
                "shares": _f(r.get("noOfShareAcq") or r.get("noOfShareSale"), 0),
                "stake_after_pct": _f(r.get("totAftShare")),
                "change_pct": _f(r.get("totAcqShare") or r.get("totSaleShare")),
                "date": r.get("timestamp"),
                "attachment": r.get("attachement"),
            }
            for r in d.get("data", [])
        ]

    return cached("nse_sast", sym, DAY, fetch)


def corporate_actions(symbol: str) -> list[dict]:
    sym = get_stock(symbol).symbol

    def fetch() -> list[dict]:
        rows = _get(f"/api/corporates-corporateActions?index=equities&symbol={quote(sym)}")
        return [{"subject": r.get("subject"), "ex_date": r.get("exDate"), "record_date": r.get("recDate")} for r in rows]

    return cached("nse_ca", sym, DAY, fetch)


def board_meetings(symbol: str) -> list[dict]:
    sym = get_stock(symbol).symbol

    def fetch() -> list[dict]:
        rows = _get(f"/api/corporate-board-meetings?index=equities&symbol={quote(sym)}")
        return [
            {
                "date": r.get("bm_date"),
                "purpose": r.get("bm_purpose"),
                "desc": r.get("bm_desc"),
                "link": r.get("ixbrl") or r.get("attachment"),
            }
            for r in rows
        ]

    return cached("nse_bm", sym, DAY, fetch)


def results_filings(symbol: str) -> list[dict]:
    sym = get_stock(symbol).symbol

    def fetch() -> list[dict]:
        rows = _get(f"/api/corporates-financial-results?index=equities&symbol={quote(sym)}&period=Quarterly")
        return [
            {
                "from": r.get("fromDate"),
                "to": r.get("toDate"),
                "audited": r.get("audited"),
                "consolidated": r.get("consolidated"),
                "filed": r.get("filingDate"),
                "xbrl": r.get("xbrl"),
            }
            for r in rows
        ]

    return cached("nse_res", sym, DAY, fetch)


def credit_ratings(symbol: str) -> list[dict]:
    """The endpoint ignores the symbol filter, so match by company name."""
    stock = get_stock(symbol)

    def fetch_all() -> Any:  # noqa: ANN401 - raw NSE JSON payload
        return _get(f"/api/corporate-credit-rating?index=equities&symbol={quote(stock.symbol)}")

    rows = cached("nse_cr_all", "all", DAY, fetch_all)
    out = []
    for r in rows:
        name = r.get("CompanyName") or ""
        if fuzz.token_set_ratio(name.lower(), stock.name.lower()) >= 90:
            out.append(
                {
                    "agency": r.get("NameOfCRAgency"),
                    "rating": r.get("CreditRating"),
                    "action": r.get("RatingAction"),
                    "outlook": r.get("Outlook"),
                    "date": r.get("DateofCR"),
                    "earlier": r.get("CreditRatingEarlier"),
                }
            )
    return out


def large_deals() -> dict:
    def fetch() -> list[dict]:
        d = _get("/api/snapshot-capital-market-largedeal")

        def conv(rows: list[dict] | None) -> list[dict]:
            return [
                {
                    "symbol": r.get("symbol"),
                    "name": r.get("name"),
                    "client": r.get("clientName"),
                    "side": r.get("buySell"),
                    "qty": _f(r.get("qty"), 0),
                    "price": _f(r.get("watp")),
                    "date": r.get("date"),
                }
                for r in (rows or [])
            ]

        return {"as_on": d.get("as_on_date"), "bulk": conv(d.get("BULK_DEALS_DATA")), "block": conv(d.get("BLOCK_DEALS_DATA"))}

    return cached("nse_deals", "today", 2 * HOUR, fetch)


def fii_dii() -> list[dict]:
    def fetch() -> list[dict]:
        return [
            {
                "category": r.get("category"),
                "date": r.get("date"),
                "buy_cr": _f(r.get("buyValue")),
                "sell_cr": _f(r.get("sellValue")),
                "net_cr": _f(r.get("netValue")),
            }
            for r in _get("/api/fiidiiTradeReact")
        ]

    return cached("nse_fiidii", "today", 2 * HOUR, fetch)


def indices() -> dict:
    def fetch() -> list[dict]:
        d = _get("/api/allIndices")
        keep = {}
        for x in d.get("data", []):
            if x.get("index") in (
                "NIFTY 50",
                "INDIA VIX",
                "NIFTY BANK",
                "NIFTY IT",
                "NIFTY FMCG",
                "NIFTY PHARMA",
                "NIFTY AUTO",
                "NIFTY METAL",
                "NIFTY REALTY",
                "NIFTY ENERGY",
                "NIFTY FINANCIAL SERVICES",
            ):
                keep[x["index"]] = {
                    "last": x.get("last"),
                    "pct_change": x.get("percentChange"),
                    "pe": _f(x.get("pe")),
                    "pb": _f(x.get("pb")),
                    "dy": _f(x.get("dy")),
                    "advances": _f(x.get("advances")),
                    "declines": _f(x.get("declines")),
                    "chg_30d": x.get("perChange30d"),
                    "chg_365d": x.get("perChange365d"),
                    "year_high": x.get("yearHigh"),
                    "year_low": x.get("yearLow"),
                }
        return {"indices": keep, "advances": d.get("advances"), "declines": d.get("declines"), "timestamp": d.get("timestamp")}

    return cached("nse_indices", "all", HOUR, fetch)


def surveillance() -> set[str]:
    """Symbols on NSE's Additional Surveillance Measure (ASM) lists."""

    def fetch() -> list[dict]:
        d = _get("/api/reportASM")
        syms = set()
        for k in ("longterm", "shortterm"):
            block = d.get(k) or {}
            rows = block.get("data", []) if isinstance(block, dict) else block
            for r in rows or []:
                if isinstance(r, dict) and r.get("symbol"):
                    syms.add(r["symbol"])
        return sorted(syms)

    try:
        return set(cached("nse_asm", "all", DAY, fetch))
    except Exception:
        log.debug("surveillance: degraded gracefully", exc_info=True)
        return set()
