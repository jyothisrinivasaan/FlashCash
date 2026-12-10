"""Frozen-dataset mode: run the whole desk on ONE provided, anonymised market bundle and nothing else.

Enable with  DATA_MODE=frozen  and  FROZEN_DATASET=/path/to/dataset.json  (schema: docs/DATASET_SCHEMA.md).
In this mode no external market data is fetched (no yfinance, NSE, RBI or RSS), companies keep whatever
anonymised codes the bundle uses, and every row dated after the cutoff is dropped before research, so
the sealed future can never leak into prices, features or evidence.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import DATASET_PATH, FROZEN
from ..errors import NoPriceDataError
from .documents import TIER_OFFICIAL, TIER_UNVERIFIED, Document, make_doc_id, tier_for

OFFICIAL_TYPES = {"filing", "results", "transcript", "earnings_call", "macro", "announcement", "regulatory"}
SOCIAL_TYPES = {"social", "post", "tweet", "forum", "forward", "rumour", "rumor"}


class DatasetError(ValueError):
    pass


def _norm(code: str) -> str:
    return re.sub(r"\s+", "", str(code)).upper()


def _companies(companies: list) -> dict[str, dict]:
    comp = {}
    for c in companies:
        code = _norm(c["code"] if isinstance(c, dict) else c)
        comp[code] = {
            "code": code,
            "name": (c.get("name") if isinstance(c, dict) else None) or f"Company {code}",
            "sector": (c.get("sector") if isinstance(c, dict) else None) or "Other",
        }
    return comp


def _frame(rows: list[dict], cutoff: pd.Timestamp | None) -> pd.DataFrame:
    """Rows -> date-sorted frame with lower-case columns, trimmed to the cutoff (the future stays sealed)."""
    df = pd.DataFrame(rows)
    df.columns = [str(c).lower() for c in df.columns]
    df["date"] = pd.to_datetime(df["date"])
    if cutoff is not None:
        df = df[df["date"] <= cutoff]
    return df.sort_values("date")


def _ohlcv(g: pd.DataFrame) -> pd.DataFrame:
    """Fill missing open/high/low from close and missing volume with 0, then title-case like yfinance."""
    g = g.set_index("date")
    for col in ("open", "high", "low"):
        if col not in g:
            g[col] = g["close"]
    if "volume" not in g:
        g["volume"] = 0.0
    return g[["open", "high", "low", "close", "volume"]].astype(float).rename(columns=str.title)


def _prices(praw: list | dict, comp: dict, cutoff: pd.Timestamp | None) -> dict[str, pd.DataFrame]:
    if isinstance(praw, list):  # flat rows with a 'code' column
        allp = _frame(praw, cutoff)
        allp["code"] = allp["code"].map(_norm)
        groups = dict(allp.groupby("code"))
    else:
        groups = {_norm(k): _frame(v, cutoff) for k, v in praw.items()}
    return {code: _ohlcv(g) for code, g in groups.items() if code in comp}


def _benchmark(rows: list[dict] | None, prices: dict[str, pd.DataFrame], cutoff: pd.Timestamp | None) -> pd.DataFrame:
    if rows:
        b = _frame(rows, cutoff).set_index("date")
        bench = pd.DataFrame({c.title(): b[c] if c in b else b["close"] for c in ("open", "high", "low", "close", "volume")})
        bench["Volume"] = b.get("volume", 0.0)
        return bench
    # no index supplied: equal-weight index of all companies
    closes = pd.DataFrame({k: v["Close"] for k, v in prices.items()}).sort_index().ffill()
    idx = (closes.pct_change().mean(axis=1).fillna(0) + 1).cumprod() * 100
    return pd.DataFrame({"Open": idx, "High": idx, "Low": idx, "Close": idx, "Volume": 0.0})


def _doc_tier(d: dict, typ: str, src: str) -> int:
    """Filings are official, social posts unverified; otherwise judge by URL/source, or trust a declared tier."""
    tier = TIER_OFFICIAL if typ in OFFICIAL_TYPES else TIER_UNVERIFIED if typ in SOCIAL_TYPES else tier_for(d.get("url", ""), src)
    if typ not in OFFICIAL_TYPES | SOCIAL_TYPES and tier == TIER_UNVERIFIED and d.get("tier") in (1, 2, 3):
        tier = int(d["tier"])
    return tier


def _documents(items: list[dict], cutoff: pd.Timestamp | None) -> list[Document]:
    docs: list[Document] = []
    for d in items:
        when = pd.Timestamp(d.get("date")) if d.get("date") else None
        if cutoff is not None and when is not None and when > cutoff:
            continue  # sealed future: never visible
        typ = str(d.get("type", "news")).lower()
        src = d.get("source", "dataset")
        codes = [_norm(c) for c in (d.get("codes") or ([d["code"]] if d.get("code") else []))]
        docs.append(
            Document(
                doc_id=str(d.get("id") or make_doc_id(typ, src, d.get("title", ""), str(d.get("date", "")))),
                kind="filing" if typ in OFFICIAL_TYPES else "news",
                title=d.get("title", "")[:300],
                text=d.get("text", ""),
                source=src,
                url=d.get("url", ""),
                published=str(d.get("date", "")),
                tier=_doc_tier(d, typ, src),
                tickers=codes,
            )
        )
    return docs


@lru_cache(maxsize=1)
def load() -> dict:
    """Read, validate and cutoff-trim the bundle. Raises DatasetError with a clear message."""
    if not DATASET_PATH or not Path(DATASET_PATH).exists():
        raise DatasetError("DATA_MODE=frozen needs FROZEN_DATASET to point at an existing dataset.json")
    raw = json.loads(Path(DATASET_PATH).read_text(encoding="utf-8-sig"))
    if not raw.get("companies"):
        raise DatasetError("dataset has no 'companies'")
    cutoff = pd.Timestamp(raw["cutoff"]) if raw.get("cutoff") else None
    comp = _companies(raw["companies"])
    prices = _prices(raw.get("prices") or {}, comp, cutoff)
    if not prices:
        raise DatasetError("dataset has no usable price series")
    return {
        "name": raw.get("name", "dataset"),
        "origin": raw.get("origin", "UNSPECIFIED"),
        "cutoff": str(cutoff.date()) if cutoff is not None else None,
        "companies": comp,
        "prices": prices,
        "benchmark": _benchmark(raw.get("benchmark"), prices, cutoff),
        "documents": _documents((raw.get("documents") or []) + (raw.get("macro_events") or []), cutoff),
    }


def activate() -> None:
    """Replace the live 20-stock universe with the bundle's companies (in place, so every importer sees it)."""
    if not FROZEN:
        return
    from . import universe as u

    ds = load()
    stocks = [u.Stock(c["code"], c["name"], c["sector"], c["name"]) for c in ds["companies"].values() if c["code"] in ds["prices"]]
    u.UNIVERSE[:] = stocks
    u.BY_SYMBOL.clear()
    u.BY_SYMBOL.update({s.symbol: s for s in stocks})
    u.SECTORS[:] = sorted({s.sector for s in stocks})


def history(ticker: str) -> pd.DataFrame:
    ds = load()
    code = _norm(ticker.removesuffix(".NS"))
    if ticker.startswith("^"):
        return ds["benchmark"]
    if code not in ds["prices"]:
        raise NoPriceDataError(f"{ticker} is not in the provided dataset")
    return ds["prices"][code]


def documents(code: str) -> list[Document]:
    code = _norm(code)
    out = []
    for d in load()["documents"]:
        if not d.tickers or code in d.tickers:  # market-wide items (no code) are visible to everyone
            out.append(Document(**{**d.__dict__, "flags": [], "status": "pending", "text": d.text}))
    return out


def fact_documents(code: str) -> list[Document]:
    """Numbers computed by code from the bundle's own prices (never by an LLM), as citable fact cards."""
    px = history(code)["Close"].dropna()
    if len(px) < 30:
        return []
    r = px.pct_change().dropna()
    last = px.index[-1].date().isoformat()
    facts = {
        "ret_20d": f"{(px.iloc[-1] / px.iloc[max(0, len(px) - 21)] - 1):+.1%} over the last 20 sessions",
        "ret_60d": f"{(px.iloc[-1] / px.iloc[max(0, len(px) - 61)] - 1):+.1%} over the last 60 sessions",
        "vol": f"annualised volatility {r.tail(60).std() * np.sqrt(252):.1%} (last 60 sessions)",
        "dd": f"{(px.iloc[-1] / px.cummax().iloc[-1] - 1):+.1%} from its high in the dataset",
    }
    name = load()["companies"][_norm(code)]["name"]
    return [
        Document(
            doc_id=make_doc_id("fact", code, k),
            kind="fact",
            title=f"{name}: {k}",
            text=f"{name}: {v} (as of {last}).",
            source="Provided dataset (computed)",
            published=last,
            tier=TIER_OFFICIAL,
            tickers=[_norm(code)],
            status="accepted",
        )
        for k, v in facts.items()
    ]
