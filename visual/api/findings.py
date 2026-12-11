"""Findings of the voice review: reading the candidates and executing the directives.

`GET /api/rilievi` always answers 200 with `observable`. If the extractor did not run (or its state
cannot be read) `observable` is false, `candidates` is null and `reason` says why: an empty list
would mean "the extractor looked and found nothing", which is different news. The field
`actions` says whether confirm, reclassify and discard can be done and, if not, why (for example
no minutes declared for the session).

`POST /api/rilievi/azione`: `{action, id, class?, reason?}`. The dashboard executes the directive
by itself (`visual/findings_actions.py`), without a session per click and without a turn. Codes: 200
executed; 409 refused (the refusal text, nothing modified), conflict with another writer, or
unavailable (session or declared minutes gone between the read and the click: it is a state
conflict, not a fault); 503 only if the review module cannot be imported (service fault); 400
invalid request.
"""
from __future__ import annotations

import json

from visual.collectors.findings import observable_candidates


def _findings(h) -> None:
    from visual.findings_actions import actions_status
    h._json({**observable_candidates(), "actions": actions_status()})


def _action(h) -> None:
    from visual import findings_actions, writer
    length = int(h.headers.get("Content-Length") or 0)
    if length > 16_000:
        return h._json({"status": "rifiutato", "reason": "richiesta troppo grande"}, 413)
    try:
        body = json.loads(h.rfile.read(length) or b"{}")
        assert isinstance(body, dict)
    except (json.JSONDecodeError, AssertionError):
        return h._json({"status": "rifiutato", "reason": "corpo non JSON"}, 400)
    try:
        from voice.review.direttive import DirettivaRifiutata
    except ImportError as e:                       # voice module missing
        return h._json({"status": "non-disponibile", "reason": f"modulo della review non importabile: {e}"}, 503)
    try:
        outcome = findings_actions.execute(str(body.get("action") or ""), str(body.get("id") or ""),
                                           finding_class=body.get("class") or None,
                                           reason=body.get("reason") or None)
    except findings_actions.ActionUnavailable as e:
        return h._json({"status": "non-disponibile", "reason": str(e)}, 409)
    except (findings_actions.FindingError, DirettivaRifiutata) as e:
        return h._json({"status": "rifiutato", "reason": str(e)}, 409)
    except writer.WriteConflict as e:
        return h._json({"status": "conflitto", "reason": str(e)}, 409)
    return h._json({"status": "eseguito", "result": outcome}, 200)


ROUTES_GET = {"/api/rilievi": _findings}
ROUTES_POST = {"/api/rilievi/azione": _action}
