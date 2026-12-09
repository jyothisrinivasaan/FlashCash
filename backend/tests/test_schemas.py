"""Typed agent contracts: invalid agent output is rejected (and the agent abstains) instead of
reaching the user. These bounds are what keep the LLM from overruling the calibrated model."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import JUDGE_MAX_LOGIT_SHIFT
from app.schemas import AnalystReport, Claim, DebateTurn, Explanation, JudgeVerdict

CLAIM = {"text": "Net profit rose 33%.", "doc_id": "abc123#p0", "quote": "net profit rose 33%"}


def _verdict(**over: object) -> dict:
    return {"thesis": "t", "winning_side": "bull", "logit_shift": 0.1, "shift_reason": "r", **over}


@pytest.mark.parametrize("shift", [-JUDGE_MAX_LOGIT_SHIFT, 0.0, JUDGE_MAX_LOGIT_SHIFT])
def test_judge_shift_within_bound_is_accepted(shift: float) -> None:
    assert JudgeVerdict(**_verdict(logit_shift=shift)).logit_shift == shift


@pytest.mark.parametrize("shift", [-0.41, 0.41, 2.0])
def test_judge_cannot_overrule_the_model(shift: float) -> None:
    with pytest.raises(ValidationError):
        JudgeVerdict(**_verdict(logit_shift=shift))


def test_analyst_strength_follows_the_rubric() -> None:
    assert AnalystReport(stance="bullish", strength=4, summary="s").strength == 4
    with pytest.raises(ValidationError):
        AnalystReport(stance="bullish", strength=5, summary="s")


def test_stance_is_never_a_trade_instruction() -> None:
    with pytest.raises(ValidationError):
        AnalystReport(stance="buy", strength=2, summary="s")


def test_claim_lists_are_capped() -> None:
    with pytest.raises(ValidationError):
        AnalystReport(stance="neutral", strength=2, summary="s", claims=[CLAIM] * 7)
    with pytest.raises(ValidationError):
        DebateTurn(position="bull", argument="a", strength=2, claims=[CLAIM] * 6)


def test_every_claim_needs_a_passage_and_quote() -> None:
    with pytest.raises(ValidationError):
        Claim(text="Profit rose.", doc_id="abc#p0")


def test_explanation_stays_short() -> None:
    base = {"headline": "h", "simple_summary": "s", "risks_in_plain_words": []}
    assert Explanation(**base, why_points=["a [1]"] * 4)
    with pytest.raises(ValidationError):
        Explanation(**base, why_points=["a [1]"] * 5)
