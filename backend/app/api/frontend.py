"""Serve the built React app from the same origin as the API (single-container deploy)."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

DEFAULT_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"


def mount_frontend(app: FastAPI) -> None:
    """Mount `frontend/dist` if it exists. Register this last: its catch-all route answers every
    path no API route claimed, returning the file if it exists and `index.html` otherwise, so
    client-side routes survive a page reload. Paths are resolved and confined to the build folder."""
    dist = Path(os.getenv("FRONTEND_DIST", DEFAULT_DIST))
    if not (dist / "index.html").exists():
        return
    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    root = dist.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(404, "not found")
        f = (dist / path).resolve()
        if path and f.is_file() and root in f.parents:
            return FileResponse(f)
        return FileResponse(dist / "index.html")
