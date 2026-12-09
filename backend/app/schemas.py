"""Typed contracts for every agent output (validated; invalid -> agent abstains)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# 5-level evidence-strength rubric. Agents rate EVIDENCE, not probability:
# the probability comes from the calibrated ML model.
STRENGTH_RUBRIC = [
    "0 = evidence does not support the case or contradicts it",
    "1 = limited support; major unsupported assumptions needed",
    "2 = meaningful support but material conflicting evidence or gaps",
    "3 = strong support across criteria with limited weaknesses",
    "4 = compelling support with no material contradiction in the evidence",
]


class Claim(BaseModel):
    text: str = Field(description="One factual claim in plain English")
    doc_id: str = Field(description="doc_id of the passage that supports it, e.g. 'a1b2c3d4e5#p0'")
    quote: str = Field(description="Exact short quote (<=30 words) copied from that passage")


class AnalystReport(BaseModel):
    stance: Literal["bullish", "bearish", "neutral"]
    strength: int = Field(ge=0, le=4, description="Evidence strength on the 0-4 rubric")
    summary: str = Field(description="2-3 sentence summary for a first-time investor")
    claims: list[Claim] = Field(default_factory=list, max_length=6)
    risks: list[str] = Field(default_factory=list, max_length=4)


class DebateTurn(BaseModel):
    position: Literal["bull", "bear", "skeptic"]
    argument: str = Field(description="Core argument, max 4 sentences")
    claims: list[Claim] = Field(default_factory=list, max_length=5)
    rebuttals: list[str] = Field(default_factory=list, max_length=3,
                                 description="Direct responses to the opponents' strongest points")
    strength: int = Field(ge=0, le=4)


class JudgeVerdict(BaseModel):
    thesis: str = Field(description="Final thesis, 3-4 plain sentences")
    winning_side: Literal["bull", "bear", "balanced"]
    logit_shift: float = Field(ge=-0.4, le=0.4,
                               description="Adjustment to the ML model's log-odds; 0 if the debate adds nothing")
    shift_reason: str
    key_claims: list[Claim] = Field(default_factory=list, max_length=6)
    what_would_change_my_mind: list[str] = Field(default_factory=list, max_length=3)


class Explanation(BaseModel):
    headline: str = Field(description="One sentence, no jargon")
    simple_summary: str = Field(description="4-6 sentences a first-time investor understands")
    why_points: list[str] = Field(max_length=4, description="Each point ends with a citation marker like [1]")
    risks_in_plain_words: list[str] = Field(max_length=3)
    glossary: dict[str, str] = Field(default_factory=dict, description="term -> simple definition")


class UnlistedVerdict(BaseModel):
    headline: str = Field(description="One plain sentence for a first-time investor")
    thesis: str = Field(description="3-4 sentences: what the verified evidence says about the company and its shares")
    risk_level: Literal["low", "medium", "high", "very_high"]
    evidence_quality: Literal["strong", "moderate", "thin"]
    winning_side: Literal["bull", "bear", "balanced"]
    key_claims: list[Claim] = Field(default_factory=list, max_length=6)
    can_retail_buy_on_exchange: bool
    what_would_change_my_mind: list[str] = Field(default_factory=list, max_length=3)


class FactCheck(BaseModel):
    verdict: Literal["supported", "contradicted", "unverified"]
    reason: str
    supporting_doc_ids: list[str] = Field(default_factory=list)
