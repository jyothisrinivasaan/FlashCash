"""Institutional-style research memo for a completed run.

Numbers, tables and the quant section are assembled by code from verified data.
Claude (strong model) writes the narrative, citing only the numbered evidence it is given.
"""

from __future__ import annotations

import logging
import re

from pydantic import BaseModel, Field

from ..config import DISCLOSURE
from ..errors import DATA_ERRORS
from ..graph import runtime
from ..llm import call_structured, llm_available

log = logging.getLogger(__name__)

_CACHE: dict[str, dict] = {}

MEMO_METRICS = {
    "Growth": ["rev_cagr", "pat_cagr", "eps_cagr", "ebitda_cagr", "fcf_cagr", "rev_yoy_q", "eps_yoy_q"],
    "Profitability & quality": ["roe", "roce", "roa", "op_margin", "net_margin", "cash_conversion", "piotroski"],
    "Balance sheet & safety": [
        "debt_equity",
        "net_debt_ebitda",
        "interest_cover",
        "current_ratio",
        "altman_z",
        "beneish_m",
        "promoter_pledge",
        "credit_rating",
    ],
    "Valuation": ["pe", "fwd_pe", "peg", "pb", "ev_ebitda", "pe_band", "earnings_yield", "fcf_yield", "div_yield", "target_upside"],
    "Price, momentum & risk": [
        "mom_12_1",
        "rel_strength_3m",
        "dist_52w_high",
        "ma200_gap",
        "vol_1y",
        "beta",
        "mdd_1y",
        "mdd_5y",
        "var95",
        "adv",
    ],
    "Ownership & smart money": [
        "promoter_holding",
        "promoter_chg_q",
        "promoter_chg_y",
        "insider_net",
        "institutional",
        "sast_latest",
        "marquee_investors",
        "bulk_deals_today",
    ],
    "Expectations & sentiment": [
        "analyst_consensus",
        "analyst_count",
        "rating_trend",
        "earnings_surprise",
        "news_sentiment",
        "news_volume",
        "hype_share",
    ],
    "Macro & governance": [
        "rate_sensitivity",
        "sector_strength",
        "sens_inr",
        "sens_bz=",
        "dividend_record",
        "dilution",
        "surveillance",
        "red_flag_filings",
    ],
}


class MemoNarrative(BaseModel):
    title: str = Field(description="Memo title, e.g. 'TCS: steady compounder, fairly priced, no near-term edge'")
    desk_view: str = Field(description="One of: 'Positive tilt', 'Neutral', 'Negative tilt', with no buy/sell language")
    executive_summary: str = Field(description="4-6 sentences with [n] citations")
    thesis_points: list[str] = Field(description="3-5 bull points, each ending with [n]", max_length=5)
    risk_points: list[str] = Field(description="3-5 risks, each ending with [n]", max_length=5)
    business_overview: str
    financial_analysis: str = Field(description="Growth, profitability, balance sheet with [n]")
    valuation_analysis: str = Field(description="With [n]")
    quant_analysis: str = Field(description="Interpret the quant block: model probability, drivers, momentum, risk, scenarios")
    ownership_and_sentiment: str
    catalysts: list[str] = Field(default_factory=list, max_length=5)
    what_would_change_our_view: list[str] = Field(default_factory=list, max_length=4)
    conclusion: str


def _shown(m: dict | None) -> bool:
    return bool(m and m["display"] and not m["display"].startswith("—"))


def _memo_evidence(citations: list[dict], by_id: dict[str, dict]) -> list[dict]:
    """Numbered evidence: the run's verified citations first, then the key metric facts."""
    evidence = [{"text": c["text"], "source": c["source"], "url": c["url"], "tier": c["tier"]} for c in citations]
    for ids in MEMO_METRICS.values():
        for m in (by_id.get(i) for i in ids):
            if _shown(m):
                evidence.append(
                    {
                        "text": f"{m['name']}: {m['display']}",
                        "source": m["source"],
                        "url": m["source_url"],
                        "tier": 1 if m["source"].startswith("NSE") else 2,
                    }
                )
    return evidence


def _memo_tables(by_id: dict[str, dict], evidence: list[dict]) -> list[dict]:
    """Deterministic metric tables per memo section, each row linked to its evidence number."""
    tables = []
    for section, ids in MEMO_METRICS.items():
        rows = []
        for m in (by_id.get(i) for i in ids):
            if not _shown(m):
                continue
            n = next((k + 1 for k, e in enumerate(evidence) if e["text"].startswith(m["name"] + ":")), None)
            rows.append(
                {
                    "metric": m["name"],
                    "value": m["display"],
                    "percentile": m.get("percentile"),
                    "flag": m.get("flag"),
                    "source": m["source"],
                    "url": m["source_url"],
                    "ref": n,
                }
            )
        if rows:
            tables.append({"section": section, "rows": rows})
    return tables


def _memo_scenarios(road: dict) -> list[dict]:
    """Bear / base / bull prices at the 4-week horizon from the simulated fan chart."""
    fan_end, last = road["fan"][-1], road["last"]
    cases = (("Bear case (25th percentile)", "p25", 0.25), ("Base case (median)", "p50", 0.5), ("Bull case (75th percentile)", "p75", 0.75))
    return [{"name": name, "price": fan_end[k], "change": fan_end[k] / last - 1, "prob_below": pb} for name, k, pb in cases]


def build_memo(run_id: str) -> dict:
    if run_id in _CACHE:
        return _CACHE[run_id]
    run = runtime.RUNS.get(run_id)
    if not run or not run.get("result"):
        raise KeyError("run not finished")
    r = run["result"]
    sym = r["symbol"]
    from ..metrics.company import company_story
    from ..metrics.engine import compute_cached, score_against_universe, universe_scores
    from ..metrics.road import road_ahead

    us = universe_scores()
    met = us["stocks"].get(sym) or score_against_universe(compute_cached(sym))
    by_id = {m["id"]: m for m in met["metrics"]}
    road = road_ahead(sym, r["final_prob"])
    try:
        story = company_story(sym)
    except DATA_ERRORS:
        log.info("company story unavailable for %s", sym, exc_info=True)
        story = {}

    evidence = _memo_evidence(r["citations"], by_id)
    tables = _memo_tables(by_id, evidence)
    last = road["last"]
    scenarios = _memo_scenarios(road)
    mm = r["ml"].get("model_metrics", {})
    quant = {
        "ml_prob": r["ml"]["prob_beat_index"],
        "final_prob": r["final_prob"],
        "judge_shift": r["verdict"].get("total_logit_shift", r["verdict"].get("logit_shift")),
        "drivers": r["ml"]["drivers"],
        "road_odds": road["odds"],
        "range_90": road["range_90"],
        "last_price": last,
        "scenarios": scenarios,
        "model": {k: mm.get(k) for k in ("brier", "brier_baseline", "auc", "hit_rate", "n_oof", "shrink", "n_train_stocks")},
        "sentiment": r.get("sentiment", {}),
        "pillars": {k: v["score"] for k, v in met.get("pillars", {}).items()},
        "evidence_mix": r.get("evidence_mix", {}),
        "citations_verified": len(r["citations"]),
        "claims_removed": len(r["hallucinations_caught"]),
    }

    narrative = None
    if llm_available():
        lines = "\n".join(f"[{k + 1}] {e['text']} (source: {e['source']})" for k, e in enumerate(evidence[:90]))
        qtext = (
            f"Quant: model P(beat NIFTY in 4 weeks)={quant['ml_prob']:.1%}; final after debate={quant['final_prob']:.1%}; "
            f"drivers={[d['label'] + (' +' if d['push'] > 0 else ' -') for d in quant['drivers'][:5]]}; "
            f"4-week simulated odds: up {road['odds']['up']:.0%}, up>5% {road['odds']['up_5']:.0%}, down>5% {road['odds']['down_5']:.0%}; "
            f"90% range ₹{road['range_90'][0]:.0f}–₹{road['range_90'][1]:.0f} from ₹{last:.0f}; "
            f"model out-of-sample Brier {mm.get('brier')} vs coin {mm.get('brier_baseline')}, AUC {mm.get('auc')}; "
            f"pillar scores {quant['pillars']}."
        )
        narrative = call_structured(
            MemoNarrative,
            "You are a senior equity research analyst writing an institutional-quality memo on an Indian listed company for "
            "an investment committee, but readable by a first-time investor. Use ONLY the numbered evidence and the quant block. "
            "Cite with [n] after every factual sentence. Be balanced and precise. Never say buy/sell/target price; use "
            "'Positive tilt / Neutral / Negative tilt'. Mention that the model's edge is small where relevant.",
            f"Company: {r['name']} ({sym}), sector {r['sector']}.\nDebate verdict: {r['verdict']['thesis']}\n{qtext}\n\nEvidence:\n{lines}",
            agent="memo_writer",
            run_id=run_id,
            tier="strong",
            max_tokens=2200,
        )
    if narrative is None:
        narrative = MemoNarrative(
            title=f"{r['name']}: research memo",
            desk_view="Neutral",
            executive_summary=r["explanation"]["simple_summary"],
            thesis_points=[],
            risk_points=r["explanation"]["risks_in_plain_words"],
            business_overview=(story.get("intro") or {}).get("plain_intro", ""),
            financial_analysis="See tables.",
            valuation_analysis="See tables.",
            quant_analysis=f"Model probability {quant['ml_prob']:.1%}; final {quant['final_prob']:.1%}.",
            ownership_and_sentiment="See tables.",
            conclusion=r["verdict"]["thesis"],
        )

    used = sorted({int(n) for n in re.findall(r"\[(\d+)\]", narrative.model_dump_json())})
    memo = {
        "run_id": run_id,
        "symbol": sym,
        "name": r["name"],
        "sector": r["sector"],
        "date": r["created"][:10],
        "narrative": narrative.model_dump(),
        "tables": tables,
        "quant": quant,
        "company": {"facts": story.get("facts", {}), "intro": story.get("intro", {})},
        "events": road["events"],
        "evidence": evidence,
        "cited": used,
        "disclosure": DISCLOSURE,
    }
    _CACHE[run_id] = memo
    return memo
