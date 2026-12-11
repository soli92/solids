"""Static serving of the committed frontend bundle (`visual/static/dist/`).

Read-only and stdlib only: the server never runs node or npm, it just hands out the files
that were built and committed. The bundle is the page served on `/` (its files under `/assets/`).
`/next/`, where the bundle lived before the swap, only redirects to `/`.

Cache policy: bundle file names are NOT hashed (stable names, for reproducibility), so a long
cache would pin a stale build. Every file is sent with `Cache-Control: no-cache` plus an ETag:
the browser revalidates each time and gets a cheap 304 when nothing changed.
"""
from __future__ import annotations

import hashlib
import mimetypes
import re
from pathlib import Path

DIST = Path(__file__).parent / "static" / "dist"
PREVIOUS_PREFIX = "/next"


def is_bundle_route(route: str) -> bool:
    """`True` for the URLs the bundle answers: the page itself and everything under `/assets/`."""
    return route in ("/", "/index.html") or route.startswith("/assets/")


_MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".map": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
}



_PERCENT = re.compile(rb"%([0-9A-Fa-f]{2})")


def unquote(text: str) -> str:
    """Percent-decode `text` (UTF-8). Local on purpose: no module under visual/ imports urllib."""
    raw = _PERCENT.sub(lambda m: bytes([int(m.group(1), 16)]), text.encode("utf-8"))
    return raw.decode("utf-8", errors="replace")


def resolve(rel: str, root: Path = DIST) -> Path | None:
    """The file under `root` for the URL remainder `rel`, or None.

    Rejects `..` (plain or percent-encoded, also double-encoded), backslashes, NUL bytes and
    any path that, once symlinks are resolved, leaves `root`.
    """
    decoded = rel
    for _ in range(2):          # a double-encoded `%252e%252e` must not slip through
        decoded = unquote(decoded)
    if "\x00" in decoded or "\\" in decoded:
        return None
    parts = [p for p in decoded.split("/") if p not in ("", ".")]
    if ".." in parts:
        return None
    base = root.resolve()
    target = (base.joinpath(*parts) if parts else base / "index.html").resolve()
    if base not in target.parents or not target.is_file():
        return None
    return target


def mime_of(path: Path) -> str:
    return _MIME.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"


def etag_of(body: bytes) -> str:
    return '"' + hashlib.sha256(body).hexdigest()[:20] + '"'
