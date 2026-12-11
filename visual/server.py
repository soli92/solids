"""Local service of the plancia (US-279). Stdlib only.

No lock file, no state on disk: the process IS the state. A `kill -9`
leaves nothing to clean up, and an immediate restart succeeds — which is an
acceptance criterion, not a convenience.

The link with the rest: `visual.channel` renders the `FactoryRuntime` contract,
`visual.collectors` reads the already existing sources. This module serves them and that is all.
"""
from __future__ import annotations

import json
import signal
import re
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from visual import __version__
from visual import api
from visual import dist
from visual.collectors import ALL_COLLECTORS
from visual.config import VisualConfig
from visual.dashboard import GRAPH_CAPABILITY, Dashboard  # noqa: F401 — re-exported

# The order is that of the questions, from the most urgent: «what is happening right now»
# comes before «what has been recorded». For a whole day the plancia lacked the
# first, and showed the second stuck two days back.
COLLECTORS = ALL_COLLECTORS   # alias: the list lives in `visual.collectors`, only one
PORT_SEARCH = 20


def free_port(host: str, start: int, span: int = PORT_SEARCH) -> int | None:
    """First free port from `start`. `None` if none in the window."""
    for port in range(start, start + span):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((host, port))
                return port
            except OSError:
                continue
    return None


def query_params(path: str) -> dict:
    """Query string parameters, decoded by hand: the «no network calls» test
    forbids any import of `urllib` under `visual/`, even of `urllib.parse` alone."""
    if "?" not in path:
        return {}
    out = {}
    for pair in path.split("?", 1)[1].split("&"):
        key, _, value = pair.partition("=")
        raw_value = re.sub(r"%([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)),
                        value.replace("+", " "))
        try:      # percent-encoded UTF-8 bytes turn back into characters
            raw_value = raw_value.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
        out.setdefault(key, raw_value)
    return out


class PortBusy(RuntimeError):
    """The port is busy. It carries the alternative with it: an error that proposes
    no remedy forces the user to look for one, which is exactly what US-279
    asks not to do. The messages are printed to a person (Italian)."""

    def __init__(self, host: str, port: int, alternative: int | None) -> None:
        self.host, self.port, self.alternative = host, port, alternative
        if alternative:
            super().__init__(f"la porta {port} e' occupata; la {alternative} e' libera — "
                             f"riavvia con --port {alternative}")
        else:
            super().__init__(f"la porta {port} e' occupata e nessuna libera fra "
                             f"{port} e {port + PORT_SEARCH}")


class Handler(BaseHTTPRequestHandler):
    server_version = f"plancia/{__version__}"
    dashboard: Dashboard = None  # type: ignore[assignment]

    def log_message(self, fmt: str, *args) -> None:  # silence on stderr; the access log is opt-in
        pass

    def _record_access(self, method: str, route: str) -> None:
        self.dashboard.access_log.record(method, route)

    def _send(self, code: int, body: bytes, mime: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: dict, code: int = 200) -> None:
        self._send(code, json.dumps(payload, ensure_ascii=False, default=str).encode(),
                   "application/json; charset=utf-8")

    def _graph_off(self) -> None:
        self._send(404, ("il grafo della conoscenza e' spento: accendi "
                         "`grafo_conoscenza.enabled` in factory.config.yaml").encode(),
                   "text/plain; charset=utf-8")

    def _route_graph(self, route: str) -> bool:
        """Gate of the `/api/grafo/*` routes: with the capability off they answer 404 with the reason.
        `True` if it answered. The router's routes answer by themselves, even «off»."""
        if route in api.ROUTES_GET:
            return False   # the router's routes answer by themselves, even «off» (never 404)
        if route.startswith("/api/grafo/"):
            if self.dashboard.graph_enabled():
                self._graph(route)
            else:
                self._graph_off()
            return True
        return False

    def _redirect(self, location: str) -> None:
        self.send_response(301)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _dist(self, rel: str) -> None:
        """Serves a file of the committed bundle (`/` and `/assets/*`); read-only, no-cache + ETag."""
        target = dist.resolve(rel)
        if target is None:
            return self._send(404, b"not found", "text/plain; charset=utf-8")
        body = target.read_bytes()
        etag = dist.etag_of(body)
        fresh = self.headers.get("If-None-Match") == etag
        self.send_response(304 if fresh else 200)
        self.send_header("ETag", etag)
        self.send_header("Cache-Control", "no-cache")
        if not fresh:
            self.send_header("Content-Type", dist.mime_of(target))
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not fresh:
            self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 — signature imposed by BaseHTTPRequestHandler
        raw = self.path.split("?")[0]
        route = raw.rstrip("/") or "/"
        self._record_access("GET", route)
        if route == dist.PREVIOUS_PREFIX:   # the former address of the new page: a bookmark goes to `/`
            return self._redirect("/")
        if route.startswith(dist.PREVIOUS_PREFIX + "/"):
            return self._send(404, b"not found", "text/plain; charset=utf-8")
        if dist.is_bundle_route(route):
            return self._dist(route.lstrip("/"))
        if self._route_graph(route):
            return
        response = api.ROUTES_GET.get(route)
        if response is not None:
            return response(self)
        self._send(404, b"not found", "text/plain; charset=utf-8")

    def _graph(self, route: str) -> None:
        """Read only: two GETs. `refresh=1` rebuilds the graph IN MEMORY, writes nothing."""
        q = query_params(self.path)
        first = lambda key: q.get(key, "")  # noqa: E731
        force = first("refresh") == "1"
        if route == "/api/grafo/cerca":
            return self._json(self.dashboard.graph.search(first("q"), force))
        if route == "/api/grafo/nodo":
            node_id = first("id")
            if not node_id:
                return self._json({"error": "parametro `id` mancante"}, 400)
            if first("hop") not in ("", "1", "2"):
                return self._json({"error": "`hop` ammette solo 1 o 2"}, 400)
            response = self.dashboard.graph.node(node_id, int(first("hop") or 1), force)
            return self._json(response, 404 if response.get("node_found") is False else 200)
        return self._json({"error": f"nessuna risorsa del grafo su {route}"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        """The write verbs declared in `visual/api/` (ROUTES_POST).

        `/api/invia`, `/api/rispondi` and `/api/voce` end up in `FactoryRuntime.submit()` or in the
        lifecycle of the voice channel. `/api/rilievi/azione` executes the Findings directive
        in the plancia (ADR-EP121-001, revokes US-288), and writes only from the single point
        `visual/writer.py`. Every other POST answers 404.
        """
        route = self.path.split("?")[0].rstrip("/") or "/"
        self._record_access("POST", route)

        write = api.ROUTES_POST.get(route)
        if write is None:
            return self._json({"error": f"nessun verbo di scrittura su {route}"}, 404)
        return write(self)


def build(root: Path, config: VisualConfig) -> tuple[ThreadingHTTPServer, Dashboard]:
    port = config.port
    if free_port(config.host, port, 1) is None:
        raise PortBusy(config.host, port, free_port(config.host, port + 1))
    dashboard = Dashboard(root, config)
    handler = type("BoundHandler", (Handler,), {"dashboard": dashboard})
    server = ThreadingHTTPServer((config.host, port), handler)
    server.daemon_threads = True   # no thread survives shutdown
    return server, dashboard


def serve(root: Path, config: VisualConfig) -> None:
    """Starts, serves, and releases the port on Ctrl-C **or on SIGTERM**.

    Three defects found by actually running it, not in a test:

    1. `print()` on a redirected stdout is buffered, so the address never appeared
       when the plancia was started in the background — which is the normal way to
       start it. `flush=True` everywhere.

    2. Only `KeyboardInterrupt` was handled. An ordinary `kill` (SIGTERM) left the
       port busy, and the in-process test could not notice because it called
       `shutdown()` directly instead of sending a signal.

    3. The handlers were installed **after** `build()`, i.e. after the socket was already
       listening. Between the `bind` and the installation there was a window of milliseconds in
       which a SIGTERM found Python's default behaviour and **killed** the
       process: exit `-15` instead of `0`, no «porta rilasciata», no clean shutdown. It showed
       up as an intermittent test at 25%, and the port was freed anyway — the operating
       system frees it — so the only symptom was the exit code. Now the handlers are installed
       **before** opening the socket: there is no longer an instant in which the plancia is
       reachable and cannot die.
    """
    say = lambda line: print(line, flush=True)  # noqa: E731
    stopped = threading.Event()

    def handle_signal(signum, _frame):
        say(f"\n  segnale {signal.Signals(signum).name}, arresto…")
        stopped.set()

    # BEFORE the bind: see point 3 of the docstring.
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, handle_signal)

    server, dashboard = build(root, config)
    identity = dashboard.identity()
    say(f"  plancia {identity['plancia_version']} · pattern {identity['pattern_version']} · scrive nel perimetro di ADR-EP121-001")
    if identity["pattern_version_drift"]:
        say(f"  ATTENZIONE: plancia attesa su pattern {identity['pattern_version_expected']}, "
            f"la factory dichiara {identity['pattern_version']}")
    say(f"  in ascolto su {config.address}    (Ctrl-C per arrestare)")

    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        # wait() instead of join(): an Event wakes from the signal handler,
        # a join() on a daemon thread does not.
        while not stopped.wait(0.25):
            pass
    except KeyboardInterrupt:   # if the handler cannot be installed (non-main thread)
        say("\n  arresto…")
    finally:
        server.shutdown()
        server.server_close()
        say("  porta rilasciata.")
