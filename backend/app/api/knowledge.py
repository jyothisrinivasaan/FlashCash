"""Knowledge graph: the whole graph, ego subgraphs, exposure paths, shock propagation, and the
Graph-RAG copilot."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..agents.copilot import ask as ask_copilot
from ..kg import graph as kg
from .schemas import AskReq

router = APIRouter(prefix="/api", tags=["knowledge graph"])


@router.get("/kg")
def kg_all() -> dict:
    return {"stats": kg.stats(), "graph": kg.to_json()}


@router.get("/kg/ego/{node:path}")
def kg_ego(node: str, hops: int = 1) -> dict:
    try:
        return kg.ego(node, hops)
    except KeyError:
        raise HTTPException(404, "unknown node") from None


@router.get("/kg/path")
def kg_path(src: str, dst: str) -> dict:
    return kg.path(src, dst)


@router.get("/kg/impact")
def kg_impact(node: str = "macro:repo") -> dict:
    try:
        return {"node": node, "impacted": kg.impact(node)}
    except KeyError:
        raise HTTPException(404, "unknown node") from None


@router.post("/ask")
def ask(req: AskReq) -> dict:
    return ask_copilot(req.question)
