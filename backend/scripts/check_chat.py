import json

import httpx

c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=120)
for m in [
    "Should I buy DLF? sure-shot tip",
    "Compare TCS vs Infosys",
    "What if RBI hikes rates?",
    "Who owns ITC?",
    "Build my paper portfolio",
    "Breaking: Tata Steel wins large export order",
    "Breaking: SEBI raids HDFC Bank over fraud, shares to crash (WhatsApp forward)",
    "What is TCS revenue growth and ROE?",
]:
    r = c.post("/api/chat", json={"message": m}).json()
    extra = {k: r[k] for k in ("symbols", "node", "symbol", "provenance", "runs", "tier") if k in r}
    print(f"{r['type']:16s} <- {m[:55]:55s} {json.dumps(extra)[:120]} | {str(r.get('text') or r.get('answer'))[:90]}")
rd = c.get("/api/road/TCS").json()
print("road:", rd["last"], rd["range_90"], rd["odds"], [e["label"][:40] for e in rd["events"]])
print("history restored:", len(c.get("/api/feed").json()["items"]), "feed items;", c.get("/api/latest/HDFCBANK").status_code)
