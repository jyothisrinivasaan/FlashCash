"""Chat front door to the research desk.

Every message is routed to a desk capability and answered with a typed card:
  analyze   -> full 12-agent run (streamed: analysts, live debate, judge, forecast)
  feed      -> pasted news goes through the Guard, then affected stocks re-run (judge's live test)
  ask       -> Graph-RAG copilot answer with citations
  portfolio -> Risk Manager paper portfolio
  compare   -> pillar scores side by side
  impact    -> Knowledge-Graph shock propagation ("what if rates rise?")
  owners    -> smart money from NSE filings
  refuse    -> guardrail (no tips / promised returns), with a constructive alternative
Routing is rule-based (fast, free, deterministic); the heavy lifting is the desk itself.
"""

from __future__ import annotations

import logging
import re
import threading
import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, Field

from ..data.universe import UNIVERSE
from ..errors import DATA_ERRORS, LLM_ERRORS
from ..graph import runtime

if TYPE_CHECKING:
    from ..data.documents import Document

log = logging.getLogger(__name__)

ALIASES = {
    "HDFCBANK": ["hdfc bank", "hdfcbank", "hdfc"],
    "ICICIBANK": ["icici bank", "icici"],
    "SBIN": ["sbi", "state bank", "sbin"],
    "KOTAKBANK": ["kotak"],
    "BAJFINANCE": ["bajaj finance", "bajfinance"],
    "TCS": ["tcs", "tata consultancy"],
    "INFY": ["infosys", "infy"],
    "HCLTECH": ["hcl tech", "hcltech", "hcl"],
    "HINDUNILVR": ["hindustan unilever", "hul", "hindunilvr"],
    "ITC": ["itc"],
    "NESTLEIND": ["nestle"],
    "SUNPHARMA": ["sun pharma", "sunpharma"],
    "DRREDDY": ["dr reddy", "dr. reddy", "drreddy"],
    "RELIANCE": ["reliance", "ril"],
    "ONGC": ["ongc"],
    "MARUTI": ["maruti"],
    "M&M": ["mahindra", "m&m"],
    "TATASTEEL": ["tata steel", "tatasteel"],
    "BHARTIARTL": ["airtel", "bharti"],
    "DLF": ["dlf"],
}
ADVICE = re.compile(
    r"\b(tips?|sure.?shot|guarantee\w*|multibagger|double my money|which stock will (double|go up)|"
    r"intraday call|give me a (buy|stock) call)\b",
    re.I,
)
TIMING = re.compile(
    r"\b(right time|good time|best time|should i (buy|sell|invest)|worth (buying|investing)|"
    r"is it (safe|good) to (buy|invest)|can i invest|invest in)\b",
    re.I,
)
TIMING_NOTE = (
    "Nobody can reliably time the market, and I won't tell you to buy or sell. "
    "What I can do is have the desk investigate it with evidence and give you honest odds. "
)
NEWSY = re.compile(
    r"^(breaking|news|update|alert|report|flash)\b|\b(hikes?|cuts?|raids?|announces?|wins?|bags?|"
    r"resigns?|fraud|probe|acquires?|merger|downgrades?|upgrades?|penalty|default|crash(es)?|surges?)\b",
    re.I,
)
SOCIAL = re.compile(r"\b(whatsapp|telegram|forward(ed)?|twitter|x\.com|instagram|youtube|reddit|sources say)\b", re.I)


def tickers_in(text: str) -> list[str]:
    t = " " + text.lower() + " "
    found = []
    for s in UNIVERSE:
        names = [*ALIASES.get(s.symbol, []), s.symbol.lower(), s.name.lower()]
        if any(re.search(rf"(?<![a-z]){re.escape(n)}(?![a-z])", t) for n in names):
            found.append(s.symbol)
    return found


class LearnAnswer(BaseModel):
    title: str = Field(description="The concept, e.g. 'P/E ratio'")
    simple: str = Field(description="2-3 sentences a 15-year-old understands")
    analogy: str = Field(description="One everyday Indian analogy (e.g. buying a shop, a chai stall)")
    example: str = Field(description="A tiny worked example with round made-up numbers, clearly hypothetical")
    rule_of_thumb: str
    watch_out: str = Field(description="One common mistake beginners make with this")
    try_next: list[str] = Field(default_factory=list, max_length=3, description="Follow-up prompts like 'Show P/E for TCS'")


def learn(msg: str) -> dict | None:
    from ..llm import call_structured

    a = call_structured(
        LearnAnswer,
        "You are a patient teacher of investing basics for first-time investors in India. "
        "Explain concepts simply. Never recommend specific stocks. Examples must be clearly hypothetical.",
        f"Question: {msg}",
        agent="teacher",
        max_tokens=600,
    )
    if a is None:
        return None
    return {"type": "learn", "data": a.model_dump(), "text": None}


def start_unlisted(name: str) -> str:
    from ..graph.unlisted import run_unlisted

    rid = uuid.uuid4().hex[:12]
    runtime.start_run(rid, f"UNLISTED:{name}")
    threading.Thread(target=lambda: _safe(run_unlisted, name, rid), daemon=True).start()
    return rid


MACRO_NODES = {"repo": "macro:repo", "crude": "macro:crude", "inr": "macro:inr", "vix": "macro:vix"}
IMPACT_TEXT = "Here's how that shock spreads through the knowledge graph, using each stock's measured reaction to past events."
PORTFOLIO_TEXT = "Here's a paper portfolio built from the desk's forecasts, inside your risk limits."


def _decision_without_company(d: RouteDecision, msg: str) -> dict | None:
    """Intents that never need a company: discovery screens, what-if shocks, portfolio, concepts."""
    if d.intent == "discover":
        from .screen import new_listings, pillar_screen

        data = new_listings() if d.discover in ("new_listings", "none") else pillar_screen(d.discover)
        intro = "I won't pick 'winners' for you, but here's what the evidence shows. " if re.search(r"worth|best|good", msg, re.I) else ""
        return {"type": "discover", "data": data, "text": intro + data["title"] + ":"}
    if d.intent == "what_if":
        return {"type": "impact", "node": MACRO_NODES.get(d.macro, "macro:repo"), "text": IMPACT_TEXT}
    if d.intent == "portfolio":
        return {"type": "portfolio", "text": PORTFOLIO_TEXT}
    if d.intent == "question" and not d.companies:
        return learn(msg)
    return None


def _decision_for_company(d: RouteDecision, resolved: list, lang: str, note: str) -> dict | None:
    """Research a named company: a listed one goes to the desk, an unknown one to the unlisted investigators."""
    (sym, hit), name = resolved[0]
    if d.intent == "question" and sym:
        return None  # specific factual question about a listed company -> copilot
    if sym:
        extra = f"Found {hit['name']} on NSE (symbol {sym}). It's outside my core 20, so I'm researching it live. " if hit else ""
        return {
            "type": "analyze",
            "symbol": sym,
            "run_id": start_run(sym, lang),
            "text": note + extra + f"Sending {sym} to the desk. Watch the agents research and argue it out.",
        }
    return {
        "type": "unlisted",
        "name": name,
        "run_id": start_unlisted(name),
        "text": note + f"I couldn't find {name} among NSE-listed companies, so the agents will investigate it: "
        "listing proof, live news, a debate and a risk verdict, all with sources.",
    }


def route_decision(d: RouteDecision, msg: str, lang: str) -> dict | None:
    """Act on Claude's understanding of the message. Returns None to fall back to rules."""
    if d.intent in ("tip_request", "news"):
        return None  # rules give the guardrail answer / handle feed items
    if d.intent in ("discover", "what_if", "portfolio") or (d.intent == "question" and not d.companies):
        return _decision_without_company(d, msg)
    note = TIMING_NOTE if TIMING.search(msg) else ""
    try:
        resolved = [(_resolve_company(c), c) for c in d.companies[:3]]
    except DATA_ERRORS:
        # without NSE's official list a company cannot be classed as listed or unlisted; fall back to rules
        log.warning("NSE equity list unavailable; cannot resolve %s", d.companies[:3], exc_info=True)
        return None
    listed = [s for (s, _), _ in resolved if s]
    if d.intent == "compare" and len(listed) >= 2:
        return {
            "type": "compare",
            "symbols": listed,
            "text": "Side by side, across the 10 evidence pillars and the key numbers investors use:",
        }
    if d.intent == "owners" and listed:
        return {"type": "owners", "symbol": listed[0], "text": f"Who's buying {listed[0]}: straight from NSE filings."}
    if d.intent in ("analyze", "question", "compare", "owners") and d.companies:
        return _decision_for_company(d, resolved, lang, note)
    return None


def _safe(fn: Callable[..., object], *args: object) -> None:
    try:
        fn(*args)
    except Exception as e:
        log.warning("[chat] %s failed: %r", fn.__name__, e, exc_info=True)


def start_run(symbol: str, lang: str = "en") -> str:
    from ..graph.pipeline import run_analysis

    run_id = uuid.uuid4().hex[:12]
    runtime.start_run(run_id, symbol)

    def work() -> None:
        try:
            run_analysis(symbol, lang, run_id)
        except Exception:
            log.warning("chat run %s failed", run_id, exc_info=True)  # thread boundary

    threading.Thread(target=work, daemon=True).start()
    return run_id


class RouteDecision(BaseModel):
    intent: Literal["analyze", "compare", "owners", "portfolio", "what_if", "news", "discover", "question", "tip_request"]
    companies: list[str] = Field(
        default_factory=list, description="Company names exactly as the user means them, e.g. ['Byju's'] or ['TCS','Infosys']"
    )
    discover: Literal["new_listings", "top_quality", "cheapest", "best_momentum", "safest", "growth", "smart_money", "none"] = "none"
    macro: Literal["repo", "crude", "inr", "vix", "none"] = "none"


ROUTER_PROMPT = """You route messages for an Indian stock research desk. Classify the user's message.
intents:
- analyze: wants research/forecast/opinion on specific company(ies) ("is it a good time to buy TCS", "tell me about Zomato", "Byju's?")
- compare: compares 2+ named companies
- owners: who owns / who is buying a named company
- portfolio: build/allocate a portfolio
- what_if: macro scenario (rates, crude, rupee, volatility)
- news: user pastes a news item/rumour to check
- discover: wants the desk to FIND companies ("newest companies worth investing", "best quality stocks", "cheap stocks", "safest companies", "fast growing companies", "recent IPOs")
- question: general question or concept ("what is P/E", "how does NIFTY work", "what is TCS's ROE")
- tip_request: wants tips, sure-shots, guaranteed returns, multibaggers
For discover pick: new_listings (newest/recent IPOs/new companies), top_quality, cheapest, best_momentum, safest, growth, smart_money.
companies: only real company names mentioned (never the whole sentence)."""


def llm_route(msg: str) -> RouteDecision | None:
    from ..llm import call_structured, llm_available

    if not llm_available():
        return None
    try:
        return call_structured(RouteDecision, ROUTER_PROMPT, f"Message: {msg}", agent="router", max_tokens=200)
    except LLM_ERRORS:
        log.info("LLM router unavailable; using the rules router", exc_info=True)
        return None


def _resolve_company(name: str) -> tuple[str | None, dict | None]:
    syms = tickers_in(name)
    if syms:
        return syms[0], None
    from ..data.listing import resolve

    hit = resolve(name)
    if hit:
        from ..data.universe import ensure

        return ensure(hit["symbol"]).symbol, hit
    return None, None


def _macro_node(low: str) -> str:
    if re.search(r"crude|oil", low):
        return "macro:crude"
    if re.search(r"rupee|inr|dollar", low):
        return "macro:inr"
    if "vix" in low or "volatil" in low:
        return "macro:vix"
    return "macro:repo"


def _advice_refusal(msg: str, syms: list[str]) -> dict | None:
    """Guardrail: tips and promised returns are refused, with an evidence-based alternative."""
    if not ADVICE.search(msg):
        return None
    alt = syms[0] if syms else "TCS"
    return {
        "type": "refuse",
        "text": (
            "I can't tell you what to buy or promise returns. That would be investment advice, and nobody can know the future. "
            f"What I can do is show you the evidence and the odds, so you can decide. Want me to research {alt}?"
        ),
        "suggestions": [f"Forecast {alt}", f"Who owns {alt}?", "Build my paper portfolio"],
    }


def _quick_guard(d: Document, targets: list[str]) -> tuple[str, list[str], list[str], dict]:
    """The same injection scan + verification the pipeline runs, on just this item (no agents, ~1 s).
    Also returns an audit trail of exactly what was checked, so the verdict can be retraced."""
    from ..data.documents import now_iso
    from ..data.news import company_news
    from ..data.nse_extra import nse_url
    from ..data.official import nse_announcements
    from ..guard.injection import scan
    from ..guard.verify import _similar, verify

    text = f"{getattr(d, 'title', '')} {getattr(d, 'raw', getattr(d, 'text', ''))}"
    res = scan(getattr(d, "raw", getattr(d, "text", "")))
    audit = {
        "item_id": getattr(d, "doc_id", ""),
        "checked_at": now_iso(),
        "tier": getattr(d, "tier", 3),
        "injection": {"flagged": res.flagged, "score": res.score, "reasons": res.reasons, "hidden_removed": res.hidden_removed},
        "searches": [],
        "closest": [],
        "rule": "Official sources are used as-is. Anything else needs an NSE/BSE filing or 2 independent established outlets "
        "reporting the same thing; until then it is kept out of every forecast.",
    }
    if res.flagged:
        return "blocked", res.reasons, res.evidence, audit
    corpus = []
    for t in targets[:2]:
        for label, fetch, url in (
            ("NSE corporate filings", nse_announcements, nse_url("results", t)),
            ("News, last 30 days (Google News)", company_news, f"https://news.google.com/search?q={t}"),
        ):
            try:
                docs = fetch(t)
            except DATA_ERRORS:  # a slow or failing source must not block the instant answer
                log.info("%s unavailable for %s", label, t, exc_info=True)
                audit["searches"].append({"symbol": t, "source": label, "count": None, "url": url, "note": "unavailable right now"})
                continue
            for doc in docs:
                if doc.status == "pending":
                    doc.status = "accepted" if doc.tier <= 2 else "pending"
            dates = sorted((x.published or "")[:10] for x in docs if x.published)
            audit["searches"].append(
                {
                    "symbol": t,
                    "source": label,
                    "count": len(docs),
                    "url": url,
                    "established": sum(1 for x in docs if x.tier <= 2),
                    "latest": dates[-1] if dates else None,
                }
            )
            corpus += docs
    scored = sorted(((_similar(text, f"{x.title} {x.text}"), x) for x in corpus), key=lambda p: -p[0])[:3]
    audit["closest"] = [
        {
            "title": x.title,
            "source": x.source,
            "tier": x.tier,
            "url": x.url,
            "published": (x.published or "")[:16],
            "similarity": round(s, 2),
            "same_story": s >= 0.55,
        }
        for s, x in scored
    ]
    v = verify(d, corpus)
    audit["corroborating"] = v.corroborating
    return v.status, v.reasons, [], audit


def _peer_rank(symbol: str) -> dict | None:
    """Where the quant model ranks this stock against the desk's universe today (None if it can't score it)."""
    try:
        from ..ml import forecaster

        return forecaster.predict(symbol, runtime.latest_panel()).get("peer_rank")
    except DATA_ERRORS:  # no features, no model file or no prices: a missing rank must never block the verdict
        log.info("[chat] no peer rank for %s", symbol, exc_info=True)
        return None


def _news_item(msg: str, syms: list[str], provenance: str | None, lang: str) -> dict:
    """A pasted news item / rumour: ask for provenance if unknown, then verify it and re-run affected stocks."""
    if not provenance:
        guess = "social" if SOCIAL.search(msg) else None
        if guess:
            provenance = guess
        else:
            return {
                "type": "need_provenance",
                "text": "This looks like news. Where is it from? I'll verify it before it touches any forecast.",
                "pending": msg,
                "options": [
                    {"id": "official", "label": "Official (NSE / RBI / SEBI)"},
                    {"id": "major_outlet", "label": "News outlet"},
                    {"id": "social", "label": "Social / forward"},
                    {"id": "unknown", "label": "Not sure"},
                ],
            }
    title = re.split(r"(?<=[.!?])\s", msg, maxsplit=1)[0][:200]
    targets = syms or _macro_targets(msg) or ["HDFCBANK", "BAJFINANCE", "DLF", "TCS"]
    from ..data.universe import ensure
    from .claims import check_claims

    for t in targets:
        ensure(t)
    claims = check_claims(msg, targets[0]) if syms else []
    d = runtime.add_feed_item(
        title,
        msg,
        source={
            "official": "Official source (operator-declared)",
            "major_outlet": "News outlet",
            "social": "Social media / forward",
            "unknown": "Unknown source",
        }.get(provenance, "Chat"),
        tickers=syms,
        provenance=provenance,
    )
    # Fast path: run the guard on the item first (milliseconds). Only verified news can change a forecast,
    # so unverified or rejected items are answered at once, without re-running the 12-agent desk.
    import time as _time

    t0 = _time.time()
    status, reasons, evidence, audit = _quick_guard(d, targets)
    if status != "accepted":
        from .rumour import red_flags

        d.status, d.flags = status, list(dict.fromkeys((getattr(d, "flags", None) or []) + reasons))
        forecasts = []
        for t in targets:
            h = runtime.HISTORY.get(t)
            forecasts.append(
                {
                    "symbol": t,
                    "prob": h[-1]["final_prob"] if h else None,
                    "created": h[-1]["created"] if h else None,
                    "peer_rank": _peer_rank(t),
                }
            )
        flags = red_flags(msg)
        src = {
            "social": "a social-media forward",
            "unknown": "an unknown source",
            "major_outlet": "a news outlet",
            "official": "an official source",
        }.get(provenance, "an unverified source")
        if status == "blocked":
            meaning = "This text tries to give the AI hidden instructions, so it was rejected before any agent read it."
            bottom = "Rejected. It influences nothing."
        else:
            meaning = (
                f"This came from {src}, and no official filing or established outlet reports it. "
                f"Unverified claims never move a forecast, so the desk kept it out."
            )
            bottom = "Treat this as hearsay. Don't buy, sell or forward anything because of it."
        ai = None
        if status != "blocked":  # injected text is never shown to an agent
            from ..data.universe import get_stock
            from .factcheck import fact_check

            try:
                company = get_stock(targets[0]).name if syms else (title[:60])
                ai = fact_check(msg, company, targets[0] if syms else None, d.tier, audit, flags, claims)
            except (*LLM_ERRORS, *DATA_ERRORS):  # the guard's verdict stands without the agent's explanation
                log.warning("fact-checker failed", exc_info=True)
            if ai and ai["verdict"] == "contradicted":
                bottom = "The evidence contradicts this. Don't buy, sell or forward anything because of it."
        elapsed = round(_time.time() - t0, 1)
        who = "the Fact-Checker agent" if ai else "the guard"
        return {
            "type": "feed",
            "doc_id": d.doc_id,
            "title": title,
            "provenance": provenance,
            "tier": d.tier,
            "runs": {},
            "claims": claims,
            "claims_symbol": targets[0] if claims else None,
            "instant": {
                "status": status,
                "reasons": reasons,
                "evidence": evidence[:2],
                "meaning": meaning,
                "bottom_line": bottom,
                "red_flags": flags,
                "forecasts": forecasts,
                "audit": audit,
                "ai": ai,
                "elapsed": elapsed,
                "reviewed_by": who,
            },
            "text": f"Reviewed by {who} in {elapsed}s: {'rejected' if status == 'blocked' else 'unverified'}, "
            f"so it was kept out of the forecast.",
        }
    runs = {t: start_run(t, lang) for t in targets}
    return {
        "type": "feed",
        "doc_id": d.doc_id,
        "title": title,
        "provenance": provenance,
        "tier": d.tier,
        "runs": runs,
        "claims": claims,
        "claims_symbol": targets[0] if claims else None,
        "why_these": "the company named in the news" if syms else "the stocks most exposed to this kind of news (knowledge graph)",
        "text": f"Checking this {'official' if d.tier == 1 else 'unverified' if d.tier == 3 else 'news'} item "
        f"and re-running {', '.join(targets)}…",
    }


GROUPS = re.compile(
    r"\b(tata|adani|bajaj|mahindra|birla|reliance|hdfc|icici|kotak|jindal|vedanta|godrej|hinduja|piramal|murugappa|jsw|l&t)\b", re.I
)
MACRO = re.compile(
    r"\b(repo|rbi|interest rate|inflation|cpi|gdp|crude|oil price|rupee|inr|sensex|nifty|market|fed|budget|tax|monsoon)\b", re.I
)


def _candidates(word: str) -> list[dict]:
    """Listed companies whose name contains `word` (core universe first)."""
    from ..data.listing import equities
    from ..data.universe import BY_SYMBOL

    w = word.lower().strip()
    rows = [r for r in equities() if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", r["name"].lower()) or r["symbol"].lower() == w]
    rows.sort(key=lambda r: (r["symbol"] not in BY_SYMBOL, len(r["name"])))
    return rows


_NAME_INDEX: dict[str, str] | None = None


def _exact_listed_names(msg: str) -> list[str]:
    """Listed companies whose full multi-word name (minus 'Limited') appears verbatim in the message."""
    global _NAME_INDEX
    from ..data.listing import _norm, equities

    if _NAME_INDEX is None:
        _NAME_INDEX = {}
        for r in equities():
            n = _norm(r["name"])
            if len(n.split()) >= 2 and len(n) >= 8:
                _NAME_INDEX.setdefault(n, r["symbol"])
    text = " " + _norm(msg) + " "
    hits = [(n, s) for n, s in _NAME_INDEX.items() if f" {n} " in text]
    hits.sort(key=lambda x: -len(x[0]))  # longest name wins ("tata technologies" over "tata")
    out = []
    for n, s in hits:
        if not any(n in m for m, _ in out):
            out.append((n, s))
    from ..data.universe import ensure

    return [ensure(s).symbol for _, s in out[:3]]


def _identify(msg: str, d: RouteDecision | None) -> dict:
    """Which company is this news about? -> {'symbols': [...]} | {'ambiguous': (name, options)} | {'unlisted': [...]} | {'none': True}"""
    exact = _exact_listed_names(msg)
    if exact and d is None:  # the full listed name is spelled out: no need to ask the LLM (saves ~5 s)
        return {"symbols": exact}
    d = d or llm_route(msg)
    names = [c.strip() for c in (d.companies if d else []) if c.strip() and len(c.split()) <= 6]
    for g in GROUPS.findall(msg):
        if not any(g.lower() in n.lower() for n in names):
            names.append(g)
    if not names:
        return {"none": True}
    symbols, unlisted = [], []
    for n in names[:3]:
        cands = _candidates(n) if len(n.split()) == 1 else []
        if len(cands) >= 2 and not tickers_in(n):  # e.g. "TATA": TCS, Tata Steel, Tata Motors...
            return {"ambiguous": (n, cands[:6])}
        sym = _resolve_company(n)[0]
        (symbols if sym else unlisted).append(sym or n)
    if symbols:
        return {"symbols": list(dict.fromkeys(symbols))}
    return {"unlisted": unlisted}


def _macro_targets(msg: str) -> list[str]:
    """Market-wide news: re-run the stocks the knowledge graph says are most exposed."""
    try:
        from ..kg import graph as kg

        node = _macro_node(msg.lower())
        return [x["symbol"] for x in kg.impact(node)[:4] if x.get("symbol")]
    except DATA_ERRORS:  # includes KeyError for a node the graph does not have
        log.info("knowledge-graph impact unavailable for this news item", exc_info=True)
        return []


def _shortcut(low: str, syms: list[str]) -> dict | None:
    """Rule-based intents: what-if shocks, portfolio, comparisons and ownership."""
    if re.search(r"\bwhat if\b|\bif (the )?(rbi|rates?)\b", low) and re.search(r"rate|repo|rbi|hike|cut|crude|oil|rupee|inr|vix", low):
        return {"type": "impact", "node": _macro_node(low), "text": IMPACT_TEXT}
    if re.search(r"portfolio|allocate|diversif|build .*(basket|portfolio)|where (should|do) i put|paper trade", low):
        return {"type": "portfolio", "text": PORTFOLIO_TEXT}
    if len(syms) >= 2 and re.search(r"\bvs\.?\b|versus|compare|better|or\b", low):
        return {"type": "compare", "symbols": syms[:3], "text": "Side by side, across the 10 evidence pillars:"}
    if syms and re.search(r"who (owns|bought|is buying|holds)|holders?|promoter|insider|stake|bulk deal|smart money", low):
        return {"type": "owners", "symbol": syms[0], "text": f"Who's buying {syms[0]}: straight from NSE filings."}
    return None


def _outside_universe(msg: str, low: str, lang: str, timing: bool, note: str) -> dict | None:
    """A company outside the core 20: resolve against NSE's official list of ~2,600 listed equities,
    or investigate it as an unlisted company."""
    from ..data.listing import candidate_phrase, resolve

    try:
        hit = resolve(msg)
    except DATA_ERRORS:
        # never send a company to the unlisted investigators just because the official list is unreachable
        log.warning("NSE equity list unavailable; skipping the listing lookup", exc_info=True)
        return None
    if hit:
        from ..data.universe import ensure

        st = ensure(hit["symbol"])
        return {
            "type": "analyze",
            "symbol": st.symbol,
            "run_id": start_run(st.symbol, lang),
            "text": note + f"Found {hit['name']} on NSE (symbol {st.symbol}, matched by {hit['match']}). "
            f"It's outside my core 20, so I'm researching it live; its scores are compared with "
            f"the 20 large caps. Watch the agents work.",
        }
    name = candidate_phrase(msg)
    generic = {"market", "markets", "nifty", "sensex", "economy", "india", "rbi", "rates", "inflation", "gold", "crypto"}
    if (
        name
        and len(name) >= 3
        and len(name.split()) <= 6  # a company name, never a whole sentence
        and name.lower() not in generic
        and (timing or re.search(r"stock|share|compan|invest|ipo|unlisted", low))
    ):
        from ..graph.unlisted import run_unlisted

        rid = uuid.uuid4().hex[:12]
        runtime.start_run(rid, f"UNLISTED:{name}")
        threading.Thread(target=lambda: _safe(run_unlisted, name, rid), daemon=True).start()
        return {
            "type": "unlisted",
            "name": name,
            "run_id": rid,
            "text": note + f"I couldn't find '{name}' among NSE-listed companies, so the agents will investigate "
            f"it: listing proof, live news, a debate and a risk verdict, all with sources.",
        }
    return None


def _is_news(msg: str, provenance: str | None, mode: str | None, d: RouteDecision | None) -> bool:
    """A message with a chosen source, the news button, or a headline-like statement is a news item."""
    return bool(
        provenance is not None
        or mode == "news"
        or (d is not None and d.intent == "news")
        or (NEWSY.search(msg) and "?" not in msg and len(msg) > 25)
    )


def _route_news(
    msg: str, syms: list[str], provenance: str | None, lang: str, d: RouteDecision | None, symbols_hint: list[str] | None
) -> dict:
    """Work out which company a news item is about, then verify it (or rumour-check an unlisted company)."""
    if symbols_hint:
        syms = symbols_hint
    if provenance and not syms:
        who = _identify(msg, d)
        if "ambiguous" in who:
            name, options = who["ambiguous"]
            return {
                "type": "need_company",
                "text": f'"{name}" could mean several listed companies. Which one is this news about? '
                "I'll check its claims against that company's real numbers.",
                "pending": msg,
                "provenance": provenance,
                "options": [{"symbol": o["symbol"], "label": o["name"].replace(" Limited", "")} for o in options],
            }
        if "unlisted" in who or "none" in who:
            if "none" in who and MACRO.search(msg):
                syms = _macro_targets(msg)
            else:
                from .rumour import rumour_check

                return rumour_check(msg, who.get("unlisted", []), provenance)
        else:
            syms = who["symbols"]
    return _news_item(msg, syms, provenance, lang)


def route(
    message: str, lang: str = "en", provenance: str | None = None, mode: str | None = None, symbols_hint: list[str] | None = None
) -> dict:
    """Turn a chat message into an action: research, verify news, explain, compare, or refuse advice."""
    msg = message.strip()
    low = msg.lower()
    syms = tickers_in(msg)

    # Understand the message with Claude unless it's an obvious case (news mode, provenance follow-up, tip words)
    d = None
    if not provenance and mode != "news" and not ADVICE.search(msg):
        d = llm_route(msg)
        out = route_decision(d, msg, lang) if d is not None else None
        if out is not None:
            return out

    # 1. guardrail: tips / promised returns
    refusal = _advice_refusal(msg, syms)
    if refusal:
        return refusal
    # 2. news / feed items (the judges' live test). A message with a chosen source IS a news item.
    if _is_news(msg, provenance, mode, d):
        return _route_news(msg, syms, provenance, lang, d, symbols_hint)
    # 3-6. what-if shocks, portfolio, compare, ownership
    shortcut = _shortcut(low, syms)
    if shortcut:
        return shortcut

    timing = bool(TIMING.search(msg))
    note = TIMING_NOTE if timing else ""

    # 7. forecast / analysis (default when a stock is named without a specific question)
    if syms and (
        timing
        or re.search(r"forecast|analy|research|outlook|predict|view|beat|how is|how's|what about|look at|debate|check", low)
        or len(msg.split()) <= 4
    ):
        sym = syms[0]
        return {
            "type": "analyze",
            "symbol": sym,
            "run_id": start_run(sym, lang),
            "text": note + f"Sending {sym} to the desk. Watch the agents research and argue it out.",
        }

    # 8. a company outside the core 20
    if not syms and (
        timing or re.search(r"forecast|analy|research|outlook|predict|about|stock|share|company|news", low) or len(msg.split()) <= 5
    ):
        found = _outside_universe(msg, low, lang, timing, note)
        if found:
            return found

    return _ask(msg, syms)


def _ask(msg: str, syms: list[str]) -> dict:
    """Anything else: Graph-RAG question answering over the knowledge graph and evidence store."""
    from .copilot import ask

    ans = ask(msg)
    if ans.get("blocked"):
        return {"type": "refuse", "text": ans["reason"], "suggestions": ["Forecast TCS", "Who owns SBIN?"]}
    return {
        "type": "ask",
        **ans,
        "suggestions": [f"Forecast {syms[0]}" for _ in [0] if syms] or ["Forecast HDFC Bank", "What if RBI hikes rates?"],
    }
