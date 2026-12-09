"""Knowledge graph algorithms on a small hand-built graph: exposure paths with provenance,
shock propagation, ego subgraphs, statistics, entity linking and live events."""

from __future__ import annotations

import time

import networkx as nx
import pytest

from app.kg import graph as kg


@pytest.fixture
def tiny_graph(monkeypatch: pytest.MonkeyPatch) -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    g.add_node("index:NIFTY50", type="Index", label="NIFTY 50")
    g.add_node("macro:repo", type="MacroFactor", label="RBI repo rate")
    g.add_node("sector:Banking", type="Sector", label="Banking")
    g.add_node("sector:IT", type="Sector", label="IT")
    for sym, name, sector in [
        ("HDFCBANK", "HDFC Bank", "Banking"),
        ("ICICIBANK", "ICICI Bank", "Banking"),
        ("TCS", "Tata Consultancy", "IT"),
    ]:
        g.add_node(f"co:{sym}", type="Company", label=name, symbol=sym, sector=sector)
        g.add_edge(f"co:{sym}", f"sector:{sector}", rel="BELONGS_TO", source="NSE industry classification")
        g.add_edge(f"co:{sym}", "index:NIFTY50", rel="PART_OF", source="NSE index constituents")
    g.add_edge("macro:repo", "co:HDFCBANK", rel="SENSITIVE_TO", weight=0.8, source="event study")
    g.add_edge("macro:repo", "co:ICICIBANK", rel="SENSITIVE_TO", weight=0.6, source="event study")
    g.add_node("inv:lic", type="Investor", label="Life Insurance Corporation")
    g.add_edge("inv:lic", "co:HDFCBANK", rel="OWNS", pct=5.2, source="NSE SAST Reg 29 disclosure", url="https://www.nseindia.com/")
    g.add_edge("co:HDFCBANK", "co:ICICIBANK", rel="CORRELATED", weight=0.7, source="1-year daily return correlation")
    g.add_node("inv:island", type="Investor", label="Isolated Holder")
    monkeypatch.setattr(kg, "_G", g)
    monkeypatch.setattr(kg, "_built_at", time.time())
    return g


def test_exposure_path_carries_provenance(tiny_graph: nx.MultiDiGraph) -> None:
    out = kg.path("inv:lic", "co:HDFCBANK")
    assert out["hops"] == 1
    assert out["steps"][0]["rel"] == "OWNS"
    assert out["steps"][0]["source"] == "NSE SAST Reg 29 disclosure"
    assert out["steps"][0]["url"].startswith("https://")


def test_missing_path_is_reported_not_raised(tiny_graph: nx.MultiDiGraph) -> None:
    out = kg.path("inv:island", "co:TCS")
    assert out["path"] == []
    assert "error" in out


def test_shock_propagation_ranks_exposed_companies_first(tiny_graph: nx.MultiDiGraph) -> None:
    ranked = kg.impact("macro:repo")
    order = [r["symbol"] for r in ranked]
    assert order.index("HDFCBANK") < order.index("TCS")
    assert order.index("ICICIBANK") < order.index("TCS")
    by_symbol = {r["symbol"]: r for r in ranked}
    assert by_symbol["HDFCBANK"]["direct_sensitivity"] == pytest.approx(0.8)
    assert by_symbol["TCS"]["direct_sensitivity"] is None


def test_impact_of_unknown_node_raises(tiny_graph: nx.MultiDiGraph) -> None:
    with pytest.raises(KeyError):
        kg.impact("macro:does-not-exist")


def test_ego_subgraph_stays_local(tiny_graph: nx.MultiDiGraph) -> None:
    sub = kg.ego("co:TCS", hops=1)
    ids = {n["id"] for n in sub["nodes"]}
    assert {"co:TCS", "sector:IT", "index:NIFTY50"} <= ids
    assert "inv:lic" not in ids
    assert all(link["source"] in ids and link["target"] in ids for link in sub["links"])


def test_links_join_on_node_ids_and_keep_provenance(tiny_graph: nx.MultiDiGraph) -> None:
    out = kg.to_json()
    ids = {n["id"] for n in out["nodes"]}
    assert len(out["links"]) == tiny_graph.number_of_edges()
    assert all(link["source"] in ids and link["target"] in ids for link in out["links"])
    owns = next(link for link in out["links"] if link["rel"] == "OWNS")
    assert owns["source"] == "inv:lic"
    assert owns["provenance"] == "NSE SAST Reg 29 disclosure"


def test_stats_count_types_and_rank_only_meaningful_nodes(tiny_graph: nx.MultiDiGraph) -> None:
    s = kg.stats()
    assert s["nodes"] == tiny_graph.number_of_nodes()
    assert s["edges"] == tiny_graph.number_of_edges()
    assert s["node_types"]["Company"] == 3
    assert s["edge_types"]["OWNS"] == 1
    assert {r["type"] for r in s["pagerank_top"]} <= {"Investor", "Company", "MacroFactor"}


def test_free_text_entity_linking(tiny_graph: nx.MultiDiGraph) -> None:
    hits = kg.find_entities("How exposed is HDFC Bank to the RBI repo rate?")
    assert "co:HDFCBANK" in hits
    assert "macro:repo" in hits


def test_live_event_links_only_known_tickers(tiny_graph: nx.MultiDiGraph) -> None:
    kg.add_event("event:test", "RBI hikes repo rate by 50 bp", ["HDFCBANK", "UNKNOWN"], "accepted", "rbi.org.in")
    assert tiny_graph.nodes["event:test"]["type"] == "Event"
    targets = {v for _, v, d in tiny_graph.out_edges("event:test", data=True) if d["rel"] == "AFFECTS"}
    assert targets == {"co:HDFCBANK"}


def test_name_normalisation() -> None:
    assert kg._norm("Life Insurance Corporation of India Ltd.") == "life insurance corporation"
    assert kg._norm("") == ""


def test_entity_linker_merges_name_variants() -> None:
    linker = kg.EntityLinker()
    a, _ = linker.resolve("Life Insurance Corporation of India")
    b, conf = linker.resolve("LIFE INSURANCE CORPORATION OF INDIA LIMITED")
    c, _ = linker.resolve("Government of Singapore")
    assert a == b
    assert conf > 0.9
    assert c != a
