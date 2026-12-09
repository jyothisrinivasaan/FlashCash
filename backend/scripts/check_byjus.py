import time

import httpx

c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=600)
for m in ["is it a right time to invest in byjus", "should I invest in paytm"]:
    r = c.post("/api/chat", json={"message": m}).json()
    print(f"\n>> {m}\n   type={r['type']} | {r.get('text')}")
    rid = r.get("run_id")
    if not rid:
        continue
    t = time.time()
    while True:
        s = c.get(f"/api/runs/{rid}").json()
        if s["status"] != "running":
            break
        time.sleep(2)
    print(f"   finished in {time.time() - t:.0f}s, status={s['status']}")
    for e in s["events"]:
        if e.get("kind") in ("proof", "guard", "debate", "verdict", "verify", "ml"):
            print("   ", e["node"], "|", e["msg"][:150])
    res = s["result"] or {}
    if res.get("kind") == "unlisted":
        v = res["verdict"]
        print("   VERDICT", v["risk_level"], v["evidence_quality"], "|", v["headline"])
        print("   THESIS", v["thesis"][:300])
        print("   news:", [(n["score"], n["title"][:60], n["source"]) for n in res["news"][:4]])
    elif res:
        print("   FORECAST", res["final_prob"], "|", res["explanation"]["headline"])
