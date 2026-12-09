import time

import httpx

c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=300)
for m in [
    "who are the newest companies that is worth investing",
    "which are the safest companies",
    "what is a P/E ratio",
    "is it a good time to buy Zomato",
    "tell me about byju's",
    "compare hdfc bank and icici",
]:
    t = time.time()
    r = c.post("/api/chat", json={"message": m}).json()
    d = r.get("data") or {}
    print(
        f"{time.time() - t:4.1f}s {r['type']:10s} <- {m[:50]:50s} | {(r.get('text') or r.get('answer') or '')[:80]}"
        + (f" | items: {[i.get('symbol') for i in d.get('items', [])][:6]}" if d else "")
        + (f" | {r.get('symbol') or r.get('name') or r.get('symbols')}" if r["type"] in ("analyze", "unlisted", "compare") else "")
    )
