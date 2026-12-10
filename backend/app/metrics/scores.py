"""Classic accounting and technical scores: Piotroski F, Altman Z, Beneish M, the P/E band and RSI."""

from __future__ import annotations

import logging
import math

import pandas as pd

from ..errors import DATA_ERRORS
from .common import is_valid, last_value, statement_row

log = logging.getLogger(__name__)


def wilder_rsi(close: pd.Series, n: int = 14) -> float:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return float(100 - 100 / (1 + up.iloc[-1] / dn.iloc[-1])) if dn.iloc[-1] else 100.0


def piotroski(inc: pd.DataFrame | None, bs: pd.DataFrame | None, cf: pd.DataFrame | None) -> tuple[int | None, dict]:
    try:
        ni, cfo, ta = statement_row(inc, "Net Income"), statement_row(cf, "Operating Cash Flow"), statement_row(bs, "Total Assets")
        if ni is None or cfo is None or ta is None or len(ta.dropna()) < 2 or len(ni.dropna()) < 2:
            return None, {}
        roa = (ni / ta).dropna()
        ltd = statement_row(bs, "Long Term Debt", "Long Term Debt And Capital Lease Obligation")
        ca, cl = statement_row(bs, "Current Assets"), statement_row(bs, "Current Liabilities")
        sh = statement_row(bs, "Ordinary Shares Number", "Share Issued")
        gp, rev = statement_row(inc, "Gross Profit"), statement_row(inc, "Total Revenue", "Operating Revenue")

        def up(s: pd.Series | None) -> bool | None:
            s = s.dropna() if s is not None else None
            return None if s is None or len(s) < 2 else bool(s.iloc[-1] > s.iloc[-2])

        checks = {
            "Profitable (ROA > 0)": bool(last_value(roa) > 0),
            "Positive operating cash": bool(last_value(cfo) > 0),
            "ROA improving": up(roa),
            "Cash > profit (quality)": bool(last_value(cfo) > last_value(ni)),
            "Debt ratio falling": (lambda x: None if x is None else not x)(up(ltd / ta) if ltd is not None else None),
            "Liquidity improving": up(ca / cl) if ca is not None and cl is not None else None,
            "No new shares issued": (lambda x: None if x is None else not x)(up(sh) if sh is not None else None),
            "Gross margin improving": up(gp / rev) if gp is not None and rev is not None else None,
            "Asset turnover improving": up(rev / ta) if rev is not None else None,
        }
        known = {k: v for k, v in checks.items() if v is not None}
        if len(known) < 6:
            return None, {}
        # scale to 9 if a few checks are unavailable
        score = round(sum(known.values()) * 9 / len(known))
        return int(score), known
    except DATA_ERRORS:
        log.debug("Piotroski F-score not computable from these statements", exc_info=True)
        return None, {}


def altman_z(inc: pd.DataFrame | None, bs: pd.DataFrame | None, info: dict) -> float | None:
    try:
        ta = last_value(statement_row(bs, "Total Assets"))
        wc = last_value(statement_row(bs, "Working Capital"))
        re_ = last_value(statement_row(bs, "Retained Earnings"))
        ebit = last_value(statement_row(inc, "EBIT", "Operating Income"))
        tl = last_value(statement_row(bs, "Total Liabilities Net Minority Interest"))
        sales = last_value(statement_row(inc, "Total Revenue"))
        mve = info.get("marketCap")
        if not all(is_valid(x) for x in (ta, wc, ebit, tl, sales, mve)) or not ta or not tl:
            return None
        re_ = re_ if is_valid(re_) else 0.0
        return float(1.2 * wc / ta + 1.4 * re_ / ta + 3.3 * ebit / ta + 0.6 * mve / tl + 1.0 * sales / ta)
    except DATA_ERRORS:
        log.debug("Altman Z-score not computable from these statements", exc_info=True)
        return None


def beneish_m(inc: pd.DataFrame | None, bs: pd.DataFrame | None, cf: pd.DataFrame | None) -> float | None:
    """8-variable Beneish M-score from the last two fiscal years."""
    try:

        def g(df: pd.DataFrame | None, *n: str) -> pd.Series:
            return statement_row(df, *n).dropna()

        rev, cogs = g(inc, "Total Revenue"), g(inc, "Cost Of Revenue", "Reconciled Cost Of Revenue")
        rec = g(bs, "Accounts Receivable", "Receivables")
        ca, ppe, ta = g(bs, "Current Assets"), g(bs, "Net PPE"), g(bs, "Total Assets")
        dep = g(cf, "Depreciation And Amortization", "Depreciation")
        sga = g(inc, "Selling General And Administration")
        tl = g(bs, "Total Liabilities Net Minority Interest")
        ni, cfo = g(inc, "Net Income"), g(cf, "Operating Cash Flow")
        t, p = -1, -2
        dsri = (rec.iloc[t] / rev.iloc[t]) / (rec.iloc[p] / rev.iloc[p])
        gmi = ((rev.iloc[p] - cogs.iloc[p]) / rev.iloc[p]) / ((rev.iloc[t] - cogs.iloc[t]) / rev.iloc[t])
        aqi = (1 - (ca.iloc[t] + ppe.iloc[t]) / ta.iloc[t]) / (1 - (ca.iloc[p] + ppe.iloc[p]) / ta.iloc[p])
        sgi = rev.iloc[t] / rev.iloc[p]
        depi = (dep.iloc[p] / (dep.iloc[p] + ppe.iloc[p])) / (dep.iloc[t] / (dep.iloc[t] + ppe.iloc[t]))
        sgai = (sga.iloc[t] / rev.iloc[t]) / (sga.iloc[p] / rev.iloc[p])
        lvgi = (tl.iloc[t] / ta.iloc[t]) / (tl.iloc[p] / ta.iloc[p])
        tata = (ni.iloc[t] - cfo.iloc[t]) / ta.iloc[t]
        m = -4.84 + 0.92 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi
        return float(m) if math.isfinite(m) else None
    except DATA_ERRORS:
        log.debug("Beneish M-score not computable from these statements", exc_info=True)
        return None


def pe_band(close: pd.Series, eps: pd.Series | None) -> dict | None:
    if eps is None or len(eps.dropna()) < 2:
        return None
    e = eps.dropna()
    e = e[e > 0]
    if len(e) < 2:
        return None
    # EPS known ~2 months after fiscal year end; step function forward
    ev = pd.Series(e.values, index=e.index + pd.Timedelta(days=60))
    stepped = ev.reindex(close.index, method="ffill")
    pe = (close / stepped).dropna()
    pe = pe[pe.index >= e.index[0] + pd.Timedelta(days=60)]
    if len(pe) < 120:
        return None
    now = float(pe.iloc[-1])
    return {
        "now": now,
        "min": float(pe.min()),
        "max": float(pe.max()),
        "percentile": float((pe < now).mean()),
        "series": [{"x": str(i.date()), "y": round(float(v), 2)} for i, v in pe.iloc[::10].items()],
    }
