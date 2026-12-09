import sys
import time

sys.path.insert(0, ".")
from app.kg import graph as kg
from app.metrics.engine import universe_scores

t = time.time()
us = universe_scores()
print("universe secs", round(time.time() - t), "stocks", len(us["stocks"]))
for s, r in us["stocks"].items():
    print(s.ljust(11), len(r["metrics"]), {k: v["score"] for k, v in r["pillars"].items()})
t = time.time()
st = kg.stats()
print("kg secs", round(time.time() - t, 1), st["nodes"], st["edges"], st["node_types"], st["edge_types"])
print("pagerank", [x["label"] for x in st["pagerank_top"][:6]])
print("communities", st["communities"][:4])
print("impact repo", [(x["symbol"], x["direct_sensitivity"]) for x in kg.impact("macro:repo")[:6]])
