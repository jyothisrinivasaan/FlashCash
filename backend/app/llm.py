"""OpenRouter LLM access with: typed outputs, abstain-on-invalid, disk cache, cost log.

Design (from studying ai-hedge-fund's LLM contract):
- Every agent call declares a Pydantic schema. Invalid output -> one repair retry
  -> abstain (returns None). An agent abstaining never crashes the run.
- Cache key includes CONTRACT_VERSION, model, schema and full prompt, so cached
  answers are never reused across changed semantics.
- Token usage + cost (as reported by OpenRouter) is logged per run for the UI.
"""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import threading
import time
from typing import TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from .config import DB_PATH, MODEL_FAST, MODEL_STRONG, OPENROUTER_API_KEY, OPENROUTER_BASE_URL

log = logging.getLogger(__name__)

CONTRACT_VERSION = 1
T = TypeVar("T", bound=BaseModel)

_lock = threading.Lock()


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.execute("""CREATE TABLE IF NOT EXISTS llm_cache(
        key TEXT PRIMARY KEY, response TEXT, created REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS llm_cost(
        ts REAL, run_id TEXT, agent TEXT, model TEXT,
        prompt_tokens INT, completion_tokens INT, cost_usd REAL, cached INT)""")
    return con


def _openrouter_ok() -> bool:
    return bool(OPENROUTER_API_KEY and MODEL_FAST and "your-key" not in OPENROUTER_API_KEY)


def _claude_bin() -> str | None:
    """Claude Code CLI (headless `claude -p`): lets this machine's Claude Code login act as the LLM."""
    import glob
    import os
    import shutil

    if os.getenv("CLAUDE_BIN"):
        return os.getenv("CLAUDE_BIN")
    found = shutil.which("claude")
    if found:
        return found
    hits = sorted(glob.glob(os.path.expanduser("~/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude*")))
    return hits[-1] if hits else None


def provider() -> str:
    """openrouter (if a real key is set) > claude_code (local CLI) > offline."""
    import os

    forced = os.getenv("LLM_PROVIDER", "").strip().lower()
    if forced in ("openrouter", "claude_code", "offline"):
        return forced
    if _openrouter_ok():
        return "openrouter"
    if _claude_bin():
        return "claude_code"
    return "offline"


def llm_available() -> bool:
    return provider() != "offline"


def model_names() -> tuple[str, str]:
    if provider() == "claude_code":
        return "claude-code:haiku", "claude-code:sonnet"
    return MODEL_FAST, MODEL_STRONG


def _claude_code_invoke(system: str, user: str, tier: str, timeout: int = 180) -> tuple[str, dict]:
    import json as _json
    import subprocess

    from .config import CACHE_DIR

    sandbox = CACHE_DIR / "claude_sandbox"  # empty working dir: no project files or instructions leak in
    sandbox.mkdir(exist_ok=True)
    prompt = f"{system}\n\n---\n\n{user}"
    cmd = [_claude_bin(), "-p", "--output-format", "json", "--max-turns", "1", "--model", "sonnet" if tier == "strong" else "haiku"]
    proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=timeout, cwd=str(sandbox))
    out = _json.loads(proc.stdout or "{}")
    usage = out.get("usage") or {}
    meta = {
        "prompt_tokens": int(usage.get("input_tokens") or 0) + int(usage.get("cache_read_input_tokens") or 0),
        "completion_tokens": int(usage.get("output_tokens") or 0),
        "cost": float(out.get("total_cost_usd") or 0),
    }
    if out.get("is_error") or "result" not in out:
        raise RuntimeError(f"claude -p failed: {(proc.stderr or proc.stdout)[:300]}")
    return str(out["result"]), meta


def get_chat(tier: str = "fast", max_tokens: int = 900) -> ChatOpenAI:
    model = MODEL_STRONG if tier == "strong" else MODEL_FAST
    return ChatOpenAI(
        model=model,
        base_url=OPENROUTER_BASE_URL,
        api_key=OPENROUTER_API_KEY,
        temperature=0.2,
        max_tokens=max_tokens,
        timeout=90,
        max_retries=2,
        default_headers={"X-Title": "promptwaves research desk"},
        # ask OpenRouter to include cost in the usage block
        # (OpenRouter-only field: other providers may reject unknown body fields)
        extra_body={"usage": {"include": True}} if "openrouter" in OPENROUTER_BASE_URL else None,
    )


def _key(model: str, schema: type[BaseModel], system: str, user: str) -> str:
    raw = json.dumps([CONTRACT_VERSION, model, schema.__name__, schema.model_json_schema(), system, user])
    return hashlib.sha256(raw.encode()).hexdigest()


def _extract_json(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end != -1 else text


def call_structured(
    schema: type[T],
    system: str,
    user: str,
    *,
    agent: str,
    run_id: str = "",
    tier: str = "fast",
    max_tokens: int = 900,
) -> T | None:
    """Call the LLM and return a validated `schema` instance, or None (abstain)."""
    if not llm_available():
        return None
    fast, strong = model_names()
    model = strong if tier == "strong" else fast
    key = _key(model, schema, system, user)
    con = _db()

    row = con.execute("SELECT response FROM llm_cache WHERE key=?", (key,)).fetchone()
    if row:
        with _lock:
            con.execute("INSERT INTO llm_cost VALUES(?,?,?,?,?,?,?,?)", (time.time(), run_id, agent, model, 0, 0, 0.0, 1))
            con.commit()
        return schema.model_validate_json(row[0])

    sys_prompt = (
        system
        + "\n\nRespond with ONLY a JSON object matching this JSON Schema (no prose, no markdown):\n"
        + json.dumps(schema.model_json_schema())
    )
    use_cli = provider() == "claude_code"
    chat = None if use_cli else get_chat(tier, max_tokens)
    messages = [SystemMessage(sys_prompt), HumanMessage(user)]
    user_text = user

    for _attempt in range(2):
        try:
            if use_cli:
                content, usage = _claude_code_invoke(sys_prompt, user_text, tier)
            else:
                resp = chat.invoke(messages)
                content = str(resp.content)
                usage = (resp.response_metadata or {}).get("token_usage") or {}
        except Exception as e:
            log.debug("call_structured: degraded gracefully", exc_info=True)
            log.warning(f"[llm] {agent} call failed ({type(e).__name__}: {str(e)[:200]}); agent abstains")
            return None
        cost = float(usage.get("cost") or 0.0)
        with _lock:
            con.execute(
                "INSERT INTO llm_cost VALUES(?,?,?,?,?,?,?,?)",
                (
                    time.time(),
                    run_id,
                    agent,
                    model,
                    int(usage.get("prompt_tokens") or 0),
                    int(usage.get("completion_tokens") or 0),
                    cost,
                    0,
                ),
            )
            con.commit()
        try:
            obj = schema.model_validate_json(_extract_json(content))
            with _lock:
                con.execute("INSERT OR REPLACE INTO llm_cache VALUES(?,?,?)", (key, obj.model_dump_json(), time.time()))
                con.commit()
            return obj
        except (ValidationError, ValueError) as e:
            fix = f"Your output was invalid: {str(e)[:500]}. Return ONLY valid JSON."
            if use_cli:
                user_text = f"{user}\n\n{fix}"
            else:
                messages += [resp, HumanMessage(fix)]
    return None  # abstain


def cost_summary(run_id: str | None = None) -> dict:
    con = _db()
    q = "SELECT agent, model, SUM(prompt_tokens), SUM(completion_tokens), SUM(cost_usd), SUM(cached), COUNT(*) FROM llm_cost"
    args: tuple = ()
    if run_id:
        q += " WHERE run_id=?"
        args = (run_id,)
    rows = con.execute(q + " GROUP BY agent, model", args).fetchall()
    per_agent = [
        {
            "agent": a,
            "model": m,
            "prompt_tokens": p or 0,
            "completion_tokens": c or 0,
            "cost_usd": round(cost or 0, 5),
            "cache_hits": h or 0,
            "calls": n,
        }
        for a, m, p, c, cost, h, n in rows
    ]
    return {
        "per_agent": per_agent,
        "total_cost_usd": round(sum(r["cost_usd"] for r in per_agent), 5),
        "total_tokens": sum(r["prompt_tokens"] + r["completion_tokens"] for r in per_agent),
    }
