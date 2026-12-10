"""Named groups of *expected* failures, used wherever the desk degrades gracefully.

FlashCash depends on live public sources (NSE, RBI, Yahoo Finance, news RSS), optional local models
and an optional LLM provider. When one of them fails, only the affected feature degrades (an empty
section, the last cached copy, the rules-only guard, an abstaining agent) and the request still
succeeds. Catching these groups instead of a bare ``Exception`` keeps genuine programming errors
visible.

``Exception`` itself is caught in exactly two situations:

* the top frame of a background thread (desk runs, chat runs, the watcher loop, the warm-up),
  where an uncaught error would otherwise end the thread silently; each logs the full traceback;
* wrappers that record the failure and then re-raise it (the run pipeline marks the run as
  failed; the cache serves a stale copy if one exists).
"""

from __future__ import annotations

import sqlite3
import subprocess

from langchain_core.exceptions import LangChainException
from openai import OpenAIError
from yfinance.exceptions import YFException


class ProviderError(RuntimeError):
    """An LLM provider answered, but not with a usable result."""


class NoPriceDataError(RuntimeError):
    """A price source returned no rows for a ticker (empty or throttled response, or not in the dataset)."""


# Number and date parsing of scraped values ("1,234.5", "17-Nov-2026", "-").
PARSE_ERRORS: tuple[type[Exception], ...] = (ValueError, TypeError, OverflowError)

# Live data sources. Network failures arrive as OSError (requests and curl_cffi both subclass it);
# Yahoo Finance raises YFException, or answers with no rows when it throttles a client (NoPriceDataError);
# malformed or partial payloads surface as lookup, type or value errors because missing fields
# arrive as None or absent keys.
DATA_ERRORS: tuple[type[Exception], ...] = (
    OSError,
    YFException,
    NoPriceDataError,
    KeyError,
    IndexError,
    AttributeError,
    ZeroDivisionError,
    *PARSE_ERRORS,
)

# Optional local models (DeBERTa, FinBERT): not installed, not downloadable, or failing at inference.
MODEL_ERRORS: tuple[type[Exception], ...] = (ImportError, OSError, RuntimeError, ValueError)

# LLM providers: API errors, the Claude Code CLI (missing binary, timeout, bad JSON) and responses
# that do not validate against the agent's schema (pydantic's ValidationError is a ValueError).
LLM_ERRORS: tuple[type[Exception], ...] = (
    OpenAIError,
    LangChainException,
    ProviderError,
    subprocess.SubprocessError,
    OSError,
    KeyError,
    *PARSE_ERRORS,
)

# The local SQLite run store.
STORE_ERRORS: tuple[type[Exception], ...] = (sqlite3.Error, OSError, KeyError, *PARSE_ERRORS)
