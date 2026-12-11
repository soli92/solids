"""`GET /api/stato-dati`: one row per source with an explicit state (failed and disabled kept apart).

Thin wrapper: it reads the panels WITHOUT waiting for any read (`panels_without_waiting`: the state
of every source at its last read) and delegates to `visual.data_status`. With `observe()`, like
`/api/state`, the answer waited for the collectors' deadlines and the section reached the screen
after the second the dashboard guarantees (test_latenza_sse).
"""
from __future__ import annotations

from visual.data_status import data_status, disabled_from_config


def _data_status(h) -> None:
    panels = h.dashboard.panels_without_waiting()
    try:
        active = h.dashboard.active_capabilities()
    except OSError:
        active = None          # unreadable config: no source declares itself disabled
    disabled = disabled_from_config(panels, active) if active is not None else {}
    h._json(data_status(panels, disabled))


ROUTES_GET = {"/api/stato-dati": _data_status}
