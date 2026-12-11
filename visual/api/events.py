"""Dashboard push channel: `GET /api/eventi`, `text/event-stream` (Server-Sent Events).

Standard library only: the stream is an HTTP response that never ends, written line by line from
the request thread (`ThreadingHTTPServer` gives one per connection). `/api/state` stays as it was:
it is the fallback for whoever does not use the channel.

Messages, in the order a client sees them (`event:` is the type, `data:` a one-line JSON, `id:` an
increasing counter of the process):

- `state`     — right at connection: the shape of `/api/state`, plus `loading` per panel and the
                `channel` block. It waits for no read.
- `panel`     — one panel, as soon as its read ends. Same shape as an element of `panels` of
                `/api/state` (every reading with `source`, `observed_at`, `age_seconds`), plus
                `loading: false` and `cause` (why it was re-read).
- `context`   — turn, write, concurrency and voice, when they change.
- `heartbeat` — every `HEARTBEAT_S` seconds, even if nothing happened. Whoever receives none for
                more than `interval_s` knows the channel dropped: a dropped channel declares
                itself stale, it does not stay silent.
- `close`     — the server is stopping, or the client was not keeping up.

The dashboard does not write: the channel reads the same sources as `/api/state`.
"""
from __future__ import annotations

import atexit
import json
import queue
import select
import socket
import threading
import time
from datetime import datetime, timezone

#: Heartbeat cadence. The client declares the channel stale if it misses two.
HEARTBEAT_S = 5.0
#: Concurrent clients. A browser opens at most six per origin (HTTP/1.1); beyond this number
#: there is a defect, not a use: the answer is 503 with the reason, not one more thread.
MAX_CONNECTIONS = 8
#: Pending messages per client. Whoever does not read is closed, instead of growing memory.
QUEUE_MAX = 256
#: How often the request thread wakes up to notice a vanished client or a stopping
#: server, even with no messages to send.
WAKE_S = 0.25
#: Reconnection hint for `EventSource` (`retry:` field), in milliseconds.
RETRY_MS = 2000


#: At most how long process exit waits for the open streams, so that they send `close`.
EXIT_WAIT_S = 1.0

# Streams open in this process. `visual.server.serve()` closes the socket and returns: without
# this wait the interpreter would exit killing the request threads (they are daemons) before
# they notice the shutdown, and the client would see the connection drop with no reason.
_open = 0
_cond = threading.Condition()


def _wait_for_open_streams() -> None:
    with _cond:
        _cond.wait_for(lambda: _open == 0, timeout=EXIT_WAIT_S)


atexit.register(_wait_for_open_streams)


def _count(delta: int) -> None:
    global _open
    with _cond:
        _open += delta
        _cond.notify_all()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def format_message(kind: str, data: dict, ident: int | None = None) -> bytes:
    """One SSE message. The JSON is on one line: `json.dumps` without indentation never
    produces a literal newline (those inside strings become `\\n`)."""
    lines = [f"event: {kind}"]
    if ident is not None:
        lines.append(f"id: {ident}")
    lines.append("data: " + json.dumps(data, ensure_ascii=False, default=str))
    return ("\n".join(lines) + "\n\n").encode("utf-8")


def _server_closed(h) -> bool:
    """The listening socket is closed: `server_close()` was called."""
    sock = getattr(h.server, "socket", None)
    try:
        return sock is None or sock.fileno() < 0
    except (OSError, ValueError):
        return True


def _client_gone(h) -> bool:
    """The client closed the connection. It shows without writing: the socket is readable
    and the read (peek only) returns zero bytes."""
    try:
        readable, _, _ = select.select([h.connection], [], [], 0)
        if not readable:
            return False
        return h.connection.recv(1, socket.MSG_PEEK) == b""
    except (OSError, ValueError):
        return True


def _channel(h) -> dict:
    return {
        "heartbeat_s": HEARTBEAT_S,
        "connections": h.dashboard.subscribers,
        "max_connections": MAX_CONNECTIONS,
        # How the dashboard notices an event, and how much it costs: measured, not declared by hand.
        "observer": h.dashboard.watcher_state(),
    }


def _events(h) -> None:
    subscriber = h.dashboard.subscribe(MAX_CONNECTIONS, QUEUE_MAX)
    if subscriber is None:
        body = (f"canale pieno: {MAX_CONNECTIONS} client già collegati. "
                 "Lo stato resta leggibile da /api/state.").encode("utf-8")
        h.send_response(503)
        h.send_header("Content-Type", "text/plain; charset=utf-8")
        h.send_header("Content-Length", str(len(body)))
        h.send_header("Retry-After", str(RETRY_MS // 1000))
        h.end_headers()
        h.wfile.write(body)
        return
    h.close_connection = True
    _count(+1)
    try:
        h.send_response(200)
        h.send_header("Content-Type", "text/event-stream; charset=utf-8")
        h.send_header("Cache-Control", "no-store")
        h.send_header("X-Accel-Buffering", "no")
        h.end_headers()
        h.wfile.write(f"retry: {RETRY_MS}\n\n".encode("ascii"))
        h.wfile.write(format_message("state", {**h.dashboard.snapshot(), "channel": _channel(h)}))
        last_beat = time.monotonic()
        while True:
            try:
                kind, ident, data = subscriber.queue.get(timeout=WAKE_S)
                h.wfile.write(format_message(kind, data, ident))
            except queue.Empty:
                pass
            if subscriber.overflowed:
                h.wfile.write(format_message("close", {
                    "reason": "il client non riceveva abbastanza in fretta: riconnettersi "
                               "per lo stato completo", "observed_at": _now()}))
                return
            if _server_closed(h):
                h.wfile.write(format_message("close", {"reason": "plancia in arresto",
                                                    "observed_at": _now()}))
                return
            if time.monotonic() - last_beat >= HEARTBEAT_S:
                last_beat = time.monotonic()
                h.wfile.write(format_message("heartbeat", {
                    "observed_at": _now(), "sent_at": time.time(),
                    "interval_s": HEARTBEAT_S, "loading": h.dashboard.reading_now(),
                    "connections": h.dashboard.subscribers}))
            if _client_gone(h):
                return
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
        return          # the client left while writing: nothing to do
    finally:
        h.dashboard.unsubscribe(subscriber)
        _count(-1)


ROUTES_GET = {"/api/eventi": _events}
