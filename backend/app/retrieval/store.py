"""Evidence store: passages with stable ids, hybrid search (BM25 now; dense + RRF when
sentence-transformers is available), and citation verification."""

from __future__ import annotations

import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi
from rapidfuzz import fuzz

from ..data.documents import Document

WORD = re.compile(r"[a-z0-9₹%.]+")


def _tok(s: str) -> list[str]:
    return WORD.findall(s.lower())


@dataclass
class Passage:
    pid: str  # "<doc_id>#p<n>"
    doc_id: str
    text: str
    title: str
    source: str
    url: str
    tier: int
    published: str
    tickers: list[str]
    kind: str = "news"

    def to_dict(self) -> dict:
        return self.__dict__.copy()


def chunk(doc: Document, max_words: int = 120) -> list[Passage]:
    words = doc.text.split()
    if not words:
        words = doc.title.split()
    out = []
    for i in range(0, len(words), max_words):
        out.append(
            Passage(
                pid=f"{doc.doc_id}#p{i // max_words}",
                doc_id=doc.doc_id,
                text=" ".join(words[i : i + max_words]),
                title=doc.title,
                source=doc.source,
                url=doc.url,
                tier=doc.tier,
                published=doc.published,
                tickers=doc.tickers,
                kind=doc.kind,
            )
        )
    return out


class EvidenceStore:
    def __init__(self) -> None:
        self.passages: dict[str, Passage] = {}
        self._bm25: BM25Okapi | None = None
        self._order: list[str] = []
        self._dense = None

    def add(self, docs: list[Document]) -> None:
        for d in docs:
            if d.status != "accepted":
                continue  # only verified evidence reaches the agents
            for p in chunk(d):
                self.passages[p.pid] = p
        self._bm25 = None

    def _index(self) -> None:
        self._order = list(self.passages)
        corpus = [_tok(self.passages[k].title + " " + self.passages[k].text) or ["_"] for k in self._order]
        self._bm25 = BM25Okapi(corpus) if corpus else None

    def mixed(self, fact_query: str, news_query: str, ticker: str | None, k_facts: int = 6, k_other: int = 6) -> list[Passage]:
        """Balanced evidence: computed fact cards (numbers) + filings/news/feed (events)."""
        facts = self.search(fact_query, k=k_facts, ticker=ticker, kinds={"fact"})
        other = self.search(news_query, k=k_other, ticker=ticker, kinds={"news", "filing", "feed", "macro"})
        feed = [p for p in self.passages.values() if p.kind == "feed" and p not in other]
        return facts + other + feed[:3]

    def search(self, query: str, k: int = 8, ticker: str | None = None, kinds: set[str] | None = None) -> list[Passage]:
        if self._bm25 is None:
            self._index()
        if not self._bm25:
            return []
        scores = self._bm25.get_scores(_tok(query))
        ranked = sorted(zip(self._order, scores, strict=False), key=lambda x: x[1], reverse=True)
        out = []
        for pid, _s in ranked:
            p = self.passages[pid]
            if ticker and p.tickers and ticker not in p.tickers:
                continue
            if kinds and p.kind not in kinds:
                continue
            out.append(p)
            if len(out) >= k:
                break
        # official sources first among equals: tier boosts ordering stability
        return sorted(out, key=lambda p: p.tier)

    def get(self, pid: str) -> Passage | None:
        if pid in self.passages:
            return self.passages[pid]
        # allow bare doc_id
        for _k, p in self.passages.items():
            if p.doc_id == pid:
                return p
        return None

    # ---- citation verification -------------------------------------------------
    def verify_claim(self, text: str, pid: str, quote: str) -> dict:
        """Quote must exist in the cited passage; numbers in the claim must appear there."""
        p = self.get(pid)
        if p is None:
            return {"ok": False, "reason": "cited passage does not exist"}
        hay = f"{p.title} {p.text} {p.published} {p.source}"
        q_score = fuzz.partial_ratio(quote.lower(), hay.lower()) if quote else 0
        if q_score < 85:
            return {"ok": False, "reason": f"quote not found in source (match {q_score}%)", "pid": p.pid}
        nums = re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))
        hay_n = hay.replace(",", "")
        hay_nums = set(re.findall(r"\d+(?:\.\d+)?", hay_n))
        # dates may be written differently (17 Nov 2026 vs 2026-11-17): accept day/month/year parts of any date in the source
        for y, mth, d in re.findall(r"(\d{4})-(\d{2})-(\d{2})", hay_n):
            hay_nums |= {y, str(int(mth)), str(int(d)), mth, d}
        missing = [n for n in nums if n not in hay_nums and len(n) > 1]
        if missing:
            return {"ok": False, "reason": f"numbers not in source: {', '.join(missing[:3])}", "pid": p.pid}
        return {"ok": True, "pid": p.pid, "match": q_score}
