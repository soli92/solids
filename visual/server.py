"""Servizio locale della plancia (US-279). Solo stdlib.

Nessun file di lock, nessuno stato su disco: il processo E' lo stato. Un `kill -9`
non lascia niente da ripulire, e il riavvio immediato riesce — che e' un criterio di
accettazione, non una comodita'.

Il legame col resto: `visual.channel` rende il contratto `FactoryRuntime`,
`visual.collectors` legge le fonti gia' esistenti. Questo modulo li serve e basta.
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
from visual.collectors import ALL_COLLECTORS
from visual.config import VisualConfig
from visual.plancia import GRAFO_CAPABILITY, Plancia  # noqa: F401 — ri-esportate

# L'ordine e' quello delle domande, dalla piu' urgente: «cosa sta succedendo adesso»
# viene prima di «cosa e' stato registrato». Per una giornata intera la plancia non aveva
# la prima, e mostrava la seconda ferma a due giorni prima.
COLLECTORS = ALL_COLLECTORS   # alias: l'elenco vive in `visual.collectors`, uno solo
STATIC = Path(__file__).parent / "static"
PORT_SEARCH = 20


def free_port(host: str, start: int, span: int = PORT_SEARCH) -> int | None:
    """Prima porta libera da `start`. `None` se nessuna nella finestra."""
    for port in range(start, start + span):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((host, port))
                return port
            except OSError:
                continue
    return None


def query_di(percorso: str) -> dict:
    """Parametri della query string, decodificati a mano: il test «nessuna chiamata di rete»
    vieta ogni import di `urllib` sotto `visual/`, anche del solo `urllib.parse`."""
    if "?" not in percorso:
        return {}
    out = {}
    for coppia in percorso.split("?", 1)[1].split("&"):
        chiave, _, valore = coppia.partition("=")
        grezzo = re.sub(r"%([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)),
                        valore.replace("+", " "))
        try:      # i byte UTF-8 percent-encoded tornano caratteri
            grezzo = grezzo.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
        out.setdefault(chiave, grezzo)
    return out


class PortBusy(RuntimeError):
    """La porta e' occupata. Porta l'alternativa con se': un errore che non propone
    un rimedio costringe l'utente a cercarlo, ed e' esattamente cio' che US-279
    chiede di non fare."""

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
    plancia: Plancia = None  # type: ignore[assignment]

    def log_message(self, fmt: str, *args) -> None:  # silenzio su stderr; il registro e' opt-in
        pass

    def _registra(self, metodo: str, route: str) -> None:
        self.plancia.registro.registra(metodo, route)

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

    def _grafo_spento(self) -> None:
        self._send(404, ("il grafo della conoscenza e' spento: accendi "
                         "`grafo_conoscenza.enabled` in factory.config.yaml").encode(),
                   "text/plain; charset=utf-8")

    def _instrada_grafo(self, route: str) -> bool:
        """Gate delle rotte `/api/grafo/*`: a capability spenta rispondono 404 con la ragione.
        `True` se ha risposto. Le rotte del router rispondono da se', anche «spento»."""
        if route in api.ROTTE_GET:
            return False   # le rotte del router rispondono da se', anche «spento» (mai 404)
        if route.startswith("/api/grafo/"):
            if self.plancia.grafo_acceso():
                self._grafo(route)
            else:
                self._grafo_spento()
            return True
        return False

    def _statico(self, route: str) -> None:
        name = "index.html" if route == "/" else route.lstrip("/")
        target = (STATIC / name).resolve()
        if STATIC.resolve() not in target.parents or not target.is_file():
            return self._send(404, b"non trovato", "text/plain; charset=utf-8")
        mime = {"html": "text/html", "css": "text/css", "js": "text/javascript"}.get(
            target.suffix.lstrip("."), "application/octet-stream")
        self._send(200, target.read_bytes(), f"{mime}; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802 — firma imposta da BaseHTTPRequestHandler
        route = self.path.split("?")[0].rstrip("/") or "/"
        self._registra("GET", route)
        if self._instrada_grafo(route):
            return
        risposta = api.ROTTE_GET.get(route)
        if risposta is not None:
            return risposta(self)
        self._statico(route)

    def _grafo(self, route: str) -> None:
        """Sola lettura: due GET. `aggiorna=1` ricostruisce il grafo IN MEMORIA, non scrive nulla."""
        q = query_di(self.path)
        primo = lambda chiave: q.get(chiave, "")  # noqa: E731
        forza = primo("aggiorna") == "1"
        if route == "/api/grafo/cerca":
            return self._json(self.plancia.grafo.cerca(primo("q"), forza))
        if route == "/api/grafo/nodo":
            ident = primo("id")
            if not ident:
                return self._json({"errore": "parametro `id` mancante"}, 400)
            if primo("hop") not in ("", "1", "2"):
                return self._json({"errore": "`hop` ammette solo 1 o 2"}, 400)
            risposta = self.plancia.grafo.nodo(ident, int(primo("hop") or 1), forza)
            return self._json(risposta, 404 if risposta.get("nodo_trovato") is False else 200)
        return self._json({"errore": f"nessuna risorsa del grafo su {route}"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        """I verbi di scrittura dichiarati in `visual/api/` (ROTTE_POST).

        `/api/invia`, `/api/rispondi` e `/api/voce` finiscono in `FactoryRuntime.submit()` o nel
        ciclo di vita del canale vocale. `/api/rilievi/azione` esegue la direttiva dei Rilievi
        nella plancia (ADR-EP121-001, revoca di US-288), e scrive solo dal punto unico
        `visual/scrittore.py`. Ogni altro POST risponde 404.
        """
        route = self.path.split("?")[0].rstrip("/") or "/"
        self._registra("POST", route)

        scrivi = api.ROTTE_POST.get(route)
        if scrivi is None:
            return self._json({"errore": f"nessun verbo di scrittura su {route}"}, 404)
        return scrivi(self)


def build(root: Path, config: VisualConfig) -> tuple[ThreadingHTTPServer, Plancia]:
    port = config.port
    if free_port(config.host, port, 1) is None:
        raise PortBusy(config.host, port, free_port(config.host, port + 1))
    plancia = Plancia(root, config)
    handler = type("BoundHandler", (Handler,), {"plancia": plancia})
    server = ThreadingHTTPServer((config.host, port), handler)
    server.daemon_threads = True   # nessun thread sopravvive all'arresto
    return server, plancia


def serve(root: Path, config: VisualConfig) -> None:
    """Avvia, serve, e rilascia la porta su Ctrl-C **o su SIGTERM**.

    Tre difetti trovati facendola girare davvero, non in un test:

    1. `print()` su stdout rediretto e' bufferizzato, quindi l'indirizzo non compariva
       mai quando la plancia veniva avviata in background — che e' il modo normale di
       avviarla. `flush=True` ovunque.

    2. Si gestiva solo `KeyboardInterrupt`. Un `kill` ordinario (SIGTERM) lasciava la
       porta occupata, e il test in-process non poteva accorgersene perche' chiamava
       `shutdown()` direttamente invece di inviare un segnale.

    3. I gestori si installavano **dopo** `build()`, cioe' dopo che il socket era gia'
       in ascolto. Fra il `bind` e l'installazione c'era una finestra di millisecondi in
       cui un SIGTERM trovava il comportamento predefinito di Python e **uccideva** il
       processo: uscita `-15` invece di `0`, niente «porta rilasciata», nessuno shutdown
       pulito. Si vedeva come un test intermittente al 25%, e la porta si liberava lo
       stesso — la libera il sistema operativo — quindi l'unico sintomo era il codice di
       uscita. Ora i gestori si installano **prima** di aprire il socket: non esiste piu'
       un istante in cui la plancia e' raggiungibile e non sa morire.
    """
    say = lambda line: print(line, flush=True)  # noqa: E731
    fermati = threading.Event()

    def congeda(signum, _frame):
        say(f"\n  segnale {signal.Signals(signum).name}, arresto…")
        fermati.set()

    # PRIMA del bind: vedi il punto 3 del docstring.
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, congeda)

    server, plancia = build(root, config)
    identity = plancia.identity()
    say(f"  plancia {identity['plancia_version']} · pattern {identity['pattern_version']} · scrive nel perimetro di ADR-EP121-001")
    if identity["pattern_version_drift"]:
        say(f"  ATTENZIONE: plancia attesa su pattern {identity['pattern_version_expected']}, "
            f"la factory dichiara {identity['pattern_version']}")
    say(f"  in ascolto su {config.address}    (Ctrl-C per arrestare)")

    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        # wait() invece di join(): un Event si sveglia dal gestore di segnale,
        # un join() su un thread daemon no.
        while not fermati.wait(0.25):
            pass
    except KeyboardInterrupt:   # se il gestore non e' installabile (thread non principale)
        say("\n  arresto…")
    finally:
        server.shutdown()
        server.server_close()
        say("  porta rilasciata.")
