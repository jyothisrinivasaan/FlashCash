"""FastAPI backend for the research desk."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse
from starlette.responses import Response

from .config import CORS_ORIGINS, DISCLOSURE, FROZEN
from .data.prices import benchmark_history, history
from .data.universe import SECTORS, UNIVERSE, get_stock
from .graph import runtime
from .graph.pipeline import run_analysis
from .jsonsafe import SafeJSONResponse
from .llm import cost_summary, llm_available
from .ml import forecaster

log = logging.getLogger(__name__)

app = FastAPI(title="FlashCash research desk", version="1.0.0", default_response_class=SafeJSONResponse)
# Production serves the UI from this same origin, so CORS is only needed for the Vite dev server.
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


@app.middleware("http")
async def disclosure_and_security_headers(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    resp = await call_next(request)
    resp.headers["X-Disclosure"] = "Education, not investment advice. Paper trades only."
    for k, v in SECURITY_HEADERS.items():
        resp.headers.setdefault(k, v)
    return resp


# ------------------------------------------------------------------ meta
@app.get("/api/health")
def health() -> dict:
    from .guard.injection import classifier_status
    from .llm import model_names, provider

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


@app.get("/api/universe")
def universe() -> dict:
    return {"stocks": [s.to_dict() for s in UNIVERSE], "sectors": SECTORS}


# ------------------------------------------------------------------ analysis
def _start(symbol: str, lang: str) -> str:
    get_stock(symbol)
    run_id = uuid.uuid4().hex[:12]
    runtime.start_run(run_id, symbol.upper())

    def work() -> None:
        try:
            run_analysis(symbol, lang, run_id)
        except Exception as e:  # already emitted as an error event
            log.debug("work: degraded gracefully", exc_info=True)
            log.warning(f"[run {run_id}] failed: {e!r}")

    threading.Thread(target=work, daemon=True).start()
    return run_id


@app.post("/api/analyze/{symbol}")
def analyze(symbol: str, lang: str = "en") -> dict:
    try:
        return {"run_id": _start(symbol, lang)}
    except KeyError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> dict:
    r = runtime.RUNS.get(run_id)
    if not r:
        raise HTTPException(404, "unknown run")
    return {"status": r["status"], "events": r["events"], "result": r["result"]}


@app.get("/api/runs/{run_id}/stream")
async def stream_run(run_id: str) -> EventSourceResponse:
    if run_id not in runtime.RUNS:
        raise HTTPException(404, "unknown run")

    async def gen() -> AsyncIterator[dict]:
        sent = 0
        while True:
            r = runtime.RUNS[run_id]
            events = r["events"]
            while sent < len(events):
                yield {"event": "progress", "data": json.dumps(events[sent])}
                sent += 1
            if r["status"] != "running":
                yield {"event": "done", "data": json.dumps({"status": r["status"]})}
                return
            await asyncio.sleep(0.3)

    return EventSourceResponse(gen())


@app.get("/api/latest/{symbol}")
def latest(symbol: str) -> dict:
    h = runtime.HISTORY.get(symbol.upper())
    if not h:
        raise HTTPException(404, "no analysis yet")
    return h[-1]


# ------------------------------------------------------------------ judge feed
class FeedItem(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    text: str = Field(max_length=20_000)
    source: str = Field(default="Judge feed", max_length=120)
    url: str = Field(default="", max_length=2_000)
    tickers: list[str] = Field(default_factory=list, max_length=20)
    rerun: bool = True
    lang: str = Field(default="en", max_length=8)
    provenance: str = Field(default="unknown", max_length=20)  # official | major_outlet | social | unknown


@app.post("/api/feed")
def add_feed(item: FeedItem) -> dict:
    d = runtime.add_feed_item(item.title, item.text, item.source, item.url, item.tickers, item.provenance)
    targets = item.tickers or list(runtime.HISTORY) or []
    runs = {t: _start(t, item.lang) for t in targets} if item.rerun else {}
    return {"doc_id": d.doc_id, "reruns": runs}


@app.get("/api/feed")
def list_feed() -> dict:
    return {"items": [{**dict(d.to_dict().items())} for d in runtime.FEED]}


# ------------------------------------------------------------------ forecasts
@app.get("/api/forecast/all")
def forecast_all() -> dict:
    panel = runtime.latest_panel()
    out = []
    for s in UNIVERSE:
        try:
            p = forecaster.predict(s.symbol, panel)
            last = runtime.HISTORY.get(s.symbol, [None])[-1]
            out.append(
                {
                    **s.to_dict(),
                    "prob_ml": p["prob_beat_index"],
                    "prob_final": last["final_prob"] if last else None,
                    "drivers": p["drivers"][:3],
                    "as_of": p["as_of"],
                }
            )
        except Exception as e:
            log.debug("forecast_all: degraded gracefully", exc_info=True)
            out.append({**s.to_dict(), "error": str(e)})
    return {"forecasts": out}


@app.get("/api/forecast/metrics")
def forecast_metrics() -> dict:
    b = forecaster.load()
    return {"metrics": b["metrics"], "trained_until": b["trained_until"], "features": b["features"]}


# ------------------------------------------------------------------ portfolio
class PortfolioReq(BaseModel):
    profile: dict = Field(default_factory=dict)
    capital: float = 1_000_000


@app.post("/api/portfolio")
def portfolio(req: PortfolioReq) -> dict:
    from .risk.portfolio import build_portfolio

    panel = runtime.latest_panel()
    probs = {}
    for s in UNIVERSE:
        last = runtime.HISTORY.get(s.symbol)
        if last:
            probs[s.symbol] = last[-1]["final_prob"]
        else:
            try:
                probs[s.symbol] = forecaster.predict(s.symbol, panel)["prob_beat_index"]
            except Exception:
                log.debug("portfolio: degraded gracefully", exc_info=True)
    res = build_portfolio(probs, req.profile, req.capital)
    res["forecasts_used"] = probs
    res["disclosure"] = DISCLOSURE
    return res


# ------------------------------------------------------------------ experience data
@app.get("/api/timemachine")
def time_machine(start: str = "2015-01-01", amount: float = 10000, fd_rate: float = 0.065) -> dict:
    """Grow `amount` from `start` in NIFTY 50 vs Gold (GOLDBEES ETF) vs a fixed deposit."""
    nifty = benchmark_history("max")["Close"].loc[start:]
    try:
        gold = history("GOLDBEES.NS", "max")["Close"].loc[start:]
    except Exception:
        log.debug("time_machine: degraded gracefully", exc_info=True)
        gold = None
    idx = nifty.index[::5]
    years = (idx - idx[0]).days / 365.25
    rows = []
    for i, d in enumerate(idx):
        row = {
            "date": str(d.date()),
            "nifty": round(amount * float(nifty.loc[d] / nifty.iloc[0]), 2),
            "fd": round(amount * (1 + fd_rate) ** years[i], 2),
            "cash_real": round(amount / (1.055 ** years[i]), 2),
        }  # ~5.5% inflation erodes cash
        if gold is not None and not gold.empty:
            g = gold.loc[:d]
            if len(g):
                row["gold"] = round(amount * float(g.iloc[-1] / gold.iloc[0]), 2)
        rows.append(row)
    s = nifty.pct_change().dropna()
    curve = nifty / nifty.cummax() - 1
    worst = curve.idxmin()
    return {
        "series": rows,
        "nifty_cagr": round(float((nifty.iloc[-1] / nifty.iloc[0]) ** (1 / max(years[-1], 0.1)) - 1), 4),
        "worst_drawdown": round(float(curve.min()), 4),
        "worst_drawdown_date": str(worst.date()),
        "best_day": round(float(s.max()), 4),
        "worst_day": round(float(s.min()), 4),
    }


@app.get("/api/crash-sim")
def crash_sim(amount: float = 100000) -> dict:
    """NIFTY path through the 2020 COVID crash and recovery, for the 'Know yourself' station."""
    n = benchmark_history("max")["Close"].loc["2020-01-15":"2021-03-31"]
    series = [{"date": str(d.date()), "value": round(amount * float(v / n.iloc[0]), 0)} for d, v in n.items()]
    bottom = n.idxmin()
    return {
        "series": series,
        "bottom_date": str(bottom.date()),
        "bottom_value": round(amount * float(n.min() / n.iloc[0])),
        "end_value": round(amount * float(n.iloc[-1] / n.iloc[0])),
    }


@app.get("/api/cost")
def cost(run_id: str | None = None) -> dict:
    return cost_summary(run_id)


# ------------------------------------------------------------------ evidence catalog
@app.get("/api/metrics/{symbol}")
def metrics(symbol: str) -> dict:
    from .data.universe import ensure
    from .metrics.engine import compute_cached, score_against_universe, universe_scores

    try:
        ensure(symbol)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e
    us = universe_scores()
    res = us["stocks"].get(symbol.upper()) or score_against_universe(compute_cached(symbol))
    return {
        **res,
        "sector_avg": us["sector_avg"].get(res["sector"], us["universe_avg"]),
        "universe_avg": us["universe_avg"],
        "pillar_meta": [{"id": p, "label": label, "question": q} for p, label, q in us["pillars"]],
    }


@app.get("/api/scores")
def scores() -> dict:
    from .metrics.engine import universe_scores

    us = universe_scores()
    return {
        "stocks": [
            {
                "symbol": s,
                "name": r["name"],
                "sector": r["sector"],
                "price": r.get("price"),
                "market_cap": r.get("market_cap"),
                "pillars": {k: v["score"] for k, v in r.get("pillars", {}).items()},
            }
            for s, r in us["stocks"].items()
        ],
        "universe_avg": us["universe_avg"],
        "pillar_meta": [{"id": p, "label": label, "question": q} for p, label, q in us["pillars"]],
    }


@app.get("/api/macro")
def macro() -> dict:
    from .metrics.macro import macro_dashboard

    return macro_dashboard()


@app.get("/api/smart-money/{symbol}")
def smart_money(symbol: str) -> dict:
    from .data import nse_extra as nse

    sym = get_stock(symbol).symbol
    out = {"symbol": sym, "links": {k: nse.nse_url(k, sym) for k in ("shareholding", "pit", "sast", "pledge", "deals")}}
    for key, fn in (("shareholding", nse.shareholding), ("insider_trades", nse.insider_trades), ("sast", nse.sast)):
        try:
            out[key] = fn(sym)[:40]
        except Exception as e:
            log.debug("smart_money: degraded gracefully", exc_info=True)
            out[key] = {"error": str(e)}
    try:
        d = nse.large_deals()
        out["deals_today"] = [x for x in d["bulk"] + d["block"] if x["symbol"] == sym]
        out["deals_market"] = (d["block"] + d["bulk"])[:15]
    except Exception as e:
        log.debug("smart_money: degraded gracefully", exc_info=True)
        out["deals_today"] = {"error": str(e)}
    return out


# ------------------------------------------------------------------ knowledge graph
@app.get("/api/kg")
def kg_all() -> dict:
    from .kg import graph as kg

    return {"stats": kg.stats(), "graph": kg.to_json()}


@app.get("/api/kg/ego/{node:path}")
def kg_ego(node: str, hops: int = 1) -> dict:
    from .kg import graph as kg

    try:
        return kg.ego(node, hops)
    except KeyError:
        raise HTTPException(404, "unknown node") from None


@app.get("/api/kg/path")
def kg_path(src: str, dst: str) -> dict:
    from .kg import graph as kg

    return kg.path(src, dst)


@app.get("/api/kg/impact")
def kg_impact(node: str = "macro:repo") -> dict:
    from .kg import graph as kg

    try:
        return {"node": node, "impacted": kg.impact(node)}
    except KeyError:
        raise HTTPException(404, "unknown node") from None


class AskReq(BaseModel):
    question: str = Field(min_length=1, max_length=1_000)


@app.post("/api/ask")
def ask(req: AskReq) -> dict:
    from .agents.copilot import ask as copilot

    return copilot(req.question)


@app.get("/api/memo/{run_id}")
def memo(run_id: str) -> dict:
    from .agents.memo import build_memo

    try:
        return build_memo(run_id)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/company/{symbol}")
def company(symbol: str) -> dict:
    from .data.universe import ensure
    from .metrics.company import company_story

    try:
        ensure(symbol)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e
    return company_story(symbol)


@app.get("/api/road/{symbol}")
def road(symbol: str) -> dict:
    from .metrics.road import road_ahead

    try:
        get_stock(symbol)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e
    h = runtime.HISTORY.get(symbol.upper())
    return road_ahead(symbol, h[-1]["final_prob"] if h else None)


# ------------------------------------------------------------------ chat
class ChatReq(BaseModel):
    message: str = Field(min_length=1, max_length=8_000)
    lang: str = Field(default="en", max_length=8)
    provenance: str | None = None
    mode: str | None = None


@app.post("/api/chat")
def chat(req: ChatReq) -> dict:
    from .agents.chat import route

    return route(req.message, req.lang, req.provenance, req.mode)


@app.get("/api/updates")
def updates(since: float = 0) -> dict:
    from .graph import watcher

    return {"updates": [u for u in watcher.UPDATES if u["ts"] > since], "now": time.time()}


@app.post("/api/updates/check")
def updates_check() -> dict:
    """Run the autonomous watcher now (it also runs by itself every 10 minutes)."""
    from .graph import watcher

    return {"posted": watcher.check_once()}


# ------------------------------------------------------------------ warm-up
@app.on_event("startup")
def warmup() -> None:
    runtime.load_history()
    if FROZEN:  # frozen dataset: no live watcher, no live metric / graph builds
        return
    from .graph import watcher

    watcher.start()

    def work() -> None:
        try:
            from .metrics.engine import universe_scores

            t = time.time()
            universe_scores()
            from .kg import graph as kg

            kg.build()
            log.info(f"[warmup] metrics + KG ready in {time.time() - t:.0f}s")
        except Exception as e:
            log.debug("work: degraded gracefully", exc_info=True)
            log.warning(f"[warmup] failed: {e!r}")

    threading.Thread(target=work, daemon=True).start()


# ------------------------------------------------------------------ built frontend (single-container deploy)
def _serve_frontend() -> None:
    """If the React build exists (Docker image / production VM), serve it from the same origin as /api."""
    import os
    from pathlib import Path

    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    dist = Path(os.getenv("FRONTEND_DIST", Path(__file__).resolve().parents[2] / "frontend" / "dist"))
    if not (dist / "index.html").exists():
        return
    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(404, "not found")
        f = (dist / path).resolve()
        if path and f.is_file() and dist.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(dist / "index.html")


_serve_frontend()
