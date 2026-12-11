"""`GET /api/fatti`: the facts of the report, verbatim from the collectors.

Thin wrapper: it reads the panels as `/api/state` does and delegates to `visual.facts`;
the answer also carries the `plan` of the deterministic composer.
"""
from __future__ import annotations

from visual.composition import compose_from_facts
from visual.data_status import disabled_from_config
from visual.facts import facts_from_panels


def _facts(h) -> None:
    panels = h.dashboard.observe()["panels"]
    try:
        active = h.dashboard.active_capabilities()
    except OSError:
        active = None
    disabled = disabled_from_config(panels, active) if active is not None else {}
    payload = facts_from_panels(panels, disabled)
    payload["plan"] = compose_from_facts(payload, panels)
    h._json(payload)


ROUTES_GET = {"/api/fatti": _facts}
