"""Financial Knowledge Graph: 'a database stores data, a knowledge graph understands it'.

Nodes: Company · Sector · Index · MacroFactor · Investor · Insider · BusinessGroup · Event
Edges: BELONGS_TO · PART_OF · SENSITIVE_TO(β) · OWNS(%) · TRADED(buy/sell ₹) · CORRELATED(ρ) ·
       MEMBER_OF · AFFECTS · REPORTED_IN
Every edge carries provenance (source + url) and a timestamp where available.

Algorithms: PageRank centrality, Louvain communities, shortest exposure paths,
ego subgraphs, and shock propagation via personalized PageRank.
Entity linking: investor names are canonicalised with fuzzy matching
(e.g. 'Life Insurance Corporation of India' variants -> one node).
"""

from __future__ import annotations

import itertools
import logging
import re
import threading
import time

import networkx as nx
from rapidfuzz import fuzz, process

from ..data import nse_extra as nse
from ..data.universe import UNIVERSE, Stock
from ..errors import DATA_ERRORS

log = logging.getLogger(__name__)

_lock = threading.Lock()
_G: nx.MultiDiGraph | None = None
_built_at = 0.0

MACROS = {
    "macro:repo": ("RBI repo rate", "rate_sensitivity"),
    "macro:inr": ("USD/INR", "sens_inr"),
    "macro:crude": ("Brent crude", "sens_bz="),
    "macro:vix": ("India VIX", None),
}
GROUPS = {  # curated business-group membership (public knowledge)
    "Tata Group": ["TCS", "TATASTEEL"],
    "Reliance Group": ["RELIANCE"],
    "Bajaj Group": ["BAJFINANCE"],
    "Mahindra Group": ["M&M"],
    "HDFC Group": ["HDFCBANK"],
    "Kotak Group": ["KOTAKBANK"],
    "Bharti Group": ["BHARTIARTL"],
}

_NORMALISE = [(r"\b(limited|ltd\.?|pvt\.?|private|the|of india|india)\b", " "), (r"[^a-z0-9 ]", " "), (r"\s+", " ")]


def _norm(name: str) -> str:
    s = (name or "").lower()
    for p, r in _NORMALISE:
        s = re.sub(p, r, s)
    return s.strip()


class EntityLinker:
    """Resolve mentions to canonical investor nodes (NER-lite + fuzzy linking)."""

    def __init__(self) -> None:
        self.canon: dict[str, str] = {}  # normalised -> node id

    def resolve(self, name: str, threshold: int = 90) -> tuple[str, float]:
        n = _norm(name)
        if n in self.canon:
            return self.canon[n], 1.0
        if self.canon:
            match = process.extractOne(n, list(self.canon), scorer=fuzz.token_set_ratio)
            if match and match[1] >= threshold:
                self.canon[n] = self.canon[match[0]]
                return self.canon[n], match[1] / 100
        node = "inv:" + n.replace(" ", "_")[:60]
        self.canon[n] = node
        return node, 1.0


def _add_static_nodes(kgraph: nx.MultiDiGraph) -> None:
    """Index, macro factors and curated business groups."""
    kgraph.add_node("index:NIFTY50", type="Index", label="NIFTY 50")
    for mid, (label, _) in MACROS.items():
        kgraph.add_node(mid, type="MacroFactor", label=label)
    for gname, members in GROUPS.items():
        gid = "group:" + gname.lower().replace(" ", "_")
        kgraph.add_node(gid, type="BusinessGroup", label=gname)
        for sym in members:
            kgraph.add_edge(f"co:{sym}", gid, rel="MEMBER_OF", source="curated public information")


def _add_company(kgraph: nx.MultiDiGraph, s: Stock, res: dict) -> str:
    """Company node, its sector and index membership, and macro sensitivities."""
    cid = f"co:{s.symbol}"
    pillars = {k: v.get("score") for k, v in (res.get("pillars") or {}).items()}
    kgraph.add_node(
        cid,
        type="Company",
        label=s.name,
        symbol=s.symbol,
        sector=s.sector,
        pillars=pillars,
        price=res.get("price"),
        market_cap=res.get("market_cap"),
    )
    sid = f"sector:{s.sector}"
    kgraph.add_node(sid, type="Sector", label=s.sector)
    kgraph.add_edge(cid, sid, rel="BELONGS_TO", source="NSE industry classification")
    kgraph.add_edge(cid, "index:NIFTY50", rel="PART_OF", source="NSE index constituents")
    metrics = {m["id"]: m for m in res.get("metrics", [])}
    for mid, (_, metric_id) in MACROS.items():
        if metric_id and metric_id in metrics and metrics[metric_id]["value"] is not None:
            v = float(metrics[metric_id]["value"])
            kgraph.add_edge(
                mid, cid, rel="SENSITIVE_TO", weight=v, source=metrics[metric_id]["source"], url=metrics[metric_id]["source_url"]
            )
    if "beta" in metrics and metrics["beta"]["value"] is not None:
        kgraph.add_edge("macro:vix", cid, rel="SENSITIVE_TO", weight=float(metrics["beta"]["value"]), source="beta vs NIFTY (computed)")
    return cid


def _add_ownership(kgraph: nx.MultiDiGraph, linker: EntityLinker, symbol: str, cid: str) -> None:
    """SAST 5%+ holders from official NSE disclosures."""
    try:
        for d in nse.sast(symbol)[:25]:
            if not d.get("acquirer"):
                continue
            inv, conf = linker.resolve(d["acquirer"])
            if inv not in kgraph:
                kgraph.add_node(inv, type="Investor", label=d["acquirer"].title(), promoter=bool(d.get("promoter")))
            # keep only the latest stake per investor-company pair
            if any(e.get("rel") == "OWNS" for e in kgraph.get_edge_data(inv, cid, default={}).values()):
                continue
            kgraph.add_edge(
                inv,
                cid,
                rel="OWNS",
                pct=d.get("stake_after_pct"),
                date=d.get("date"),
                source="NSE SAST Reg 29 disclosure",
                url=d.get("attachment") or nse.nse_url("sast", symbol),
                link_confidence=conf,
            )
    except DATA_ERRORS:
        log.info("SAST holders unavailable for %s", symbol, exc_info=True)


def _aggregate_insiders(symbol: str) -> dict[str, dict]:
    agg: dict[str, dict] = {}
    for t in nse.insider_trades(symbol)[:80]:
        nm = t.get("name")
        if not nm:
            continue
        a = agg.setdefault(nm, {"buy": 0.0, "sell": 0.0, "cat": t.get("category"), "n": 0})
        a["buy" if "buy" in (t.get("type") or "").lower() else "sell"] += t.get("value_inr") or 0
        a["n"] += 1
    return agg


def _add_insiders(kgraph: nx.MultiDiGraph, linker: EntityLinker, symbol: str, cid: str) -> None:
    """Top insiders by traded value, from official SEBI PIT filings."""
    try:
        agg = _aggregate_insiders(symbol)
        for nm, a in sorted(agg.items(), key=lambda kv: -(kv[1]["buy"] + kv[1]["sell"]))[:6]:
            iid, _ = linker.resolve(nm)
            iid = iid.replace("inv:", "ins:")
            kgraph.add_node(iid, type="Insider", label=nm.title(), category=a["cat"])
            kgraph.add_edge(
                iid,
                cid,
                rel="TRADED",
                buy_inr=a["buy"],
                sell_inr=a["sell"],
                n=a["n"],
                source="NSE insider trading (SEBI PIT)",
                url=nse.nse_url("pit", symbol),
            )
    except DATA_ERRORS:
        log.info("insider trades unavailable for %s", symbol, exc_info=True)


def _add_correlations(kgraph: nx.MultiDiGraph) -> None:
    """CORRELATED edges for company pairs with 1-year daily return correlation of at least 0.55."""
    try:
        from ..data.prices import closes

        px = closes("10y").iloc[-252:]
        rets = px.drop(columns=["NIFTY"]).pct_change().dropna()
        c = rets.corr()
        syms = list(c.columns)
        for i, a in enumerate(syms):
            for b in syms[i + 1 :]:
                rho = float(c.loc[a, b])
                if rho >= 0.55:
                    kgraph.add_edge(f"co:{a}", f"co:{b}", rel="CORRELATED", weight=rho, source="1-year daily return correlation")
    except DATA_ERRORS:
        log.info("correlation edges skipped: price history unavailable", exc_info=True)


def build(force: bool = False) -> nx.MultiDiGraph:
    global _G, _built_at
    with _lock:
        if _G is not None and not force and time.time() - _built_at < 6 * 3600:
            return _G
        from ..metrics.engine import universe_scores

        kgraph = nx.MultiDiGraph()
        linker = EntityLinker()
        scores = universe_scores()["stocks"]

        _add_static_nodes(kgraph)
        for s in UNIVERSE:
            cid = _add_company(kgraph, s, scores.get(s.symbol, {}))
            _add_ownership(kgraph, linker, s.symbol, cid)
            _add_insiders(kgraph, linker, s.symbol, cid)
        _add_correlations(kgraph)

        _G, _built_at = kgraph, time.time()
        return kgraph


def add_event(event_id: str, title: str, tickers: list[str], status: str, source: str, url: str = "") -> None:
    kgraph = build()
    with _lock:
        kgraph.add_node(event_id, type="Event", label=title[:80], status=status, source=source, url=url)
        for t in tickers:
            if f"co:{t}" in kgraph:
                kgraph.add_edge(event_id, f"co:{t}", rel="AFFECTS", status=status, source=source, url=url)


# ------------------------------------------------------------------ algorithms
def _simple(kgraph: nx.MultiDiGraph) -> nx.Graph:
    ugraph = nx.Graph()
    for u, v, d in kgraph.edges(data=True):
        w = abs(float(d.get("weight", 1.0) or 1.0))
        if d.get("rel") == "OWNS" and d.get("pct"):
            w = max(0.1, float(d["pct"]) / 10)
        if ugraph.has_edge(u, v):
            ugraph[u][v]["weight"] += w
        else:
            ugraph.add_edge(u, v, weight=w, rel=d.get("rel"))
    ugraph.add_nodes_from(kgraph.nodes(data=True))
    return ugraph


def stats() -> dict:
    kgraph = build()
    by_type: dict[str, int] = {}
    for _, d in kgraph.nodes(data=True):
        by_type[d.get("type", "?")] = by_type.get(d.get("type", "?"), 0) + 1
    by_rel: dict[str, int] = {}
    for _, _, d in kgraph.edges(data=True):
        by_rel[d.get("rel", "?")] = by_rel.get(d.get("rel", "?"), 0) + 1
    ugraph = _simple(kgraph)
    pr = nx.pagerank(ugraph, weight="weight")
    top = sorted(
        ((n, s) for n, s in pr.items() if kgraph.nodes[n].get("type") in ("Investor", "Company", "MacroFactor")), key=lambda x: -x[1]
    )[:10]
    comms = nx.community.louvain_communities(ugraph, weight="weight", seed=7)
    communities = []
    for c in sorted(comms, key=len, reverse=True)[:8]:
        cos = [kgraph.nodes[n].get("label") for n in c if kgraph.nodes[n].get("type") == "Company"]
        if cos:
            communities.append({"size": len(c), "companies": cos[:8]})
    return {
        "nodes": kgraph.number_of_nodes(),
        "edges": kgraph.number_of_edges(),
        "node_types": by_type,
        "edge_types": by_rel,
        "pagerank_top": [
            {"id": n, "label": kgraph.nodes[n].get("label"), "type": kgraph.nodes[n].get("type"), "score": round(s, 4)} for n, s in top
        ],
        "communities": communities,
        "built_at": _built_at,
    }


def to_json(nodes: set[str] | None = None) -> dict:
    kgraph = build()
    keep = nodes if nodes is not None else set(kgraph.nodes)
    ns = [
        {"id": n, **{k: v for k, v in kgraph.nodes[n].items() if k != "pillars"}, "pillars": kgraph.nodes[n].get("pillars")} for n in keep
    ]
    # Edge attributes carry their own provenance under "source"; rename it so it can never
    # overwrite the link's endpoint ids (the force-graph joins links to nodes by id).
    es = [
        {**{k: v for k, v in d.items() if k != "source"}, "provenance": d.get("source"), "source": u, "target": v}
        for u, v, d in kgraph.edges(data=True)
        if u in keep and v in keep
    ]
    return {"nodes": ns, "links": es}


def ego(node: str, hops: int = 1) -> dict:
    kgraph = build()
    if node not in kgraph:
        raise KeyError(node)
    ugraph = kgraph.to_undirected(as_view=True)
    keep = set(nx.ego_graph(ugraph, node, radius=hops).nodes)
    return to_json(keep)


def path(src: str, dst: str) -> dict:
    kgraph = build()
    ugraph = _simple(kgraph)
    try:
        p = nx.shortest_path(ugraph, src, dst)
    except (nx.NetworkXNoPath, nx.NodeNotFound) as e:
        return {"path": [], "error": str(e)}
    steps = []
    for a, b in itertools.pairwise(p):
        data = kgraph.get_edge_data(a, b) or kgraph.get_edge_data(b, a) or {}
        rel = next(iter(data.values()), {}) if data else {}
        steps.append(
            {
                "from": kgraph.nodes[a].get("label"),
                "to": kgraph.nodes[b].get("label"),
                "rel": rel.get("rel"),
                "source": rel.get("source"),
                "url": rel.get("url"),
            }
        )
    return {
        "path": [{"id": n, "label": kgraph.nodes[n].get("label"), "type": kgraph.nodes[n].get("type")} for n in p],
        "steps": steps,
        "hops": len(p) - 1,
    }


def impact(node: str, top: int = 20) -> list[dict]:
    """Shock propagation: personalized PageRank from the shocked node, signed by sensitivity."""
    kgraph = build()
    if node not in kgraph:
        raise KeyError(node)
    ugraph = _simple(kgraph)
    pr = nx.pagerank(ugraph, personalization={node: 1.0}, weight="weight")
    out = []
    for n, s in pr.items():
        if kgraph.nodes[n].get("type") != "Company" or n == node:
            continue
        direct = [d for d in (kgraph.get_edge_data(node, n) or {}).values() if d.get("rel") == "SENSITIVE_TO"]
        sign = float(direct[0]["weight"]) if direct else None
        out.append(
            {
                "id": n,
                "symbol": kgraph.nodes[n].get("symbol"),
                "label": kgraph.nodes[n].get("label"),
                "sector": kgraph.nodes[n].get("sector"),
                "reach": round(s, 4),
                "direct_sensitivity": sign,
            }
        )
    return sorted(out, key=lambda x: -x["reach"])[:top]


def find_entities(text: str) -> list[str]:
    """Link free-text mentions to KG nodes (companies by name/symbol, investors, sectors)."""
    kgraph = build()
    t = text.lower()
    hits = []
    for n, d in kgraph.nodes(data=True):
        label = (d.get("label") or "").lower()
        sym = (d.get("symbol") or "").lower()
        if (sym and re.search(rf"\b{re.escape(sym)}\b", t)) or (len(label) > 3 and label in t):
            hits.append(n)
    if not hits:
        labels = {n: (d.get("label") or "") for n, d in kgraph.nodes(data=True) if d.get("type") in ("Company", "Investor")}
        m = process.extract(t, labels, scorer=fuzz.partial_ratio, limit=2)
        hits = [k for _, score, k in m if score >= 85]
    return hits
