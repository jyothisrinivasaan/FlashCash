"""Investigation of a company that is NOT listed on NSE (e.g. a private or delisted company).

There is no price, so there is no 'beat NIFTY' probability. Instead the desk proves the listing
status from NSE's official list, gathers and verifies live news, debates it, and gives a
risk-level verdict with citations. Streamed with the same progress events as listed stocks.
"""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor

from ..agents.desk import SYSTEM_BASE, _claims_from, evidence_block
from ..config import DISCLOSURE
from ..data.documents import TIER_OFFICIAL, Document, make_doc_id, now_iso
from ..data.listing import EQUITY_LIST_URL, equities
from ..data.news import search_news
from ..errors import DATA_ERRORS
from ..guard.injection import scan
from ..guard.verify import verify
from ..llm import call_structured, llm_available
from ..ml.sentiment import aggregate
from ..retrieval.store import EvidenceStore
from ..schemas import DebateTurn, UnlistedVerdict
from . import runtime

log = logging.getLogger(__name__)

UNLISTED_RISKS = (
    "Unlisted shares trade off-exchange (pre-IPO / grey market): no exchange price, wide buy-sell gaps, "
    "hard to sell, little regulatory disclosure, and no investor protection of a stock exchange."
)


def _emit(run_id: str, node: str, msg: str, **extra: object) -> None:
    runtime.emit(run_id, {"node": node, "msg": msg, "ts": time.time(), **extra})


def run_unlisted(name: str, run_id: str) -> dict:
    runtime.start_run(run_id, f"UNLISTED:{name}")
    try:
        result = _run(name, run_id)
        runtime.finish_run(run_id, result)
        return result
    except Exception as e:
        _emit(run_id, "error", f"{type(e).__name__}: {e}")
        runtime.finish_run(run_id, None)
        raise


def _news_fallback(name: str) -> list[Document]:
    """Retry without exact-phrase quotes and with a one-year window."""
    from ..data.news import _clean, _parse, cached, quote_plus, tier_for

    news: list[Document] = []
    url = "https://news.google.com/rss/search?q=" + quote_plus(f"{name} company when:365d") + "&hl=en-IN&gl=IN&ceid=IN:en"
    for e in cached("news", url, 1800, lambda: _parse(url))[:30]:
        outlet = (e.get("source") or {}).get("title", "") if isinstance(e.get("source"), dict) else ""
        t = _clean(e.get("title", ""))
        news.append(
            Document(
                doc_id=make_doc_id("news", e.get("link", ""), t),
                kind="news",
                title=t,
                text=t,
                source=outlet or "Google News",
                url=e.get("link", ""),
                published=e.get("published", ""),
                tier=tier_for("", outlet),
            )
        )
    return news


def _guard_news(news: list[Document], docs: list[Document]) -> tuple[list[dict], list[dict]]:
    """Block injected items, then quarantine unverified material claims."""
    blocked, quarantined = [], []
    for d in news:
        res = scan(d.text)
        d.text = res.clean_text
        if res.flagged:
            d.status, d.flags = "blocked", res.reasons
            blocked.append({"doc_id": d.doc_id, "title": d.title, "reasons": res.reasons})
    for d in news:
        if d.status == "blocked":
            continue
        v = verify(d, docs)
        d.status, d.flags = v.status, v.reasons
        if v.status == "quarantined":
            quarantined.append({"doc_id": d.doc_id, "title": d.title, "source": d.source, "reasons": v.reasons})
    return blocked, quarantined


def _judge(name: str, ctx: str, debate: list[DebateTurn], run_id: str, proof_text: str) -> UnlistedVerdict:
    """Risk verdict from the LLM judge, or a conservative rule-based verdict when no model is available."""
    tr = "\n".join(f"{t.position.upper()} (strength {t.strength}): {t.argument}" for t in debate)
    verdict = None
    if llm_available():
        verdict = call_structured(
            UnlistedVerdict,
            SYSTEM_BASE + "\nYou are the JUDGE. Rate the risk for a first-time "
            "investor and the quality of the evidence. Do not give buy/sell advice.",
            f"{ctx}\n\nDebate:\n{tr}",
            agent="judge_unlisted",
            run_id=run_id,
            tier="strong",
            max_tokens=900,
        )
    if verdict is None:
        verdict = UnlistedVerdict(
            headline=f"{name} is not listed on the NSE, so its shares can't be bought on the exchange.",
            thesis=f"{proof_text} {UNLISTED_RISKS}",
            risk_level="very_high",
            evidence_quality="thin",
            winning_side="bear",
            can_retail_buy_on_exchange=False,
            key_claims=[],
        )
    return verdict


def _verify_citations(debate: list[DebateTurn], verdict: UnlistedVerdict, store: EvidenceStore) -> tuple[list[dict], list[dict]]:
    """Keep only claims whose quote is found in the cited passage; report the rest as caught."""
    citations, caught, seen = [], [], set()
    for c in [c for t in debate for c in t.claims] + list(verdict.key_claims):
        k = (c.doc_id, c.quote[:40])
        if k in seen:
            continue
        seen.add(k)
        r = store.verify_claim(c.text, c.doc_id, c.quote)
        if r["ok"]:
            p = store.get(r["pid"])
            citations.append(
                {
                    **c.model_dump(),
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
            caught.append({**c.model_dump(), "reason": r["reason"]})
    return citations, caught


def _run(name: str, run_id: str) -> dict:
    # ---- 1. proof of listing status (tier 1)
    _emit(run_id, "ingest", "Fact-Checker: checking NSE's official list of listed companies", agent="Fact-Checker", tool="nse_equity_list")
    eq = equities()
    proof_text = (
        f"'{name}' does not appear among the {len(eq):,} companies in NSE's official list of listed equities "
        f"(EQUITY_L.csv, checked {now_iso()[:10]}). Its shares cannot be bought on the NSE."
    )
    proof = Document(
        doc_id=make_doc_id("proof", name, now_iso()[:10]),
        kind="fact",
        title=f"NSE listing check: {name}",
        text=proof_text,
        source="NSE official equity list",
        url=EQUITY_LIST_URL,
        published=now_iso(),
        tier=TIER_OFFICIAL,
        status="accepted",
    )
    _emit(
        run_id, "ingest", proof_text, agent="Fact-Checker", kind="proof", data={"checked": len(eq), "listed": False, "url": EQUITY_LIST_URL}
    )

    # ---- 2. live news search
    _emit(
        run_id,
        "ingest",
        f"News & Sentiment Analyst: searching the last 90 days of news for '{name}'",
        agent="News & Sentiment Analyst",
        tool="search_news",
    )
    try:
        news = search_news(name, limit=30)
        if not news:  # retry without exact-phrase quotes and with a longer window
            news = _news_fallback(name)
    except DATA_ERRORS as e:
        log.info("news search for %r unavailable: %r", name, e)
        _emit(run_id, "ingest", f"News search unavailable ({type(e).__name__})", level="warn")
        news = []
    _emit(
        run_id,
        "ingest",
        f"{len(news)} news items found"
        if news
        else f"No news found for '{name}' in the last year. That itself is a signal: very little public information.",
        agent="News & Sentiment Analyst",
    )

    # ---- 3. guard
    _emit(run_id, "guard", "Scanning for injection, verifying sources, checking hype", agent="Fact-Checker")
    docs = [proof, *news]
    blocked, quarantined = _guard_news(news, docs)
    accepted = [d for d in docs if d.status == "accepted"]
    _emit(
        run_id,
        "guard",
        f"{len(accepted)} accepted · {len(quarantined)} quarantined · {len(blocked)} blocked",
        kind="guard",
        data={
            "accepted": len(accepted),
            "quarantined": [q["title"] for q in quarantined][:5],
            "blocked": [{"title": b["title"], "reasons": b["reasons"]} for b in blocked][:5],
        },
    )

    # ---- 4. sentiment (FinBERT) on verified + quarantined news, so the user sees the whole picture
    sent = aggregate(
        [
            {
                "text": d.title,
                "published": d.published,
                "doc_id": d.doc_id,
                "title": d.title,
                "source": d.source,
                "url": d.url,
                "tier": d.tier,
            }
            for d in news
            if d.status != "blocked"
        ]
    )
    status_of = {d.doc_id: d.status for d in news}
    for it in sent["items"]:
        it["status"] = status_of.get(it["doc_id"], "accepted")
    _emit(
        run_id,
        "research",
        f"Sentiment {sent['score']:+.2f} from {sent['n']} headlines ({sent['model']})",
        agent="News & Sentiment Analyst",
        kind="analyst",
        data={
            "agent": "News & Sentiment Analyst",
            "kind": "news",
            "stance": "bullish" if sent["score"] > 0.15 else "bearish" if sent["score"] < -0.15 else "neutral",
            "strength": min(4, 1 + len(accepted) // 6),
            "summary": f"{sent['positive']} positive, {sent['negative']} negative, {sent['neutral']} neutral headlines.",
        },
    )

    store = EvidenceStore()
    store.add(docs)
    passages = [p for p in store.passages.values() if p.kind == "fact"] + store.search(name, k=12, kinds={"news"})

    # ---- 5. debate (1 round, parallel)
    ctx = (
        f"Company: {name} (NOT listed on NSE: see the NSE listing-check passage). Question: should a first-time "
        f"investor in India consider putting money in this company's shares? Judge the evidence and the risks. "
        f"Context: {UNLISTED_RISKS}\n\nEvidence:\n{evidence_block(passages)}"
    )
    roles = {
        "bull": "the BULL: the strongest evidence-based case for the company and its prospects",
        "bear": "the BEAR: the strongest evidence-based case against investing",
        "skeptic": "the SKEPTIC: attack weak or unverified evidence on both sides",
    }

    def turn(pos: str) -> DebateTurn:
        _emit(run_id, "debate", f"Round 1: {pos} argues", agent=pos.capitalize())
        t = None
        if llm_available():
            t = call_structured(
                DebateTurn, SYSTEM_BASE + f"\nYou are {roles[pos]}.", ctx, agent=f"{pos}_unlisted", run_id=run_id, max_tokens=700
            )
        if t is None:
            t = DebateTurn(
                position=pos,
                argument={
                    "bull": "Supportive headlines exist but must be verified.",
                    "bear": "The company is not listed, so shares are illiquid and opaque.",
                    "skeptic": "Much of the news comes from unverified outlets.",
                }[pos],
                claims=_claims_from(passages, 1 if pos == "bull" else -1, 2),
                strength=1,
            )
        t.position = pos  # type: ignore[assignment]
        _emit(
            run_id,
            "debate",
            f"{pos.capitalize()}: {t.argument[:90]}…",
            agent=pos.capitalize(),
            kind="debate",
            data={"position": pos, "round": 1, "argument": t.argument, "strength": t.strength, "rebuttals": t.rebuttals},
        )
        return t

    with ThreadPoolExecutor(max_workers=3) as pool:
        debate = list(pool.map(turn, ("bull", "bear", "skeptic")))

    # ---- 6. judge
    _emit(run_id, "judge", "Judge weighing the evidence", agent="Judge")
    verdict = _judge(name, ctx, debate, run_id, proof_text)
    _emit(
        run_id,
        "judge",
        f"Judge: risk {verdict.risk_level.replace('_', ' ')}, evidence {verdict.evidence_quality}",
        agent="Judge",
        kind="verdict",
        data=verdict.model_dump(),
    )

    # ---- 7. verify citations
    _emit(run_id, "verify", "Checking every claim against its source", agent="Citation Verifier")
    citations, caught = _verify_citations(debate, verdict, store)
    _emit(
        run_id,
        "verify",
        f"{len(citations)} citations verified · {len(caught)} unsupported claims removed",
        kind="verify",
        data={"verified": len(citations), "caught": len(caught)},
    )
    _emit(run_id, "done", "Investigation complete")
    return {
        "kind": "unlisted",
        "run_id": run_id,
        "symbol": f"UNLISTED:{name}",
        "name": name,
        "created": now_iso(),
        "listing_proof": {"text": proof_text, "checked": len(eq), "url": EQUITY_LIST_URL},
        "sentiment": {k: v for k, v in sent.items() if k != "items"},
        "news": sent["items"][:20],
        "debate": [t.model_dump() | {"round": 1} for t in debate],
        "verdict": verdict.model_dump(),
        "citations": citations,
        "hallucinations_caught": caught,
        "blocked": blocked,
        "quarantined": quarantined,
        "unlisted_risks": UNLISTED_RISKS,
        "disclosure": DISCLOSURE,
    }
