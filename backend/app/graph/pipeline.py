"""LangGraph pipeline: ingest -> guard -> research -> debate -> judge -> verify -> explain.

Each node appends progress events (streamed to the UI via SSE) and agent-trace entries.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from ..agents import desk
from ..config import DISCLOSURE, FROZEN
from ..data.documents import Document, now_iso
from ..data.news import company_news
from ..data.official import nse_announcements, rbi_press_releases
from ..data.universe import get_stock
from ..errors import DATA_ERRORS
from ..guard.injection import scan
from ..guard.verify import hype_clusters, verify
from ..ml import forecaster
from ..ml.sentiment import aggregate
from ..retrieval.store import EvidenceStore
from ..schemas import DebateTurn
from . import runtime

log = logging.getLogger(__name__)

FACT_QUERY = (
    "{name} revenue CAGR profit EPS ROE ROCE margin Piotroski cash conversion debt P/E valuation history "
    "momentum drawdown volatility promoter insider analyst consensus target earnings surprise rate hikes"
)


class DeskState(TypedDict, total=False):
    run_id: str
    symbol: str
    lang: str
    docs: list[Document]
    blocked: list[dict]
    quarantined: list[dict]
    store: Any
    ml: dict
    sentiment: dict
    analysts: list[dict]
    debate: list[dict]
    verdict: dict
    citations: list[dict]
    hallucinations_caught: list[dict]
    final_prob: float
    explanation: dict
    modes: dict


def _emit(state: DeskState, node: str, msg: str, **extra: object) -> None:
    runtime.emit(state["run_id"], {"node": node, "msg": msg, "ts": time.time(), **extra})


# ------------------------------------------------------------------ nodes
def ingest(state: DeskState) -> DeskState:
    sym = state["symbol"]
    _emit(state, "ingest", "Collecting filings, news and macro releases")
    docs: list[Document] = []
    if FROZEN:  # provided dataset only: no live source is touched
        from ..data import frozen

        docs = frozen.documents(sym) + frozen.fact_documents(sym)
        _emit(state, "ingest", f"Provided dataset: {len(docs)} items (cutoff {frozen.load()['cutoff']})", tool="frozen_dataset")
        feed = runtime.feed_for(sym)
        if feed:
            _emit(state, "ingest", f"{len(feed)} judge feed item(s) included", tool="feed")
        return {"docs": docs + feed}
    for fn, label in (
        (lambda: nse_announcements(sym), "NSE filings"),
        (lambda: company_news(sym), "company news"),
        (lambda: rbi_press_releases(8), "RBI releases"),
    ):
        try:
            got = fn()
            docs += got
            _emit(state, "ingest", f"{label}: {len(got)} items", tool=label)
        except DATA_ERRORS as e:
            log.info("%s unavailable for %s: %r", label, sym, e)
            _emit(state, "ingest", f"{label} unavailable ({type(e).__name__})", level="warn")
    try:
        from ..metrics.engine import compute_cached, fact_documents

        facts = fact_documents(compute_cached(sym))
        docs += facts
        _emit(
            state,
            "ingest",
            f"Metric engine: {len(facts)} computed fact cards (growth, quality, safety, valuation, "
            f"momentum, smart money, expectations, news, macro, governance)",
            tool="metric_engine",
        )
    except DATA_ERRORS as e:
        log.warning("metric engine unavailable for %s", sym, exc_info=True)
        _emit(state, "ingest", f"metric engine unavailable ({type(e).__name__})", level="warn")
    feed = runtime.feed_for(sym)
    if feed:
        _emit(state, "ingest", f"{len(feed)} judge feed item(s) included", tool="feed")
    docs += feed
    return {"docs": docs}


def _block_injections(docs: list[Document]) -> list[dict]:
    """Layer 1-2: sanitise every document and block the ones carrying prompt injection."""
    blocked = []
    for d in docs:
        res = scan(d.text if d.kind != "feed" else (d.raw if hasattr(d, "raw") else d.text))
        d.text = res.clean_text
        if res.flagged:
            d.status = "blocked"
            d.flags = res.reasons
            blocked.append(
                {
                    "doc_id": d.doc_id,
                    "title": d.title,
                    "source": d.source,
                    "reasons": res.reasons,
                    "evidence": res.evidence,
                    "score": res.score,
                }
            )
    return blocked


def _quarantine_unverified(docs: list[Document]) -> list[dict]:
    """Layer 3: verify the rest, official sources first so they can corroborate others."""
    quarantined = []
    for d in sorted(docs, key=lambda x: x.tier):
        if d.status == "blocked":
            continue
        v = verify(d, docs)
        d.status = v.status
        d.flags = sorted(set(d.flags + v.reasons))
        if v.status == "quarantined":
            quarantined.append(
                {"doc_id": d.doc_id, "title": d.title, "source": d.source, "reasons": v.reasons, "corroborating": v.corroborating}
            )
    return quarantined


def _quarantine_hype_clusters(docs: list[Document]) -> list[dict]:
    """Layer 4: coordinated posting = many near-identical items from UNVERIFIED senders (syndicated news from
    established outlets repeating a story is normal and must not be flagged)."""
    quarantined = []
    by_id = {d.doc_id: d for d in docs}
    for cluster in hype_clusters([d for d in docs if d.status == "accepted" and d.tier == 3]):
        senders = {by_id[i].source for i in cluster}
        if len(senders) < 3:
            continue
        for i in cluster:
            by_id[i].status = "quarantined"
            by_id[i].flags.append("coordinated-duplicate-posting")
        quarantined.append(
            {
                "doc_id": cluster[0],
                "title": f"{len(cluster)} near-identical posts from {len(senders)} unverified senders",
                "source": "multiple",
                "reasons": ["coordinated-hype-cluster"],
            }
        )
    return quarantined


def _record_feed_events(docs: list[Document], symbol: str) -> None:
    """Put judge/feed items into the knowledge graph as Event nodes with their verdict."""
    try:
        from ..kg import graph as kg

        for d in docs:
            if d.kind == "feed":
                kg.add_event(f"event:{d.doc_id}", d.title, d.tickers or [symbol], d.status, d.source, d.url)
    except DATA_ERRORS:
        log.debug("could not record feed events in the knowledge graph", exc_info=True)


def guard(state: DeskState) -> DeskState:
    """Manipulation guard: block injections, quarantine unverified claims and hype clusters, index the rest."""
    _emit(state, "guard", "Scanning for prompt injection, verifying sources, detecting hype")
    docs = state["docs"]
    blocked = _block_injections(docs)
    quarantined = _quarantine_unverified(docs) + _quarantine_hype_clusters(docs)
    runtime.update_feed_status(docs)
    _record_feed_events(docs, state["symbol"])
    store = EvidenceStore()
    store.add(docs)
    accepted = sum(d.status == "accepted" for d in docs)
    _emit(
        state,
        "guard",
        f"{accepted} accepted · {len(quarantined)} quarantined · {len(blocked)} blocked",
        blocked=len(blocked),
        quarantined=len(quarantined),
        kind="guard",
        data={
            "accepted": accepted,
            "quarantined": [q["title"] for q in quarantined][:5],
            "blocked": [{"title": b["title"], "reasons": b["reasons"]} for b in blocked][:5],
        },
    )
    return {"docs": docs, "blocked": blocked, "quarantined": quarantined, "store": store}


def research(state: DeskState) -> DeskState:
    sym = state["symbol"]
    stock = get_stock(sym)
    _emit(state, "research", "Quant model scoring the stock", agent="Technical/Quant Analyst", tool="ml_forecast")
    ml = forecaster.predict(sym, runtime.latest_panel())
    _emit(
        state,
        "research",
        f"ML model: {ml['prob_beat_index']:.1%} to beat NIFTY in 4 weeks"
        + (f"; {forecaster.rank_phrase(ml.get('peer_rank'))}" if ml.get("peer_rank") else ""),
        agent="Technical/Quant Analyst",
        kind="ml",
        data={
            "prob": ml["prob_beat_index"],
            "peer_rank": ml.get("peer_rank"),
            "drivers": [d["label"] + (" ↑" if d["push"] > 0 else " ↓") for d in ml["drivers"][:4]],
        },
    )
    news_docs = [d for d in state["docs"] if d.status == "accepted" and d.kind in ("news", "feed", "filing")]
    _emit(state, "research", "Scoring news sentiment", agent="News & Sentiment Analyst", tool="finbert_sentiment")
    news_docs = [d for d in news_docs if d.kind != "fact"]
    sentiment = aggregate(
        [
            {
                "text": f"{d.title}. {d.text}",
                "published": d.published,
                "doc_id": d.doc_id,
                "title": d.title,
                "source": d.source,
                "url": d.url,
                "tier": d.tier,
            }
            for d in news_docs
        ]
    )
    _emit(
        state,
        "research",
        f"Sentiment {sentiment['score']:+.2f} from {sentiment['n']} sources "
        f"({sentiment.get('positive', 0)} positive · {sentiment.get('negative', 0)} negative)",
        agent="News & Sentiment Analyst",
    )
    store: EvidenceStore = state["store"]
    analysts, modes = [], {}
    queries = {
        "fundamental": f"{stock.name} revenue CAGR profit ROE ROCE margin debt Piotroski cash conversion P/E valuation "
        f"promoter holding insider dividend results filing",
        "technical": f"{stock.name} momentum volatility drawdown beta 52-week high moving average return vs NIFTY",
        "news": f"{stock.name} news sentiment headlines analyst consensus target earnings surprise",
        "macro": f"RBI repo rate inflation policy {stock.sector} sector rate hikes USD/INR crude sensitivity",
    }
    names = {
        "fundamental": "Fundamental Analyst",
        "technical": "Technical/Quant Analyst",
        "news": "News & Sentiment Analyst",
        "macro": "Macro Analyst",
    }
    from concurrent.futures import ThreadPoolExecutor

    def one(kind: str) -> tuple:
        if kind == "macro":
            passages = store.search(queries[kind], k=8)
        else:
            passages = store.mixed(queries[kind], f"{stock.name} {stock.search}", sym, k_facts=6, k_other=3)
        _emit(state, "research", f"{names[kind]} reading {len(passages)} passages", agent=names[kind], tool="retrieve_passages")
        rep, mode = desk.analyst(kind, stock.name, passages, ml, sentiment, state["run_id"])
        _emit(
            state,
            "research",
            f"{names[kind]}: {rep.stance} (evidence strength {rep.strength}/4)",
            agent=names[kind],
            kind="analyst",
            data={"agent": names[kind], "kind": kind, "stance": rep.stance, "strength": rep.strength, "summary": rep.summary},
        )
        return kind, rep, mode

    with ThreadPoolExecutor(max_workers=4) as pool:  # analysts work in parallel
        for kind, rep, mode in pool.map(one, list(queries)):
            modes[kind] = mode
            analysts.append({"agent": names[kind], "kind": kind, **rep.model_dump()})
    return {"ml": ml, "sentiment": sentiment, "analysts": analysts, "modes": modes}


def debate(state: DeskState) -> DeskState:
    stock = get_stock(state["symbol"])
    passages = state["store"].mixed(FACT_QUERY.format(name=stock.name), f"{stock.name} {stock.search}", state["symbol"])
    transcript: list[DebateTurn] = []
    modes = dict(state.get("modes", {}))
    from concurrent.futures import ThreadPoolExecutor

    for rnd in (1, 2):
        prior = list(transcript)  # each round sees all previous rounds; positions within a round run in parallel

        def one(pos: str, rnd: int = rnd, prior: list = prior) -> tuple:
            _emit(state, "debate", f"Round {rnd}: {pos} argues", agent=pos.capitalize())
            turn, mode = desk.debate_turn(pos, stock.name, passages, state["ml"], state["sentiment"], prior, state["run_id"], rnd)
            _emit(
                state,
                "debate",
                f"{pos.capitalize()} (round {rnd}): {turn.argument[:90]}…",
                agent=pos.capitalize(),
                kind="debate",
                data={
                    "position": pos,
                    "round": rnd,
                    "argument": turn.argument,
                    "strength": turn.strength,
                    "rebuttals": turn.rebuttals,
                    "claims": [c.text for c in turn.claims][:3],
                },
            )
            return pos, turn, mode

        with ThreadPoolExecutor(max_workers=3) as pool:
            for pos, turn, mode in pool.map(one, ("bull", "bear", "skeptic")):
                modes[f"{pos}_r{rnd}"] = mode
                transcript.append(turn)
    return {"debate": [t.model_dump() | {"round": 1 + i // 3} for i, t in enumerate(transcript)], "modes": modes}


def judge(state: DeskState) -> DeskState:
    stock = get_stock(state["symbol"])
    _emit(state, "judge", "Judge weighing the debate", agent="Judge")
    passages = state["store"].mixed(
        FACT_QUERY.format(name=stock.name), f"{stock.name} {stock.search}", state["symbol"], k_facts=8, k_other=6
    )
    transcript = [DebateTurn(**{k: v for k, v in t.items() if k != "round"}) for t in state["debate"]]
    verdict, mode = desk.judge(stock.name, passages, state["ml"], state["sentiment"], transcript, state["run_id"])
    shocks = macro_shock_adjustments(state)
    shock_shift = sum(s["logit_shift"] for s in shocks)
    for s in shocks:
        _emit(
            state,
            "judge",
            f"Macro shock applied: {s['event']} → {s['logit_shift']:+.2f} log-odds ({s['reason']})",
            agent="Macro Analyst",
            tool="kg_impact",
        )
    total = max(-0.6, min(0.6, verdict.logit_shift + shock_shift))
    final = desk.combine(state["ml"]["prob_beat_index"], total)
    _emit(
        state,
        "judge",
        f"Judge: {verdict.winning_side} → {final:.0%}",
        agent="Judge",
        kind="verdict",
        data={
            "thesis": verdict.thesis,
            "winning_side": verdict.winning_side,
            "ml_prob": state["ml"]["prob_beat_index"],
            "final_prob": final,
            "shift": total,
            "shift_reason": verdict.shift_reason,
        },
    )
    modes = dict(state.get("modes", {}))
    modes["judge"] = mode
    v = verdict.model_dump()
    v["shock_adjustments"] = shocks
    v["total_logit_shift"] = round(total, 3)
    return {"verdict": v, "final_prob": final, "modes": modes}


RATE_UP = re.compile(
    r"(repo rate|policy rate|interest rate)s?.{0,60}(hike|hiked|raise|raised|increase|increased|up by)"
    r"|(hike|hikes|hiked|raise|raises|raised|increase|increases|increased)s?.{0,40}(repo|policy|interest) rate",
    re.I,
)
RATE_DOWN = re.compile(
    r"(repo rate|policy rate|interest rate)s?.{0,60}(cut|cuts|reduced|lowered|down by)"
    r"|(cut|cuts|reduced|lowered)s?.{0,40}(repo|policy|interest) rate",
    re.I,
)


def macro_shock_adjustments(state: DeskState) -> list[dict]:
    """Verified feed items announcing an RBI rate change shift the forecast by this stock's
    measured reaction to the 6 real RBI hikes of 2022–23 (event study), not by guesswork."""
    out = []
    accepted = [d for d in state["docs"] if d.kind == "feed" and d.status == "accepted"]
    if not accepted:
        return out
    try:
        from ..data.cache import cached
        from ..risk.portfolio import rate_hike_sensitivity

        sens = cached("rate_sens", "all", 86400, rate_hike_sensitivity)
    except DATA_ERRORS:
        log.info("rate-hike sensitivity unavailable; no macro-shock adjustment", exc_info=True)
        return out
    beta = sens.get(state["symbol"], 0.0)
    for d in accepted:
        text = f"{d.title} {d.text}"
        direction = 1 if RATE_UP.search(text) else -1 if RATE_DOWN.search(text) else 0
        if not direction:
            continue
        # beta = avg 5-day excess return after hikes (e.g. -0.012). Scale: 1% excess ~ 0.15 log-odds.
        shift = max(-0.35, min(0.35, direction * beta * 15))
        out.append(
            {
                "event": d.title[:80],
                "doc_id": d.doc_id,
                "direction": "hike" if direction > 0 else "cut",
                "historical_excess_after_hikes": round(beta, 4),
                "logit_shift": round(shift, 3),
                "reason": f"after past RBI hikes this stock moved {beta * 100:+.2f}% vs NIFTY within 5 days",
            }
        )
    return out


def verify_citations(state: DeskState) -> DeskState:
    _emit(state, "verify", "Checking every claim against its source passage", agent="Citation Verifier")
    store: EvidenceStore = state["store"]
    seen, citations, caught = set(), [], []
    all_claims = list(state["verdict"].get("key_claims", []))
    for a in state["analysts"]:
        all_claims += a.get("claims", [])
    for t in state["debate"]:
        all_claims += t.get("claims", [])
    for c in all_claims:
        key = (c["doc_id"], c["quote"][:40])
        if key in seen:
            continue
        seen.add(key)
        res = store.verify_claim(c["text"], c["doc_id"], c["quote"])
        if res["ok"]:
            p = store.get(res["pid"])
            citations.append(
                {
                    **c,
                    "doc_id": p.pid,
                    "source": p.source,
                    "tier": p.tier,
                    "url": p.url,
                    "title": p.title,
                    "published": p.published,
                    "passage": p.text,
                }
            )
        else:
            caught.append({**c, "reason": res["reason"]})
    _emit(
        state,
        "verify",
        f"{len(citations)} citations verified · {len(caught)} unsupported claims removed",
        caught=len(caught),
        kind="verify",
        data={"verified": len(citations), "caught": len(caught)},
    )
    return {"citations": citations, "hallucinations_caught": caught}


def explain(state: DeskState) -> DeskState:
    stock = get_stock(state["symbol"])
    _emit(state, "explain", "Writing the plain-language explanation", agent="Explainer")
    from ..schemas import JudgeVerdict

    exp, mode = desk.explain(
        stock.name, state["final_prob"], JudgeVerdict(**state["verdict"]), state["citations"], state.get("lang", "en"), state["run_id"]
    )
    modes = dict(state.get("modes", {}))
    modes["explainer"] = mode
    _emit(state, "done", "Analysis complete")
    return {"explanation": exp.model_dump(), "modes": modes}


def build_graph() -> CompiledStateGraph:
    g = StateGraph(DeskState)
    for name, fn in [
        ("ingest", ingest),
        ("guard", guard),
        ("research", research),
        ("debate", debate),
        ("judge", judge),
        ("verify", verify_citations),
        ("explain", explain),
    ]:
        g.add_node(name, fn)
    g.set_entry_point("ingest")
    for a, b in [
        ("ingest", "guard"),
        ("guard", "research"),
        ("research", "debate"),
        ("debate", "judge"),
        ("judge", "verify"),
        ("verify", "explain"),
    ]:
        g.add_edge(a, b)
    g.add_edge("explain", END)
    return g.compile()


GRAPH = None


def run_analysis(symbol: str, lang: str = "en", run_id: str | None = None) -> dict:
    global GRAPH
    if GRAPH is None:
        GRAPH = build_graph()
    run_id = run_id or uuid.uuid4().hex[:12]
    runtime.start_run(run_id, symbol)
    try:
        state = GRAPH.invoke({"run_id": run_id, "symbol": symbol.upper(), "lang": lang})
    except Exception as e:
        runtime.emit(run_id, {"node": "error", "msg": f"{type(e).__name__}: {e}", "ts": time.time()})
        runtime.finish_run(run_id, None)
        raise
    result = {
        "run_id": run_id,
        "symbol": symbol.upper(),
        "name": get_stock(symbol).name,
        "sector": get_stock(symbol).sector,
        "created": now_iso(),
        "ml": state["ml"],
        "sentiment": {k: v for k, v in state["sentiment"].items() if k != "items"},
        "final_prob": round(state["final_prob"], 4),
        "verdict": state["verdict"],
        "analysts": state["analysts"],
        "debate": state["debate"],
        "citations": state["citations"],
        "hallucinations_caught": state["hallucinations_caught"],
        "blocked": state["blocked"],
        "quarantined": state["quarantined"],
        "explanation": state["explanation"],
        "modes": state.get("modes", {}),
        "evidence_count": len(state["store"].passages),
        "sentiment_items": state["sentiment"].get("items", [])[:20],
        "evidence_ids": sorted({d.doc_id for d in state["docs"] if d.kind in ("news", "filing")}),
        "evidence_mix": {
            "facts": sum(1 for d in state["docs"] if d.kind == "fact" and d.status == "accepted"),
            "filings": sum(1 for d in state["docs"] if d.kind == "filing" and d.status == "accepted"),
            "news": sum(1 for d in state["docs"] if d.kind == "news" and d.status == "accepted"),
            "macro": sum(1 for d in state["docs"] if d.kind == "macro" and d.status == "accepted"),
            "feed": sum(1 for d in state["docs"] if d.kind == "feed"),
        },
        "disclosure": DISCLOSURE,
    }
    runtime.finish_run(run_id, result)
    return result
