"""The conversation with the factory (EP-134, ADR-EP134-001): one thread in memory over `Submitter`.

`GET /api/chat` reads the thread; `POST /api/chat` queues a message with the answers of `/api/invia`;
`POST /api/chat/ferma` stops a message; `POST /api/chat/nuovo` starts a new thread. None of them writes a
file: a message asks the session to act, like a command.
"""
from __future__ import annotations

import json

#: HTTP code per outcome: the same as `/api/invia` (visual/api/writing.py), plus the verbs of the thread.
CODES = {"conferma-richiesta": 409, "non-disponibile": 503, "occupato": 409, "argomento-mancante": 422,
         "nessun-turno": 404, "nessun-messaggio": 404}


def _body(h) -> dict | None:
    length = int(h.headers.get("Content-Length") or 0)
    if length > 64_000:
        h._json({"error": "richiesta troppo grande"}, 413)
        return None
    try:
        body = json.loads(h.rfile.read(length) or b"{}")
    except json.JSONDecodeError:
        h._json({"error": "corpo non JSON"}, 400)
        return None
    if not isinstance(body, dict):
        h._json({"error": "corpo non JSON"}, 400)
        return None
    return body


def _reply(h, outcome: dict) -> None:
    h._json(outcome, CODES.get(outcome.get("status", ""), 202))


def _read(h) -> None:
    h._json(h.dashboard.chat.view())


def _send(h) -> None:
    body = _body(h)
    if body is None:
        return
    text = str(body.get("text") or "").strip()
    if not text:
        return h._json({"error": "campo `text` mancante o vuoto"}, 400)
    _reply(h, h.dashboard.chat.send(text, confirm=bool(body.get("confirm"))))


def _stop(h) -> None:
    body = _body(h)
    if body is None:
        return
    message = str(body.get("message") or "").strip()
    if not message:
        return h._json({"error": "campo `message` mancante o vuoto"}, 400)
    _reply(h, h.dashboard.chat.stop(message))


def _new(h) -> None:
    if _body(h) is None:
        return
    _reply(h, h.dashboard.chat.reset())


ROUTES_GET = {"/api/chat": _read}
ROUTES_POST = {"/api/chat": _send, "/api/chat/ferma": _stop, "/api/chat/nuovo": _new}
