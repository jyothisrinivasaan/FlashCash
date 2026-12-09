"""Capture real sample outputs from a running backend into docs/samples/.

Usage (backend running on :8000):
    python backend/scripts/capture_samples.py [SYMBOL]

Writes docs/samples/forecast_<SYMBOL>.json, portfolio.json and samples.md
(a ready-to-paste Markdown block with the real numbers). Nothing is invented.
"""
import json
import sys
import time
from pathlib import Path

import httpx

SYM = sys.argv[1] if len(sys.argv) > 1 else "HDFCBANK"
OUT = Path(__file__).resolve().parents[2] / "docs" / "samples"
OUT.mkdir(parents=True, exist_ok=True)
c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=600)

rid = c.post(f"/api/analyze/{SYM}").json()["run_id"]
while True:
    r = c.get(f"/api/runs/{rid}").json()
    if r["status"] != "running":
        break
    time.sleep(1)
res = r["result"]
(OUT / f"forecast_{SYM}.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")

pf = c.post("/api/portfolio", json={"capital": 1_000_000}).json()
(OUT / "portfolio.json").write_text(json.dumps(pf, indent=2, default=str), encoding="utf-8")

md = [f"### Forecast: {SYM}",
      f"- ML probability to beat NIFTY 50 in 4 weeks: **{res['ml']['prob_beat_index']:.1%}**",
      f"- Final (after bounded judge shift): **{res['final_prob']:.1%}**",
      f"- Thesis: {res['verdict']['thesis']}",
      f"- Citations: {len(res['citations'])} · hallucinations caught: {len(res['hallucinations_caught'])}"
      f" · blocked: {len(res['blocked'])} · quarantined: {len(res['quarantined'])}",
      "", "### Paper portfolio (capital ₹10,00,000)"]
for k, v in pf.items():
    if k in ("disclosure", "forecasts_used"):
        continue
    md.append(f"- **{k}**: `{json.dumps(v, default=str)[:300]}`")
(OUT / "samples.md").write_text("\n".join(md), encoding="utf-8")
print(f"wrote {OUT}")
