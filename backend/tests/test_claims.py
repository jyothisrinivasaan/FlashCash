"""Numbers in a pasted news item are checked against the company's filed financials (offline: metrics are stubbed)."""

import app.metrics.engine as engine
from app.agents.claims import check_claims

FAKE = {
    "metrics": [
        {"id": "eps_yoy_q", "value": 0.15, "source": "yfinance quote summary", "source_url": "https://example/fin", "as_of": "2026-09-30"},
        {"id": "rev_yoy_q", "value": 0.112, "source": "yfinance quote summary", "source_url": "https://example/fin"},
        {"id": "debt_equity", "value": 0.10, "source": "yfinance quote summary", "source_url": "https://example/fin"},
    ]
}
MSG = (
    "Following its recent capacity expansion, TATA reported a 42% YoY jump in net profit and zero debt on its "
    "balance sheet, making it the strongest compounder in the index"
)


def test_inflated_claims_do_not_match(monkeypatch) -> None:
    monkeypatch.setattr(engine, "compute_cached", lambda s: FAKE)
    by_what = {c["what"]: c for c in check_claims(MSG, "TCS")}
    profit = by_what["Profit growth, latest quarter vs a year ago"]
    assert profit["claimed"] == "42%" and profit["actual"] == "15.0%" and profit["verdict"] == "does_not_match"
    assert by_what["Debt-to-equity (0 means no debt)"]["verdict"] == "does_not_match"  # 0.10 is not zero
    assert by_what["Opinion, not a fact"]["verdict"] == "opinion"


def test_accurate_claim_matches(monkeypatch) -> None:
    monkeypatch.setattr(engine, "compute_cached", lambda s: FAKE)
    [c] = check_claims("TCS posted 15% growth in net profit this quarter.", "TCS")
    assert c["verdict"] == "matches"
