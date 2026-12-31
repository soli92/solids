"""`GET /api/console`: the agent console, composed from the state the plancia already reads (EP-134).

Thin wrapper over `visual.console.compose`; read-only, like `/api/fatti`.
"""
from __future__ import annotations

from visual.console import compose


def _console(h) -> None:
    h._json(compose(h.dashboard.observe()))


ROUTES_GET = {"/api/console": _console}
