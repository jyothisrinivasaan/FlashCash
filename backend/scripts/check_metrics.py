import sys
import time
from collections import Counter

sys.path.insert(0, ".")
from app.metrics.engine import compute

sym = sys.argv[1] if len(sys.argv) > 1 else "TCS"
t = time.time()
r = compute(sym)
print("secs", round(time.time() - t, 1), "metrics", len(r["metrics"]))
print(Counter(m["pillar"] for m in r["metrics"]))
for m in r["metrics"]:
    print(f"{m['pillar']:12s} {m['name'][:52]:52s} {m['display'][:70]}")
