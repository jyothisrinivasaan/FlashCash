"""Citation verification ('cites everything'): a claim is published only if its cited passage
exists, came from accepted evidence, contains the quote and contains every number in the claim.
Anything else is removed and listed as a caught hallucination."""

from __future__ import annotations

import pytest

from app.data.documents import TIER_MAJOR, TIER_OFFICIAL, TIER_UNVERIFIED, Document
from app.retrieval.store import EvidenceStore, chunk

FILING = Document(
    doc_id="nsefiling1",
    kind="filing",
    title="HDFC Bank Q2 results",
    text="HDFC Bank reported net profit of Rs 16,821 crore for the quarter, up 5.3% year on year. Gross NPA stood at 1.36%.",
    source="NSE",
    url="https://www.nseindia.com/",
    published="2026-10-18",
    tier=TIER_OFFICIAL,
    tickers=["HDFCBANK"],
    status="accepted",
)
RUMOUR = Document(
    doc_id="rumour1",
    kind="news",
    title="SEBI raids HDFC Bank",
    text="Unconfirmed reports say SEBI raided HDFC Bank offices.",
    source="unknown blog",
    tier=TIER_UNVERIFIED,
    tickers=["HDFCBANK"],
    status="quarantined",
)
OUTLET = Document(
    doc_id="outlet1",
    kind="news",
    title="Infosys wins large deal",
    text="Infosys signed a multi-year deal worth 1.5 billion dollars.",
    source="Economic Times",
    tier=TIER_MAJOR,
    tickers=["INFY"],
    status="accepted",
)


@pytest.fixture
def store() -> EvidenceStore:
    s = EvidenceStore()
    s.add([FILING, RUMOUR, OUTLET])
    return s


def test_quarantined_evidence_never_enters_the_store(store: EvidenceStore) -> None:
    assert store.get("rumour1#p0") is None
    assert store.verify_claim("SEBI raided the bank.", "rumour1#p0", "SEBI raided HDFC Bank offices")["ok"] is False


def test_exact_quote_with_matching_numbers_is_verified(store: EvidenceStore) -> None:
    res = store.verify_claim("Net profit rose 5.3% to Rs 16,821 crore.", "nsefiling1#p0", "net profit of Rs 16,821 crore")
    assert res == {"ok": True, "pid": "nsefiling1#p0", "match": 100}


def test_missing_passage_is_caught(store: EvidenceStore) -> None:
    res = store.verify_claim("Profit rose.", "doesnotexist#p9", "profit rose")
    assert not res["ok"]
    assert res["reason"] == "cited passage does not exist"


def test_misquote_is_caught(store: EvidenceStore) -> None:
    res = store.verify_claim("Deposits grew strongly.", "nsefiling1#p0", "deposits grew 18% on strong retail inflows")
    assert not res["ok"]
    assert res["reason"].startswith("quote not found in source")


def test_invented_number_is_caught_even_with_a_real_quote(store: EvidenceStore) -> None:
    res = store.verify_claim("Net profit jumped 45% this quarter.", "nsefiling1#p0", "reported net profit of Rs 16,821 crore")
    assert not res["ok"]
    assert "45" in res["reason"]


def test_dates_may_be_written_differently(store: EvidenceStore) -> None:
    res = store.verify_claim("Results were filed on 18 October 2026.", "nsefiling1#p0", "HDFC Bank reported net profit")
    assert res["ok"]


def test_bare_document_id_resolves_to_its_first_passage(store: EvidenceStore) -> None:
    assert store.get("nsefiling1").pid == "nsefiling1#p0"


def test_long_documents_are_chunked_with_stable_ids() -> None:
    doc = Document(doc_id="long", kind="news", title="t", text=" ".join(f"w{i}" for i in range(250)), source="s", status="accepted")
    parts = chunk(doc, max_words=120)
    assert [p.pid for p in parts] == ["long#p0", "long#p1", "long#p2"]
    assert len(parts[0].text.split()) == 120


def test_search_filters_by_ticker_and_kind(store: EvidenceStore) -> None:
    hits = store.search("net profit deal", k=5, ticker="INFY")
    assert [p.doc_id for p in hits] == ["outlet1"]
    assert store.search("net profit", k=5, kinds={"filing"})[0].doc_id == "nsefiling1"


def test_pipeline_verifier_publishes_sourced_claims_and_lists_the_rest(store: EvidenceStore) -> None:
    pytest.importorskip("langgraph")
    from app.graph.pipeline import verify_citations

    good = {"text": "Gross NPA stood at 1.36%.", "doc_id": "nsefiling1#p0", "quote": "Gross NPA stood at 1.36%"}
    invented = {"text": "Profit doubled to Rs 40,000 crore.", "doc_id": "nsefiling1#p0", "quote": "reported net profit"}
    rumour = {"text": "SEBI raided the bank.", "doc_id": "rumour1#p0", "quote": "SEBI raided HDFC Bank offices"}
    state = {
        "run_id": "test-run",
        "store": store,
        "verdict": {"key_claims": [good]},
        "analysts": [{"claims": [good, invented]}],  # duplicate claims are verified once
        "debate": [{"claims": [rumour]}],
    }
    out = verify_citations(state)
    assert [c["text"] for c in out["citations"]] == [good["text"]]
    assert out["citations"][0]["url"] == "https://www.nseindia.com/"
    assert out["citations"][0]["tier"] == TIER_OFFICIAL
    reasons = {c["text"]: c["reason"] for c in out["hallucinations_caught"]}
    assert set(reasons) == {invented["text"], rumour["text"]}
    assert reasons[rumour["text"]] == "cited passage does not exist"
