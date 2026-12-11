"""POST verbs that end in `FactoryRuntime.submit()` or in the voice channel lifecycle.

These three do not touch files: they ask the session to act. The actions the dashboard executes by
itself (ADR-EP121-001, revocation of US-288) live elsewhere and write only through the single point
`visual/writer.py`: today `/api/rilievi/azione` in `visual/api/findings.py`.
"""
from __future__ import annotations

import json


def _voice(h) -> None:
    # Turning a synthesiser on is not writing to the factory state:
    # it is the lifecycle of a local consumer. US-288 stays intact.
    length = int(h.headers.get("Content-Length") or 0)
    try:
        body = json.loads(h.rfile.read(length) or b"{}")
    except json.JSONDecodeError:
        return h._json({"error": "corpo non JSON"}, 400)
    voice = h.dashboard.voice
    outcome = voice.activate() if body.get("enable") else voice.deactivate()
    return h._json(outcome, 200 if outcome.get("available") else 503)


def _send_or_reply(h, route: str) -> None:
    length = int(h.headers.get("Content-Length") or 0)
    if length > 64_000:
        return h._json({"error": "richiesta troppo grande"}, 413)
    try:
        body = json.loads(h.rfile.read(length) or b"{}")
    except json.JSONDecodeError:
        return h._json({"error": "corpo non JSON"}, 400)

    text = str(body.get("text") or "").strip()
    if not text:
        return h._json({"error": "campo `text` mancante o vuoto"}, 400)

    submitter = h.dashboard.submitter
    outcome = (submitter.reply(text) if route == "/api/rispondi"
               else submitter.send(text, confirm=bool(body.get("confirm"))))
    codes = {"conferma-richiesta": 409, "non-disponibile": 503, "occupato": 409,
             "nessun-gate": 409, "argomento-mancante": 422}
    return h._json(outcome, codes.get(outcome["status"], 202))


ROUTES_POST = {
    "/api/voce": _voice,
    "/api/invia": lambda h: _send_or_reply(h, "/api/invia"),
    "/api/rispondi": lambda h: _send_or_reply(h, "/api/rispondi"),
}
