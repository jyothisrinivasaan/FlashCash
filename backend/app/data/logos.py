"""Real company logos, resolved once per symbol and served from our own cache.

Fallback chain (best quality first):
  1. Official logo on Wikimedia Commons, matched by ISIN via Wikidata (P946 -> P154), rendered as a 256 px PNG
  2. The company's own website icon (apple-touch-icon / large <link rel=icon>), website from Wikidata P856 or Yahoo profile
  3. Google's favicon service for the same domain (256 px)
If nothing usable is found, the caller falls back to the initials badge.
Results (including 'not found') are cached on disk, so each company is looked up at most once a week.
"""

from __future__ import annotations

import json
import logging
import re
import struct
import threading
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse

import requests

from ..config import CACHE_DIR, USER_AGENT
from ..errors import DATA_ERRORS, PARSE_ERRORS

log = logging.getLogger(__name__)

LOGO_DIR = CACHE_DIR / "logos"
LOGO_DIR.mkdir(parents=True, exist_ok=True)
TTL = 7 * 86400
MIN_BYTES = 600
MIN_PX = 96  # reject 16-64 px favicons: they look blurry as a logo
UA = {"User-Agent": USER_AGENT}
# Wikimedia's robot policy: identify the tool honestly (browser-like agents get HTTP 429)
WM_UA = {"User-Agent": "SignalResearchDesk/1.0 (educational stock-research hackathon project) python-requests"}
WIKIDATA = "https://query.wikidata.org/sparql"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
INDIA = "Q668"


def _pixels(data: bytes, ctype: str) -> int:
    """Smallest side in pixels (SVG counts as infinitely sharp)."""
    if "svg" in ctype:
        return 10_000
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:  # PNG header: width/height in the IHDR chunk
        w, h = struct.unpack(">II", data[16:24])
        return min(w, h)
    if data[:4] == b"\x00\x00\x01\x00" and len(data) >= 6:  # ICO: largest entry (0 means 256)
        n = struct.unpack("<H", data[4:6])[0]
        sizes = [(data[6 + 16 * i] or 256, data[7 + 16 * i] or 256) for i in range(n) if len(data) >= 8 + 16 * i]
        return max((min(s) for s in sizes), default=0)
    try:
        from PIL import Image

        with Image.open(BytesIO(data)) as im:
            if getattr(im, "n_frames", 1) > 1 and im.format == "ICO":  # pick the largest icon in an .ico
                sizes = im.info.get("sizes") or [im.size]
                return max(min(s) for s in sizes)
            return min(im.size)
    except (ImportError, OSError, struct.error, *PARSE_ERRORS):  # Pillow missing, or not a readable image
        return 0


def _wikidata_by_name(name: str) -> tuple[str | None, str | None]:
    """Fallback when the ISIN isn't on Wikidata: search by name, accept only Indian companies with a logo."""
    time.sleep(0.5)  # stay well under Wikimedia's rate limits
    r = requests.get(
        WIKIDATA_API,
        params={"action": "wbsearchentities", "search": name, "language": "en", "type": "item", "limit": 6, "format": "json"},
        headers=WM_UA,
        timeout=15,
    )
    r.raise_for_status()
    ids = [x["id"] for x in r.json().get("search", [])]
    if not ids:
        return None, None
    r = requests.get(
        WIKIDATA_API,
        params={"action": "wbgetentities", "ids": "|".join(ids), "props": "claims|labels", "languages": "en", "format": "json"},
        headers=WM_UA,
        timeout=15,
    )
    r.raise_for_status()
    ents = r.json().get("entities", {})
    from rapidfuzz import fuzz

    for qid in ids:
        c = ents.get(qid, {}).get("claims", {})
        label = ents.get(qid, {}).get("labels", {}).get("en", {}).get("value", "")
        countries = {x["mainsnak"].get("datavalue", {}).get("value", {}).get("id") for x in c.get("P17", [])}
        if "P154" not in c or INDIA not in countries or fuzz.token_set_ratio(label.lower(), name.lower()) < 85:
            continue
        logo_file = c["P154"][0]["mainsnak"]["datavalue"]["value"]
        site = (c.get("P856") or [{}])[0].get("mainsnak", {}).get("datavalue", {}).get("value")
        return "https://commons.wikimedia.org/wiki/Special:FilePath/" + quote(logo_file), site
    return None, None


def _isin(symbol: str) -> str | None:
    from .listing import equities

    row = next((r for r in equities() if r["symbol"] == symbol.upper()), None)
    return row.get("isin") if row else None


def _wikidata(isin: str) -> tuple[str | None, str | None]:
    """(logo file URL, official website) for the company with this ISIN."""
    safe_isin = isin.replace('"', "")
    q = f'SELECT ?logo ?site WHERE {{ ?c wdt:P946 "{safe_isin}" . OPTIONAL {{ ?c wdt:P154 ?logo }} OPTIONAL {{ ?c wdt:P856 ?site }} }} LIMIT 1'
    r = requests.get(WIKIDATA, params={"query": q}, headers={**WM_UA, "Accept": "application/sparql-results+json"}, timeout=15)
    r.raise_for_status()
    rows = r.json()["results"]["bindings"]
    if not rows:
        return None, None
    return rows[0].get("logo", {}).get("value"), rows[0].get("site", {}).get("value")


def _commons_png(file_url: str) -> str:
    """Special:FilePath URL -> 256 px PNG rendering (also works for SVG logos)."""
    url = file_url.replace("http://", "https://")
    return url + ("&" if "?" in url else "?") + "width=512"


def _site_icons(site: str) -> list[str]:
    """Large icons advertised by the company's homepage, biggest first."""
    try:
        html = requests.get(site, headers=UA, timeout=12).text[:300_000]
    except DATA_ERRORS:
        return []
    found = []
    for tag in re.findall(r"<link[^>]+>", html, re.I):
        rel = (re.search(r'rel=["\']([^"\']+)', tag, re.I) or [None, ""])[1].lower()
        href = (re.search(r'href=["\']([^"\']+)', tag, re.I) or [None, ""])[1]
        if not href or "icon" not in rel:
            continue
        size = re.search(r'sizes=["\'](\d+)', tag, re.I)
        score = int(size.group(1)) if size else (180 if "apple-touch" in rel else 32)
        found.append((score, urljoin(site, href)))
    found.append((180, urljoin(site, "/apple-touch-icon.png")))
    return [u for _, u in sorted(found, key=lambda x: -x[0])]


def _fetch_image(url: str) -> tuple[bytes, str] | None:
    vector_source = "wikimedia.org" in url  # official vector logos, rendered by Wikimedia: always crisp
    headers = WM_UA if vector_source else UA
    r = None
    for attempt in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
        except DATA_ERRORS:
            return None
        if r.status_code != 429:
            break
        time.sleep(2 * (attempt + 1))  # polite back-off when rate-limited
    ctype = r.headers.get("content-type", "").split(";")[0].strip().lower()
    if r.status_code != 200 or not ctype.startswith("image/") or len(r.content) < MIN_BYTES:
        return None
    if not vector_source and _pixels(r.content, ctype) < MIN_PX:  # only favicons need the size test
        return None
    return r.content, ctype


def _website(symbol: str, wd_site: str | None) -> str | None:
    if wd_site:
        return wd_site
    try:
        from ..metrics.common import yf_bundle

        return (yf_bundle(symbol).get("info") or {}).get("website")
    except DATA_ERRORS:
        return None


_pending: set[str] = set()
_pending_lock = threading.Lock()
_external = threading.Semaphore(1)  # one external lookup at a time: polite to Wikimedia, avoids 429s


def cached_logo(symbol: str) -> tuple[bytes, str, str] | str | None:
    """Instant: the cached logo, None if known to have no logo, or 'pending' if not resolved yet."""
    meta_path = _meta_path(symbol.upper())
    if not meta_path.exists():
        return "pending"
    meta = json.loads(meta_path.read_text())
    if not meta.get("file"):
        return None
    p = LOGO_DIR / meta["file"]
    return (p.read_bytes(), meta["type"], meta["source"]) if p.exists() else "pending"


def resolve_in_background(symbol: str) -> None:
    sym = symbol.upper()
    with _pending_lock:
        if sym in _pending:
            return
        _pending.add(sym)

    def work() -> None:
        try:
            with _external:
                resolve_logo(sym)
        except Exception:  # thread boundary: a failed lookup only means the initials badge stays
            log.warning("logo resolution failed for %s", sym, exc_info=True)
        finally:
            with _pending_lock:
                _pending.discard(sym)

    threading.Thread(target=work, daemon=True).start()


def prewarm(symbols: list[str]) -> None:
    """Resolve logos for the core universe at startup, one at a time."""

    def work() -> None:
        for s in symbols:
            if cached_logo(s) == "pending":
                try:
                    with _external:
                        resolve_logo(s)
                except Exception:  # thread boundary: one company's failure must not stop the others
                    log.warning("logo prewarm failed for %s", s, exc_info=True)
                time.sleep(1)

    threading.Thread(target=work, daemon=True).start()


IMAGE_EXT = {
    "image/png": "png",
    "image/svg+xml": "svg",
    "image/jpeg": "jpg",
    "image/webp": "webp",
    "image/x-icon": "ico",
    "image/vnd.microsoft.icon": "ico",
    "image/gif": "gif",
}


def _meta_path(sym: str) -> Path:
    return LOGO_DIR / f"{re.sub(r'[^A-Z0-9&-]', '_', sym)}.json"


def _from_disk(meta_path: Path) -> tuple[bytes, str, str] | str | None:
    """A fresh cached result: the logo, None for a remembered 'no logo', or 'stale' when it must be looked up."""
    if not meta_path.exists():
        return "stale"
    meta = json.loads(meta_path.read_text())
    ttl = TTL if meta.get("file") else 86400  # re-check 'no logo found' daily
    if time.time() - meta_path.stat().st_mtime >= ttl:
        return "stale"
    if not meta.get("file"):
        return None
    p = LOGO_DIR / meta["file"]
    return (p.read_bytes(), meta["type"], meta["source"]) if p.exists() else "stale"


def _wikidata_logo(sym: str) -> tuple[str | None, str | None, bool]:
    """(logo file URL, website, had_error): by ISIN first, then by company name."""
    wd_logo = wd_site = None
    had_error = False  # a transient failure (e.g. a rate limit) must not be remembered as 'no logo'
    isin = _isin(sym)
    if isin:
        try:
            wd_logo, wd_site = _wikidata(isin)
        except DATA_ERRORS:
            had_error = True
            log.info("wikidata lookup failed for %s", sym, exc_info=True)
    if wd_logo:
        return wd_logo, wd_site, had_error
    try:
        from .listing import equities

        row = next((r for r in equities() if r["symbol"] == sym), None)
        name = re.sub(r"\s+(limited|ltd\.?)$", "", (row or {}).get("name", ""), flags=re.I)
        if name:
            wd_logo, site2 = _wikidata_by_name(name)
            wd_site = wd_site or site2
    except DATA_ERRORS:
        had_error = True
        log.info("wikidata name search failed for %s", sym, exc_info=True)
    return wd_logo, wd_site, had_error


def _candidates(sym: str, wd_logo: str | None, wd_site: str | None) -> list[tuple[str, str]]:
    """Image URLs to try, best first: the official logo, the website's own icons, then Google's favicon service."""
    out: list[tuple[str, str]] = []
    if wd_logo:
        out.append((_commons_png(wd_logo), "Wikimedia Commons (official logo)"))
    site = _website(sym, wd_site)
    if site:
        if not site.startswith("http"):
            site = "https://" + site
        out += [(u, "company website") for u in _site_icons(site)[:4]]
        out.append((f"https://www.google.com/s2/favicons?domain={quote(urlparse(site).netloc)}&sz=256", "Google favicon service"))
    return out


def resolve_logo(symbol: str) -> tuple[bytes, str, str] | None:
    """(image bytes, content type, source label) or None. Cached on disk."""
    sym = symbol.upper()
    meta_path = _meta_path(sym)
    cached = _from_disk(meta_path)
    if cached != "stale":
        return cached if not isinstance(cached, str) else None
    wd_logo, wd_site, had_error = _wikidata_logo(sym)
    for url, source in _candidates(sym, wd_logo, wd_site):
        got = _fetch_image(url)
        if got:
            data, ctype = got
            fname = f"{meta_path.stem}.{IMAGE_EXT.get(ctype, 'img')}"
            (LOGO_DIR / fname).write_bytes(data)
            meta_path.write_text(json.dumps({"file": fname, "type": ctype, "source": source, "url": url}))
            return data, ctype, source
    if not had_error:
        meta_path.write_text(json.dumps({"file": None}))
    return None
