"""Invalidazione dei collettori guidata dai file sorgente, non dal tempo.

Prima ogni collettore si rileggeva allo scadere del proprio `refresh_seconds` (da 0 a 60 s):
un costo o un token comparivano fino a un minuto dopo essere stati scritti. Qui un thread
osserva i file da cui ogni collettore legge e, quando uno cambia, dichiara «sporco» il
collettore interessato. La plancia lo rilegge subito e spinge il risultato sul canale.

COME SI ACCORGE DI UN EVENTO. Polling di `stat()` (mtime in ns e dimensione), perche' la
libreria standard non ha un osservatore di file portabile (inotify, FSEvents e
ReadDirectoryChangesW sono tre API diverse, e nessuna e' in stdlib). Ogni fonte ha il suo
passo; il costo di una passata e' misurato a ogni giro ed e' esposto da `Osservatore.stato()`,
quindi la plancia lo dichiara invece di stimarlo. Valori misurati sul kanban di questo repo
(1774 file `.md`, `/usr/bin/python3` 3.9, macOS):

| fonte        | cosa si osserva                                   | passo  | costo di una passata |
|--------------|---------------------------------------------------|--------|----------------------|
| event_store  | `analytics/events/*.jsonl`                        | 0,1 s  | < 0,3 ms             |
| transcript   | `~/.claude/projects/<progetto>/*.jsonl`           | 0,25 s | ~0,2-0,7 ms (23 file)|
| config       | `factory.config.yaml`, `analytics/alert-rules.yaml`, `analytics/coordinamento/` | 1 s | < 1 ms |
| sessioni     | registro sessioni del clone                       | 1 s    | < 0,1 ms             |
| kanban       | `management/kanban/**/*.md`                       | 2 s    | ~100-200 ms          |

Il kanban e' l'unica fonte cara: una passata costa ~0,1 s, quindi lo si guarda ogni 2 s
(~5% di un core finche' qualcuno e' collegato). Ne segue un limite DICHIARATO: un cambio del
kanban arriva entro ~2 s piu' la lettura del collettore, NON entro 1 s. L'obiettivo di 1 s
vale per l'event store, il transcript e i collettori che ne dipendono.

L'osservatore gira solo mentre c'e' almeno un client del canale: senza nessuno che guardi,
nessun costo. Non scrive nulla.
"""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

#: Chiave fittizia per cio' che non e' un collettore ma la cornice dello stato (capability
#: accese, sessioni concorrenti): la sua cache si invalida con lo stesso meccanismo.
CONTORNO = "_contorno"

#: Intervallo minimo fra due riletture consecutive dello stesso collettore. Serve solo
#: quando i cambi arrivano a raffica: un cambio isolato si rilegge subito. Durante una
#: sessione attiva il transcript cambia di continuo, e `tokens`/`cost_alert` lanciano un
#: sottoprocesso Python (0,1-0,3 s ciascuno): senza un tetto girerebbero in ciclo continuo.
#: Il prezzo, dichiarato: sotto un flusso continuo l'ultimo cambio arriva entro questo
#: intervallo piu' il tempo di lettura, non entro 1 s.
RILETTURA_MINIMA_S = {"tokens": 1.0, "cost_alert": 1.0, "sprint": 0.5, "coordinamento": 2.0}

#: Collettori la cui lettura invecchia anche senza che un file cambi: per loro
#: `refresh_seconds` resta come tetto. `sessione` passa da «attiva» a «in pausa» col solo
#: tempo; `sessions` scarta le prenotazioni col TTL scaduto; `cost_alert` somma su finestre
#: (giorno, settimana) che scorrono. Tutti gli altri si rileggono SOLO se una fonte cambia.
DIPENDONO_DAL_TEMPO = frozenset({"sessione", "sessions", "cost_alert"})


def _file_in(cartella: Path, schema: str) -> list[Path]:
    try:
        return list(cartella.glob(schema)) if cartella.is_dir() else []
    except OSError:
        return []


def _md_sotto(cartella: Path) -> list[str]:
    """`*.md` ricorsivo con `os.scandir`: ~30% piu' rapido di `Path.rglob` sullo stesso albero."""
    trovati: list[str] = []

    def giu(percorso: str) -> None:
        try:
            with os.scandir(percorso) as voci:
                for voce in voci:
                    if voce.is_dir(follow_symlinks=False):
                        giu(voce.path)
                    elif voce.name.endswith(".md"):
                        trovati.append(voce.path)
        except OSError:
            pass

    giu(str(cartella))
    return trovati


def _impronta(percorsi: Iterable) -> tuple:
    """(percorso, mtime_ns, dimensione) per ogni file esistente. Un file sparito o nuovo
    cambia l'impronta quanto un file modificato."""
    voci = []
    for p in percorsi:
        try:
            s = os.stat(p)
        except OSError:
            continue
        voci.append((str(p), s.st_mtime_ns, s.st_size))
    voci.sort()
    return tuple(voci)


@dataclass
class Fonte:
    """Un insieme di file e i collettori che ne dipendono."""

    nome: str
    collettori: tuple
    passo_s: float
    #: I file da guardare; `None` = la fonte non sa ancora dove guardare.
    elenca: Callable[[], Iterable | None]
    # stato del giro, non configurazione
    impronta: tuple | None = None
    prossima: float = 0.0
    costo_ms: float = 0.0
    costo_max_ms: float = 0.0
    file: int = 0
    cambi: int = 0

    def misura(self) -> bool:
        """Ripassa la fonte. `True` se e' cambiata rispetto alla passata precedente."""
        inizio = time.perf_counter()
        percorsi = self.elenca()
        if percorsi is None:          # la fonte non sa ancora dove guardare: niente impronta
            return False
        nuova = _impronta(percorsi)
        self.costo_ms = (time.perf_counter() - inizio) * 1000
        self.costo_max_ms = max(self.costo_max_ms, self.costo_ms)
        self.file = len(nuova)
        cambiata = self.impronta is not None and nuova != self.impronta
        self.impronta = nuova
        if cambiata:
            self.cambi += 1
        return cambiata


def fonti_predefinite(root: Path) -> list:
    """Le fonti dei collettori di `visual.collectors`, con la mappa fonte -> collettori.

    `tokens` e `cost_alert` dipendono sia dal transcript (da li' contano token e costi) sia
    dall'event store: ogni passo formale di un task scrive un evento, ed e' il momento in cui
    un costo nuovo diventa interessante.
    """
    from visual.collectors.sessione import _cartella_progetto

    root = Path(root)
    trascritti = _cartella_progetto(root)
    # Il percorso del registro si risolve con `git rev-parse` (0,5-2,5 s misurati sotto
    # carico). Non nel thread dell'osservatore: lo fermerebbe, e con lui l'event store.
    # Lo risolve un thread a parte; fino ad allora la fonte non ha impronta (`None`).
    registro: list = []
    avviata: list = []

    def risolvi() -> None:
        try:
            from tools.session.active_sessions import registry_path
            registro.append(registry_path(root))
        except Exception:  # noqa: BLE001 — senza registro la fonte resta senza impronta, non rotta
            # Nessun ripiego su un percorso scritto qui: registry_path() gestisce gia' il
            # caso fuori da git, e un percorso vecchio conterebbe zero sessioni senza errore (4bo).
            pass

    def sessioni():
        if not avviata:
            avviata.append(True)
            threading.Thread(target=risolvi, name="plancia-registro", daemon=True).start()
        return registro[:1] or None

    def config() -> list:
        coord = root / "analytics/coordinamento"
        return ([root / "factory.config.yaml", root / "analytics/alert-rules.yaml"]
                + _file_in(coord, "config-*.json") + _file_in(coord, "*/da_assegnare.yaml"))

    return [
        Fonte("event_store", ("events", "tokens", "cost_alert"), 0.1,
              lambda: _file_in(root / "analytics/events", "*.jsonl")),
        Fonte("transcript", ("sessione", "tokens", "cost_alert"), 0.25,
              lambda: _file_in(trascritti, "*.jsonl")),
        Fonte("config", ("tokens", "cost_alert", "coordinamento", CONTORNO), 1.0, config),
        Fonte("kanban", ("sprint", "coordinamento"), 2.0,
              lambda: _md_sotto(root / "management/kanban")),
        Fonte("sessioni", ("sessions", CONTORNO), 1.0, sessioni),
    ]


@dataclass
class Osservatore:
    """Thread che ripassa le fonti e segnala i collettori da rileggere.

    `su_cambio(chiavi, causa)` riceve i collettori invalidati; `ad_ogni_giro()` e' chiamata a
    ogni passo (la plancia la usa per lanciare le riletture rinviate). Entrambe girano nel
    thread dell'osservatore: devono essere brevi e non devono attendere una lettura.
    """

    fonti: list
    su_cambio: Callable[[set, str], None]
    ad_ogni_giro: Callable[[], None] | None = None
    passo_s: float = 0.1
    _ferma: threading.Event = field(default_factory=threading.Event)
    _thread: threading.Thread | None = None

    @property
    def osservati(self) -> set:
        return {k for f in self.fonti for k in f.collettori}

    def avvia(self) -> None:
        self._thread = threading.Thread(target=self._gira, name="plancia-osservatore",
                                        daemon=True)
        self._thread.start()

    def ferma(self, attesa_s: float = 0.5) -> None:
        """Il thread esce al passo successivo. L'attesa e' breve di proposito: chi chiama e'
        il thread di una richiesta che si chiude, e una passata in corso (il kanban, ~0,1 s)
        non deve trattenerlo. Il thread e' daemon e finisce da se'."""
        self._ferma.set()
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(attesa_s)

    @property
    def vivo(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def stato(self) -> list:
        return [{"fonte": f.nome, "collettori": [k for k in f.collettori if k != CONTORNO],
                 "passo_s": f.passo_s, "file": f.file, "costo_ms": round(f.costo_ms, 2),
                 "costo_max_ms": round(f.costo_max_ms, 2), "cambi": f.cambi}
                for f in self.fonti]

    def _gira(self) -> None:
        # Per ogni fonte, prima l'impronta di partenza e POI l'invalidazione dei suoi
        # collettori: un file cambiato fra le due e' coperto, perche' la rilettura comincia
        # dopo l'impronta. Fonte per fonte, non tutte insieme: altrimenti la fonte piu' lenta
        # (il kanban, ~0,1 s) ritarderebbe la prima lettura di tutti.
        gia_segnalati: set = set()
        for f in self.fonti:
            if self._ferma.is_set():
                return
            try:
                f.misura()
            except Exception:  # noqa: BLE001
                pass
            f.prossima = time.monotonic() + f.passo_s
            nuovi = set(f.collettori) - gia_segnalati
            gia_segnalati |= nuovi
            if nuovi:
                self._segnala(nuovi, "avvio del canale")
        while not self._ferma.is_set():
            adesso = time.monotonic()
            for f in self.fonti:
                if adesso >= f.prossima:
                    try:
                        cambiata = f.misura()
                    except Exception:  # noqa: BLE001 — una fonte illeggibile non ferma le altre
                        cambiata = False
                    f.prossima = time.monotonic() + f.passo_s
                    if cambiata:
                        self._segnala(set(f.collettori), f"cambio in {f.nome}")
            if self.ad_ogni_giro is not None:
                try:
                    self.ad_ogni_giro()
                except Exception:  # noqa: BLE001 — il giro dopo riprova
                    pass
            prossima = min([f.prossima for f in self.fonti] + [time.monotonic() + self.passo_s])
            self._ferma.wait(max(0.0, prossima - time.monotonic()))

    def _segnala(self, chiavi: set, causa: str) -> None:
        try:
            self.su_cambio(chiavi, causa)
        except Exception:  # noqa: BLE001
            pass
