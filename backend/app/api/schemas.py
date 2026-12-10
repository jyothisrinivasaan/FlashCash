"""Request bodies for the HTTP API. Every field is length- or count-limited so oversized input
is rejected with 422 before it can reach the guard or an LLM."""

from __future__ import annotations

from pydantic import BaseModel, Field


class FeedItem(BaseModel):
    """A news item or document added to the feed (Judge Mode, chat paste)."""

    title: str = Field(min_length=1, max_length=300)
    text: str = Field(max_length=20_000)
    source: str = Field(default="Judge feed", max_length=120)
    url: str = Field(default="", max_length=2_000)
    tickers: list[str] = Field(default_factory=list, max_length=20)
    rerun: bool = True
    lang: str = Field(default="en", max_length=8)
    provenance: str = Field(default="unknown", max_length=20)  # official | major_outlet | social | unknown


class PortfolioReq(BaseModel):
    """Risk profile (limits can only tighten) and paper capital in rupees."""

    profile: dict = Field(default_factory=dict)
    capital: float = 1_000_000


class AskReq(BaseModel):
    """A plain-language question for the Graph-RAG copilot."""

    question: str = Field(min_length=1, max_length=1_000)


class ChatReq(BaseModel):
    """One chat message; the router decides which desk capability answers it."""

    message: str = Field(min_length=1, max_length=8_000)
    lang: str = Field(default="en", max_length=8)
    provenance: str | None = None
    mode: str | None = None
    symbols: list[str] | None = Field(default=None, max_length=3)  # the user's pick when a name was ambiguous
