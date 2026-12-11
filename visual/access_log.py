"""Access log of the plancia: opt-in, off by default.

It is the plancia's ONLY write and must be named as an exception to the read-only
principle: the rest of the package writes nothing. It exists because without it the question
«was the plancia ever open while something was happening?» cannot be answered from the data.

What it records, per request: `ts` (UTC), `metodo` (method) and `rotta` (route) NORMALISED
(`/api/state`, never the query string). Never the IP, never the absolute path of the root,
never a TSK name: unknown routes and static files collapse to `/altro` and `/static`. The
record keys `metodo` and `rotta` are the on-disk file format and stay as written.

Destination: `analytics/plancia-accessi-YYYYMMDD.jsonl`, outside version control, one file
per day, no `:` in the name (Windows portability). At start-up the files older than
`RETENTION_DAYS` are deleted. Best-effort writing: a full disk or an unwritable path
does not bring the plancia down. With the flag off there is no file and no write.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

RETENTION_DAYS = 14
FILE_PREFIX = "plancia-accessi-"
KNOWN_ROUTES = {"/", "/api/state", "/api/identity", "/healthz", "/coordinamento/vista",
                "/api/voce", "/api/invia", "/api/rispondi",
                "/api/grafo/cerca", "/api/grafo/nodo"}


def is_enabled(root: Path) -> bool:
    """`visual_channel.registro_accessi.enabled` in factory.config.yaml. Unreadable = off."""
    try:
        text = (root / "factory.config.yaml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    block = re.search(r"^visual_channel:\s*\n((?:[ \t].*\n?|\s*\n)*)", text, re.M)
    if not block:
        return False
    sub = re.search(r"^  registro_accessi:\s*(?:#.*)?\n((?:    .*\n?|[ \t]*\n)*)",
                    block.group(1), re.M)
    if not sub:
        return False
    return re.search(r"^    enabled:\s*true\b", sub.group(1), re.M) is not None


def normalize(route: str) -> str:
    """Route admitted in the log. Anything not known loses its name."""
    if route in KNOWN_ROUTES:
        return route
    if route.startswith("/api/grafo/"):
        return "/api/grafo/altro"
    if route.startswith("/api/"):
        return "/api/altro"
    return "/static" if "." in route.rsplit("/", 1)[-1] else "/altro"


class AccessLog:
    def __init__(self, directory: Path, enabled: bool) -> None:
        self.directory, self.enabled = directory, enabled
        self._lock = threading.Lock()
        if enabled:
            self._prune()

    def file_name(self, when: datetime) -> str:
        return f"{FILE_PREFIX}{when:%Y%m%d}.jsonl"

    def _prune(self) -> None:
        limit = datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)
        try:
            for f in self.directory.glob(f"{FILE_PREFIX}*.jsonl"):
                m = re.fullmatch(rf"{re.escape(FILE_PREFIX)}(\d{{8}})\.jsonl", f.name)
                if m and datetime.strptime(m.group(1), "%Y%m%d").replace(
                        tzinfo=timezone.utc) < limit:
                    f.unlink()
        except (OSError, ValueError):
            pass

    def record(self, method: str, route: str) -> None:
        if not self.enabled:
            return
        now = datetime.now(timezone.utc)
        line = json.dumps({"ts": now.isoformat(timespec="seconds"), "metodo": method,
                           "rotta": normalize(route)}, ensure_ascii=False)
        try:
            with self._lock:
                self.directory.mkdir(parents=True, exist_ok=True)
                with open(self.directory / self.file_name(now), "a", encoding="utf-8") as f:
                    f.write(line + "\n")
        except Exception:      # noqa: BLE001 — best-effort: the plancia does not fall over a log
            pass
