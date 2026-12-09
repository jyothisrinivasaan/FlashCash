# Security

FlashCash reads untrusted text (news, social posts, filings) and feeds it to LLM agents, so security is part of the design rather than an afterthought.

## Untrusted content

| Threat | Control | Where |
|---|---|---|
| Prompt injection in a news item or filing | 5-layer guard: HTML/comment stripping, regex + DeBERTa injection classifier, quarantine, spotlighting (untrusted text is fenced and labelled as data), schema-validated structured outputs | `backend/app/guard/` |
| Fake or unverified rumours moving a forecast | Source tiers (official > major outlet > unverified), cross-source corroboration, MinHash hype-cluster detection; unverified items are quarantined and cannot move the forecast | `backend/app/guard/`, `backend/app/graph/pipeline.py` |
| LLM overriding the model | The judge may shift the calibrated ML probability by at most ±0.4 log-odds; every claim must cite retrieved evidence | `backend/app/config.py`, `backend/app/agents/` |

## Application

- **Secrets**: API keys are read from environment variables or `backend/.env`, which is git-ignored (`.env.example` holds placeholders only). The container receives keys via `--env-file` at run time; none are baked into the image.
- **Transport**: the deployment sits behind Caddy with automatic HTTPS.
- **Headers**: every response sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` and `Cross-Origin-Opener-Policy`.
- **CORS**: restricted to an allow-list (`CORS_ORIGINS`, default: the local Vite dev server only); the deployed UI is same-origin.
- **Input validation**: request bodies are Pydantic models with length limits; unknown symbols return 404, never a stack trace.
- **Strict JSON**: non-finite numbers from live data are serialised as `null`, so malformed responses cannot reach the browser.
- **No real money**: paper trading only; there is no brokerage integration and no user account or personal data store.
- **Cost guard**: LLM spend is logged per agent and cached; Judge Mode has a kill switch.

## Reporting

Please open a private security advisory on the GitHub repository rather than a public issue.
