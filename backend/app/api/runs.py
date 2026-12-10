"""Starting a desk run in the background, shared by the analysis and feed endpoints."""

from __future__ import annotations

import logging
import threading
import uuid

from ..data.universe import get_stock
from ..graph import runtime
from ..graph.pipeline import run_analysis

log = logging.getLogger(__name__)


def start_analysis(symbol: str, lang: str) -> str:
    """Register a run for `symbol` and execute the pipeline on a daemon thread.

    Raises KeyError for an unknown symbol. Progress and failures are reported through the run's
    event stream, so the caller only needs the run id.
    """
    get_stock(symbol)
    run_id = uuid.uuid4().hex[:12]
    runtime.start_run(run_id, symbol.upper())

    def work() -> None:
        try:
            run_analysis(symbol, lang, run_id)
        except Exception:  # thread boundary: the pipeline has already emitted an error event
            log.warning("run %s failed", run_id, exc_info=True)

    threading.Thread(target=work, daemon=True).start()
    return run_id
