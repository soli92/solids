"""Read routes of the dashboard: state, identity, health, coordination view."""
from __future__ import annotations

from visual.collectors.coordination import current_view


def _state(h) -> None:
    h._json(h.dashboard.observe())


def _identity(h) -> None:
    h._json(h.dashboard.identity())


def _health(h) -> None:
    h._send(200, b"ok", "text/plain; charset=utf-8")


def _coordination_view(h) -> None:
    # The page produced by the engine at the last successful measurement, served as it is:
    # it is self-sufficient and its numbers are the same as the panel's. Never a view
    # of a previous measurement after an L0 deviation: `current_view` only reads the
    # outcome of the last fingerprint.
    view = current_view(h.dashboard.root)
    if view is None:
        return h._send(404, "nessuna vista del coordinamento: il riquadro "
                       "dichiara perché".encode(), "text/plain; charset=utf-8")
    h._send(200, view.read_bytes(), "text/html; charset=utf-8")


ROUTES_GET = {
    "/api/state": _state,
    "/api/identity": _identity,
    "/healthz": _health,
    "/coordinamento/vista": _coordination_view,
}
