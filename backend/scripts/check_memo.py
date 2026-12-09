import time

import httpx

c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=900)
t = time.time()
rid = c.post("/api/analyze/TCS").json()["run_id"]
while (s := c.get(f"/api/runs/{rid}").json())["status"] == "running":
    time.sleep(3)
print(f"analysis {s['status']} in {time.time() - t:.0f}s, final {s['result']['final_prob']}")
t = time.time()
m = c.get(f"/api/memo/{rid}").json()
print(f"memo in {time.time() - t:.0f}s")
N = m["narrative"]
print("TITLE:", N["title"])
print("VIEW:", N["desk_view"])
print("SUMMARY:", N["executive_summary"][:500])
print("THESIS:", N["thesis_points"][:2])
print("RISKS:", N["risk_points"][:2])
print("QUANT:", N["quant_analysis"][:300])
print("tables:", [(t["section"], len(t["rows"])) for t in m["tables"]])
print("scenarios:", [(s["name"], round(s["change"], 3)) for s in m["quant"]["scenarios"]])
print("evidence:", len(m["evidence"]), "cited:", len(m["cited"]))
