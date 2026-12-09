import sys
import time

import httpx

c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=600)
for m in sys.argv[1:]:
    r = c.post("/api/chat", json={"message": m}).json()
    print(f"\n>> {m}\n   type={r['type']}")
    rid = r.get("run_id")
    if not rid:
        print("  ", r.get("text"))
        continue
    t = time.time()
    while (s := c.get(f"/api/runs/{rid}").json())["status"] == "running":
        time.sleep(2)
    print(f"   {s['status']} in {time.time() - t:.0f}s")
    for e in s["events"]:
        if e["node"] in ("ingest", "judge", "error"):
            print("   ", e["node"], "|", e["msg"][:140])
    if s["result"] and s["result"].get("verdict"):
        print("   VERDICT:", s["result"]["verdict"].get("headline", "")[:200])
