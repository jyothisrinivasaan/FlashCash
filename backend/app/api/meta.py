"""Service metadata: health, the covered universe and the LLM cost log."""

from __future__ import annotations

from fastapi import APIRouter

from ..config import DISCLOSURE
from ..data.universe import SECTORS, UNIVERSE
from ..guard.injection import classifier_status
from ..llm import cost_summary, llm_available, model_names, provider

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
def health() -> dict:
    fast, strong = model_names()
    return {
        "ok": True,
        "llm_mode": "llm" if llm_available() else "offline",
        "provider": provider(),
        "model_fast": fast or None,
        "model_strong": strong or None,
        "injection_classifier": classifier_status(),
        "disclosure": DISCLOSURE,
    }


@router.get("/universe")
def universe() -> dict:
    return {"stocks": [s.to_dict() for s in UNIVERSE], "sectors": SECTORS}


@router.get("/cost")
def cost(run_id: str | None = None) -> dict:
    """Token and cost log, for one run or for the whole session."""
    return cost_summary(run_id)
