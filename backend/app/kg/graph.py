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
from ..data.universe import UNIVERSE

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


def build(force: bool = False) -> nx.MultiDiGraph:
    global _G, _built_at
    with _lock:
        if _G is not None and not force and time.time() - _built_at < 6 * 3600:
            return _G
        from ..metrics.engine import universe_scores

        G = nx.MultiDiGraph()
        linker = EntityLinker()
        scores = universe_scores()["stocks"]

        G.add_node("index:NIFTY50", type="Index", label="NIFTY 50")
        for mid, (label, _) in MACROS.items():
            G.add_node(mid, type="MacroFactor", label=label)
        for gname, members in GROUPS.items():
            gid = "group:" + gname.lower().replace(" ", "_")
            G.add_node(gid, type="BusinessGroup", label=gname)
            for sym in members:
                G.add_edge(f"co:{sym}", gid, rel="MEMBER_OF", source="curated public information")

        for s in UNIVERSE:
            cid = f"co:{s.symbol}"
            res = scores.get(s.symbol, {})
            pillars = {k: v.get("score") for k, v in (res.get("pillars") or {}).items()}
            G.add_node(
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
            G.add_node(sid, type="Sector", label=s.sector)
            G.add_edge(cid, sid, rel="BELONGS_TO", source="NSE industry classification")
            G.add_edge(cid, "index:NIFTY50", rel="PART_OF", source="NSE index constituents")
            metrics = {m["id"]: m for m in res.get("metrics", [])}
            for mid, (_, metric_id) in MACROS.items():
                if metric_id and metric_id in metrics and metrics[metric_id]["value"] is not None:
                    v = float(metrics[metric_id]["value"])
                    G.add_edge(
                        mid, cid, rel="SENSITIVE_TO", weight=v, source=metrics[metric_id]["source"], url=metrics[metric_id]["source_url"]
                    )
            if "beta" in metrics and metrics["beta"]["value"] is not None:
                G.add_edge("macro:vix", cid, rel="SENSITIVE_TO", weight=float(metrics["beta"]["value"]), source="beta vs NIFTY (computed)")

            # ---- ownership: SAST 5%+ holders (official)
            try:
                for d in nse.sast(s.symbol)[:25]:
                    if not d.get("acquirer"):
                        continue
                    inv, conf = linker.resolve(d["acquirer"])
                    if inv not in G:
                        G.add_node(inv, type="Investor", label=d["acquirer"].title(), promoter=bool(d.get("promoter")))
                    key = (inv, cid)
                    # keep only the latest stake per investor-company pair
                    if not any(e.get("rel") == "OWNS" for e in G.get_edge_data(*key, default={}).values()):
                        G.add_edge(
                            inv,
                            cid,
                            rel="OWNS",
                            pct=d.get("stake_after_pct"),
                            date=d.get("date"),
                            source="NSE SAST Reg 29 disclosure",
                            url=d.get("attachment") or nse.nse_url("sast", s.symbol),
                            link_confidence=conf,
                        )
            except Exception:
                log.debug("build: degraded gracefully", exc_info=True)
            # ---- insiders (official PIT)
            try:
                agg: dict[str, dict] = {}
                for t in nse.insider_trades(s.symbol)[:80]:
                    nm = t.get("name")
                    if not nm:
                        continue
                    a = agg.setdefault(nm, {"buy": 0.0, "sell": 0.0, "cat": t.get("category"), "n": 0})
                    a["buy" if "buy" in (t.get("type") or "").lower() else "sell"] += t.get("value_inr") or 0
                    a["n"] += 1
                for nm, a in sorted(agg.items(), key=lambda kv: -(kv[1]["buy"] + kv[1]["sell"]))[:6]:
                    iid, _ = linker.resolve(nm)
                    iid = iid.replace("inv:", "ins:")
                    G.add_node(iid, type="Insider", label=nm.title(), category=a["cat"])
                    G.add_edge(
                        iid,
                        cid,
                        rel="TRADED",
                        buy_inr=a["buy"],
                        sell_inr=a["sell"],
                        n=a["n"],
                        source="NSE insider trading (SEBI PIT)",
                        url=nse.nse_url("pit", s.symbol),
                    )
            except Exception:
                log.debug("build: degraded gracefully", exc_info=True)

        # ---- return correlations between companies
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
                        G.add_edge(f"co:{a}", f"co:{b}", rel="CORRELATED", weight=rho, source="1-year daily return correlation")
        except Exception:
            log.debug("build: degraded gracefully", exc_info=True)

        _G, _built_at = G, time.time()
        return G


def add_event(event_id: str, title: str, tickers: list[str], status: str, source: str, url: str = "") -> None:
    G = build()
    with _lock:
        G.add_node(event_id, type="Event", label=title[:80], status=status, source=source, url=url)
        for t in tickers:
            if f"co:{t}" in G:
                G.add_edge(event_id, f"co:{t}", rel="AFFECTS", status=status, source=source, url=url)


# ------------------------------------------------------------------ algorithms
def _simple(G: nx.MultiDiGraph) -> nx.Graph:
    H = nx.Graph()
    for u, v, d in G.edges(data=True):
        w = abs(float(d.get("weight", 1.0) or 1.0))
        if d.get("rel") == "OWNS" and d.get("pct"):
            w = max(0.1, float(d["pct"]) / 10)
        if H.has_edge(u, v):
            H[u][v]["weight"] += w
        else:
            H.add_edge(u, v, weight=w, rel=d.get("rel"))
    H.add_nodes_from(G.nodes(data=True))
    return H


def stats() -> dict:
    G = build()
    by_type: dict[str, int] = {}
    for _, d in G.nodes(data=True):
        by_type[d.get("type", "?")] = by_type.get(d.get("type", "?"), 0) + 1
    by_rel: dict[str, int] = {}
    for _, _, d in G.edges(data=True):
        by_rel[d.get("rel", "?")] = by_rel.get(d.get("rel", "?"), 0) + 1
    H = _simple(G)
    pr = nx.pagerank(H, weight="weight")
    top = sorted(((n, s) for n, s in pr.items() if G.nodes[n].get("type") in ("Investor", "Company", "MacroFactor")), key=lambda x: -x[1])[
        :10
    ]
    comms = nx.community.louvain_communities(H, weight="weight", seed=7)
    communities = []
    for c in sorted(comms, key=len, reverse=True)[:8]:
        cos = [G.nodes[n].get("label") for n in c if G.nodes[n].get("type") == "Company"]
        if cos:
            communities.append({"size": len(c), "companies": cos[:8]})
    return {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "node_types": by_type,
        "edge_types": by_rel,
        "pagerank_top": [{"id": n, "label": G.nodes[n].get("label"), "type": G.nodes[n].get("type"), "score": round(s, 4)} for n, s in top],
        "communities": communities,
        "built_at": _built_at,
    }


def to_json(nodes: set[str] | None = None) -> dict:
    G = build()
    keep = nodes if nodes is not None else set(G.nodes)
    ns = [{"id": n, **{k: v for k, v in G.nodes[n].items() if k != "pillars"}, "pillars": G.nodes[n].get("pillars")} for n in keep]
    es = [{"source": u, "target": v, **d} for u, v, d in G.edges(data=True) if u in keep and v in keep]
    return {"nodes": ns, "links": es}


def ego(node: str, hops: int = 1) -> dict:
    G = build()
    if node not in G:
        raise KeyError(node)
    H = G.to_undirected(as_view=True)
    keep = set(nx.ego_graph(H, node, radius=hops).nodes)
    return to_json(keep)


def path(src: str, dst: str) -> dict:
    G = build()
    H = _simple(G)
    try:
        p = nx.shortest_path(H, src, dst)
    except (nx.NetworkXNoPath, nx.NodeNotFound) as e:
        return {"path": [], "error": str(e)}
    steps = []
    for a, b in itertools.pairwise(p):
        data = G.get_edge_data(a, b) or G.get_edge_data(b, a) or {}
        rel = next(iter(data.values()), {}) if data else {}
        steps.append(
            {
                "from": G.nodes[a].get("label"),
                "to": G.nodes[b].get("label"),
                "rel": rel.get("rel"),
                "source": rel.get("source"),
                "url": rel.get("url"),
            }
        )
    return {
        "path": [{"id": n, "label": G.nodes[n].get("label"), "type": G.nodes[n].get("type")} for n in p],
        "steps": steps,
        "hops": len(p) - 1,
    }


def impact(node: str, top: int = 20) -> list[dict]:
    """Shock propagation: personalized PageRank from the shocked node, signed by sensitivity."""
    G = build()
    if node not in G:
        raise KeyError(node)
    H = _simple(G)
    pr = nx.pagerank(H, personalization={node: 1.0}, weight="weight")
    out = []
    for n, s in pr.items():
        if G.nodes[n].get("type") != "Company" or n == node:
            continue
        direct = [d for d in (G.get_edge_data(node, n) or {}).values() if d.get("rel") == "SENSITIVE_TO"]
        sign = float(direct[0]["weight"]) if direct else None
        out.append(
            {
                "id": n,
                "symbol": G.nodes[n].get("symbol"),
                "label": G.nodes[n].get("label"),
                "sector": G.nodes[n].get("sector"),
                "reach": round(s, 4),
                "direct_sensitivity": sign,
            }
        )
    return sorted(out, key=lambda x: -x["reach"])[:top]


def find_entities(text: str) -> list[str]:
    """Link free-text mentions to KG nodes (companies by name/symbol, investors, sectors)."""
    G = build()
    t = text.lower()
    hits = []
    for n, d in G.nodes(data=True):
        label = (d.get("label") or "").lower()
        sym = (d.get("symbol") or "").lower()
        if (sym and re.search(rf"\b{re.escape(sym)}\b", t)) or (len(label) > 3 and label in t):
            hits.append(n)
    if not hits:
        labels = {n: (d.get("label") or "") for n, d in G.nodes(data=True) if d.get("type") in ("Company", "Investor")}
        m = process.extract(t, labels, scorer=fuzz.partial_ratio, limit=2)
        hits = [k for _, score, k in m if score >= 85]
    return hits
