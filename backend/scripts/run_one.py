import sys
import time

import httpx

sym = sys.argv[1] if len(sys.argv) > 1 else "TCS"
c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=600)
t = time.time()
rid = c.post(f"/api/analyze/{sym}").json()["run_id"]
seen = 0
while True:
    r = c.get(f"/api/runs/{rid}").json()
    for e in r["events"][seen:]:
        print(f"{time.time() - t:6.1f}s  {e['node']:9s} {e['msg'][:120]}")
    seen = len(r["events"])
    if r["status"] != "running":
        break
    time.sleep(1)
res = r["result"]
if res:
    print("\nFINAL", res["final_prob"], "ML", round(res["ml"]["prob_beat_index"], 4), "modes", res["modes"])
    print("THESIS", res["verdict"]["thesis"])
    print("HEADLINE", res["explanation"]["headline"])
    print(
        "citations",
        len(res["citations"]),
        "caught",
        len(res["hallucinations_caught"]),
        "blocked",
        len(res["blocked"]),
        "quarantined",
        len(res["quarantined"]),
    )
    for x in res["hallucinations_caught"][:3]:
        print("  caught:", x["text"][:90], "|", x["reason"])
