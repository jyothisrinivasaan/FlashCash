"""'Ask the Desk' Graph-RAG copilot.

Question -> safety validator -> entity linking -> KG lookup + fact-card search -> LLM
(or offline extractive answer) -> answer + numbered citations + confidence.
"""

from __future__ import annotations

import logging
import re

from pydantic import BaseModel, Field

from ..data.documents import Document
from ..errors import DATA_ERRORS
from ..guard.injection import scan, spotlight
from ..kg import graph as kg
from ..llm import call_structured, llm_available
from ..metrics.engine import compute_cached, fact_documents
from ..retrieval.store import EvidenceStore

log = logging.getLogger(__name__)

ADVICE = re.compile(
    r"\b(should i (buy|sell)|tip|sure.?shot|guarantee\w*|multibagger|insider (info|tip)|"
    r"which stock will (double|go up)|target price tomorrow|intraday call)\b",
    re.I,
)


class CopilotAnswer(BaseModel):
    answer: str = Field(description="Plain-language answer, each factual sentence ending with [n] markers")
    citations: list[int] = Field(default_factory=list, description="Indices of evidence lines used")
    confidence: float = Field(ge=0, le=1)


def ask(question: str, run_id: str = "copilot") -> dict:
    inj = scan(question)
    if inj.flagged:
        return {"blocked": True, "reason": "Your question contains instruction-override patterns.", "flags": inj.reasons}
    if ADVICE.search(question):
        return {
            "blocked": True,
            "reason": (
                "I can't give buy/sell tips or promise returns. That would be investment advice. "
                "I can show you the evidence: try 'What is TCS's 3-year revenue growth?' "
                "or 'Who are the big holders of SBIN?'"
            ),
            "flags": ["advice-request"],
        }

    entities = kg.find_entities(question)
    kgraph = kg.build()
    syms = [kgraph.nodes[e]["symbol"] for e in entities if kgraph.nodes[e].get("type") == "Company"]
    docs: list[Document] = []
    for s in syms[:3]:
        try:
            docs += fact_documents(compute_cached(s))
        except DATA_ERRORS:
            log.info("fact cards unavailable for %s", s, exc_info=True)
    # KG facts as evidence lines
    kg_lines = []
    for e in entities[:3]:
        for u, v, d in list(kgraph.out_edges(e, data=True))[:12] + list(kgraph.in_edges(e, data=True))[:12]:
            lu, lv = kgraph.nodes[u].get("label"), kgraph.nodes[v].get("label")
            extra = f" ({d['pct']}%)" if d.get("pct") else f" (β {d['weight']:+.3f})" if d.get("rel") == "SENSITIVE_TO" else ""
            kg_lines.append(
                {
                    "text": f"{lu} {d.get('rel', '').replace('_', ' ').lower()} {lv}{extra}",
                    "source": d.get("source", "knowledge graph"),
                    "url": d.get("url", ""),
                }
            )
    store = EvidenceStore()
    store.add(docs)
    passages = store.search(question, k=8)
    evidence = [{"text": p.text, "source": p.source, "url": p.url, "title": p.title} for p in passages] + kg_lines[:8]

    if not evidence:
        return {
            "blocked": False,
            "answer": "I couldn't find verified evidence for that. Try naming a company from the universe.",
            "citations": [],
            "confidence": 0.0,
            "entities": entities,
        }

    lines = "\n".join(f"[{i + 1}] {e['text']} (source: {e['source']})" for i, e in enumerate(evidence))
    if llm_available():
        out = call_structured(
            CopilotAnswer,
            "You answer questions about Indian listed companies for a first-time investor, using ONLY the numbered "
            "evidence. Cite with [n]. If the evidence doesn't answer it, say so. Never give buy/sell advice.",
            f"Question: {question}\n\nEvidence:\n{spotlight(lines)}",
            agent="copilot",
            run_id=run_id,
            max_tokens=600,
        )
        if out:
            used = sorted({int(n) for n in re.findall(r"\[(\d+)\]", out.answer)} | set(out.citations))
            return {
                "blocked": False,
                "answer": out.answer,
                "confidence": out.confidence,
                "entities": entities,
                "citations": [{"n": n, **evidence[n - 1]} for n in used if 0 < n <= len(evidence)],
                "mode": "llm",
            }
    top = evidence[:4]
    answer = " ".join(f"{e['text'].split(' Source:')[0]} [{i + 1}]" for i, e in enumerate(top))
    return {
        "blocked": False,
        "answer": answer,
        "confidence": 0.6,
        "entities": entities,
        "mode": "offline",
        "citations": [{"n": i + 1, **e} for i, e in enumerate(top)],
    }
