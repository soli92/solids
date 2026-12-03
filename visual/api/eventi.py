"""Canale push della plancia: `GET /api/eventi`, `text/event-stream` (Server-Sent Events).

Solo libreria standard: il flusso e' una risposta HTTP che non finisce, scritta riga per
riga dal thread della richiesta (`ThreadingHTTPServer` ne da' uno per connessione).
`/api/state` resta com'era: e' il ripiego di chi non usa il canale.

Messaggi, nell'ordine in cui un client li vede (`event:` e' il tipo, `data:` un JSON su una
riga, `id:` un contatore crescente del processo):

- `stato`     — subito alla connessione: la forma di `/api/state`, piu' `in_lettura` per
                riquadro e il blocco `canale`. Non attende alcuna lettura.
- `pannello`  — un riquadro, appena la sua lettura finisce. Stessa forma di un elemento di
                `panels` di `/api/state` (ogni lettura con `source`, `observed_at`,
                `age_seconds`), piu' `in_lettura: false` e `causa` (perche' e' stato riletto).
- `contorno`  — turno, scrittura, concorrenza e voce, quando cambiano.
- `battito`   — ogni `BATTITO_S` secondi, anche se non e' successo niente. Chi non ne riceve
                uno da piu' di `intervallo_s` sa che il canale e' caduto: un canale caduto si
                dichiara stantio, non tace.
- `chiusura`  — il server si arresta, o il client non stava tenendo il passo.

La plancia non scrive: il canale legge le stesse fonti di `/api/state`.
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

#: Cadenza del battito. Il client dichiara il canale stantio se ne perde due.
BATTITO_S = 5.0
#: Client contemporanei. Un browser ne apre al piu' sei per origine (HTTP/1.1); oltre questo
#: numero c'e' un difetto, non un uso: la risposta e' 503 con la ragione, non un thread in piu'.
MAX_CONNESSIONI = 8
#: Messaggi in attesa per client. Chi non legge viene chiuso, invece di far crescere la memoria.
CODA_MAX = 256
#: Ogni quanto il thread della richiesta si sveglia per accorgersi di un client sparito o di
#: un server in arresto, anche senza messaggi da inviare.
VEGLIA_S = 0.25
#: Suggerimento di riconnessione per `EventSource` (campo `retry:`), in millisecondi.
RIPROVA_MS = 2000


#: Al piu' quanto l'uscita del processo attende i flussi aperti, perche' mandino `chiusura`.
ATTESA_USCITA_S = 1.0

# Flussi aperti in questo processo. `visual.server.serve()` chiude il socket e ritorna: senza
# questa attesa l'interprete uscirebbe uccidendo i thread delle richieste (sono daemon) prima
# che si accorgano dell'arresto, e il client vedrebbe la connessione cadere senza ragione.
_aperti = 0
_cond = threading.Condition()


def _attendi_flussi_aperti() -> None:
    with _cond:
        _cond.wait_for(lambda: _aperti == 0, timeout=ATTESA_USCITA_S)


atexit.register(_attendi_flussi_aperti)


def _conta(delta: int) -> None:
    global _aperti
    with _cond:
        _aperti += delta
        _cond.notify_all()


def _adesso() -> str:
    return datetime.now(timezone.utc).isoformat()


def formatta(tipo: str, dati: dict, ident: int | None = None) -> bytes:
    """Un messaggio SSE. Il JSON sta su una riga: `json.dumps` senza indentazione non
    produce mai un a-capo letterale (quelli nelle stringhe diventano `\\n`)."""
    righe = [f"event: {tipo}"]
    if ident is not None:
        righe.append(f"id: {ident}")
    righe.append("data: " + json.dumps(dati, ensure_ascii=False, default=str))
    return ("\n".join(righe) + "\n\n").encode("utf-8")


def _server_chiuso(h) -> bool:
    """Il socket di ascolto e' chiuso: `server_close()` e' stato chiamato."""
    sock = getattr(h.server, "socket", None)
    try:
        return sock is None or sock.fileno() < 0
    except (OSError, ValueError):
        return True


def _client_andato(h) -> bool:
    """Il client ha chiuso la connessione. Si vede senza scrivere: il socket e' leggibile
    e la lettura (solo sbirciata) restituisce zero byte."""
    try:
        leggibile, _, _ = select.select([h.connection], [], [], 0)
        if not leggibile:
            return False
        return h.connection.recv(1, socket.MSG_PEEK) == b""
    except (OSError, ValueError):
        return True


def _canale(h) -> dict:
    return {
        "battito_s": BATTITO_S,
        "connessioni": h.plancia.iscritti,
        "max_connessioni": MAX_CONNESSIONI,
        # Come la plancia si accorge di un evento, e quanto costa: misurato, non dichiarato a mano.
        "osservatore": h.plancia.stato_osservatore(),
    }


def _eventi(h) -> None:
    iscritto = h.plancia.iscrivi(MAX_CONNESSIONI, CODA_MAX)
    if iscritto is None:
        corpo = (f"canale pieno: {MAX_CONNESSIONI} client già collegati. "
                 "Lo stato resta leggibile da /api/state.").encode("utf-8")
        h.send_response(503)
        h.send_header("Content-Type", "text/plain; charset=utf-8")
        h.send_header("Content-Length", str(len(corpo)))
        h.send_header("Retry-After", str(RIPROVA_MS // 1000))
        h.end_headers()
        h.wfile.write(corpo)
        return
    h.close_connection = True
    _conta(+1)
    try:
        h.send_response(200)
        h.send_header("Content-Type", "text/event-stream; charset=utf-8")
        h.send_header("Cache-Control", "no-store")
        h.send_header("X-Accel-Buffering", "no")
        h.end_headers()
        h.wfile.write(f"retry: {RIPROVA_MS}\n\n".encode("ascii"))
        h.wfile.write(formatta("stato", {**h.plancia.istantanea(), "canale": _canale(h)}))
        ultimo_battito = time.monotonic()
        while True:
            try:
                tipo, ident, dati = iscritto.coda.get(timeout=VEGLIA_S)
                h.wfile.write(formatta(tipo, dati, ident))
            except queue.Empty:
                pass
            if iscritto.traboccato:
                h.wfile.write(formatta("chiusura", {
                    "ragione": "il client non riceveva abbastanza in fretta: riconnettersi "
                               "per lo stato completo", "observed_at": _adesso()}))
                return
            if _server_chiuso(h):
                h.wfile.write(formatta("chiusura", {"ragione": "plancia in arresto",
                                                    "observed_at": _adesso()}))
                return
            if time.monotonic() - ultimo_battito >= BATTITO_S:
                ultimo_battito = time.monotonic()
                h.wfile.write(formatta("battito", {
                    "observed_at": _adesso(), "inviato_a": time.time(),
                    "intervallo_s": BATTITO_S, "in_lettura": h.plancia.in_lettura(),
                    "connessioni": h.plancia.iscritti}))
            if _client_andato(h):
                return
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
        return          # il client se n'e' andato mentre si scriveva: niente da fare
    finally:
        h.plancia.disiscrivi(iscritto)
        _conta(-1)


ROTTE_GET = {"/api/eventi": _eventi}
