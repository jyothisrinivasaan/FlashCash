"""Rumour check: pump-and-dump wording is flagged; normal news is not."""

from app.agents.rumour import red_flags

PUMP = (
    "A little-known Indian semiconductor company, Veyon Micro Systems Ltd., is reportedly in confidential discussions with a "
    "major American technology giant to establish a 12,000 crore AI chip facility. Speculation suggests the deal could "
    "potentially increase revenue tenfold. An official announcement is supposedly expected soon."
)


def test_pump_rumour_raises_every_classic_flag() -> None:
    labels = {f["label"] for f in red_flags(PUMP)}
    assert labels >= {
        "Unnamed sources",
        "Secrecy",
        "Extraordinary promise",
        "Urgency",
        "Obscure target",
        "Hedged prediction",
        "Unnamed big partner",
    }


def test_each_flag_quotes_the_message() -> None:
    for f in red_flags(PUMP):
        assert f["quote"].lower() in PUMP.lower()
        assert f["why"]


def test_plain_official_news_has_no_flags() -> None:
    assert red_flags("TCS reported quarterly revenue of Rs 65,000 crore in its filing with the exchange on Thursday.") == []


def test_harmless_sounding_forward_is_not_marked_verified() -> None:
    """A salary rumour from a forward is not 'material', but it must still be quarantined, never shown as verified."""
    from app.data.documents import TIER_UNVERIFIED, Document
    from app.guard.verify import verify

    d = Document(
        doc_id="x1",
        kind="feed",
        title="I heard Tata Technologies people are earning 100 percent hike next year",
        text="I heard Tata Technologies people are earning 100 percent hike next year",
        source="Social media / forward",
        tier=TIER_UNVERIFIED,
        tickers=["TATATECH"],
    )
    v = verify(d, [])
    assert v.status == "quarantined"
    assert any("unverified-source" in r for r in v.reasons)
