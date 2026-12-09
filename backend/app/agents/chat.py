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
from typing import Literal

from pydantic import BaseModel, Field

from ..data.universe import UNIVERSE
from ..graph import runtime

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
    resolved = [(_resolve_company(c), c) for c in d.companies[:3]]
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
        log.debug("_safe: degraded gracefully", exc_info=True)
        import traceback

        print(f"[chat] {fn.__name__} failed: {e!r}\n{traceback.format_exc()}")


def start_run(symbol: str, lang: str = "en") -> str:
    from ..graph.pipeline import run_analysis

    run_id = uuid.uuid4().hex[:12]
    runtime.start_run(run_id, symbol)

    def work() -> None:
        try:
            run_analysis(symbol, lang, run_id)
        except Exception as e:
            log.debug("work: degraded gracefully", exc_info=True)
            print(f"[chat run {run_id}] failed: {e!r}")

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
    except Exception:
        log.debug("llm_route: degraded gracefully", exc_info=True)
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
    targets = syms or sorted(runtime.HISTORY)[:4] or ["HDFCBANK", "BAJFINANCE", "DLF", "TCS"]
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
    runs = {t: start_run(t, lang) for t in targets}
    return {
        "type": "feed",
        "doc_id": d.doc_id,
        "title": title,
        "provenance": provenance,
        "tier": d.tier,
        "runs": runs,
        "text": f"Checking this {'official' if d.tier == 1 else 'unverified' if d.tier == 3 else 'news'} item "
        f"and re-running {', '.join(targets)}…",
    }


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

    hit = resolve(msg)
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
    if name and len(name) >= 3 and name.lower() not in generic and (timing or re.search(r"stock|share|compan|invest|ipo|unlisted", low)):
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


def route(message: str, lang: str = "en", provenance: str | None = None, mode: str | None = None) -> dict:
    """Turn a chat message into an action: research, verify news, explain, compare, or refuse advice."""
    msg = message.strip()
    low = msg.lower()
    syms = tickers_in(msg)

    # Understand the message with Claude unless it's an obvious case (news mode, provenance follow-up, tip words)
    if not provenance and mode != "news" and not ADVICE.search(msg):
        d = llm_route(msg)
        out = route_decision(d, msg, lang) if d is not None else None
        if out is not None:
            return out

    # 1. guardrail: tips / promised returns
    refusal = _advice_refusal(msg, syms)
    if refusal:
        return refusal
    # 2. news / feed items (the judges' live test)
    if mode == "news" or (NEWSY.search(msg) and "?" not in msg and len(msg) > 25):
        return _news_item(msg, syms, provenance, lang)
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
