"""Stato dell'ascolto della review vocale, letto da `<trascrizione>.stato.json`.

Il file lo riscrive la sessione di ascolto (`voice/review/sessione.py`, schema nel suo docstring)
circa ogni 0,5 s. Qui si legge soltanto: nessuna scrittura, e del contenuto della riunione non
passa nulla. In pagina vanno lo stato (attivo, pausa, fermo), la fase, il numero di segmenti e
l'eta' del dato. Mai il testo.

Un ascolto morto lascia un file con `aggiornato` vecchio: quel file non dice «attivo», dice che
l'ultima notizia e' vecchia. Per questo uno stato attivo o in pausa piu' vecchio di
`STANTIO_S` diventa `Reading.unavailable` con la ragione, e non un valore. Lo stato «fermo» e'
scritto una sola volta all'uscita: resta vero anche quando invecchia, e si legge con la sua eta'.

La cartella delle trascrizioni e' fuori dal repo: `SOLI_REVIEW_DIR`, altrimenti
`~/.local/share/soli-voice/review`.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from visual.collectors.base import Collector, Reading

#: Oltre questa eta' lo stato attivo/pausa non e' piu' una notizia: la sessione lo riscrive ogni ~0,5 s.
STANTIO_S = 10.0
STATI = ("attivo", "pausa", "fermo")
SUFFISSO = ".stato.json"


def cartella_review() -> Path:
    return Path(os.environ.get("SOLI_REVIEW_DIR") or "~/.local/share/soli-voice/review").expanduser()


def ultimo_stato(cartella: Path | None = None) -> Path | None:
    """Il file di stato piu' recente (per mtime), o None se non ce n'e' nessuno."""
    cartella = cartella or cartella_review()
    try:
        trovati = [p for p in cartella.glob("*" + SUFFISSO) if p.is_file()]
        return max(trovati, key=lambda p: p.stat().st_mtime, default=None)
    except OSError:
        return None


def _epoca(iso: str) -> float:
    d = datetime.fromisoformat(iso)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


class AscoltoReviewCollector(Collector):
    key = "ascolto_review"
    titolo = "Ascolto della review"
    descrizione = "Se la sessione di ascolto è attiva, in pausa o ferma, e da quanto lo dice."
    source = "<trascrizione>.stato.json (SOLI_REVIEW_DIR)"
    refresh_seconds = 0.5

    def collect(self) -> list[Reading]:
        percorso = ultimo_stato()
        if percorso is None:
            return [Reading.unavailable(self.key, self.source,
                                        "nessun ascolto avviato: nessun file di stato nella cartella delle review")]
        fonte = percorso.name
        try:
            d = json.loads(percorso.read_text(encoding="utf-8"))
            stato, quando = d["stato"], _epoca(d["aggiornato"])
        except (OSError, ValueError, KeyError, TypeError):
            return [Reading.unavailable(self.key, fonte, "il file di stato dell'ascolto non è leggibile")]
        if stato not in STATI:
            return [Reading.unavailable(self.key, fonte, "stato dell'ascolto sconosciuto nel file")]
        eta = max(0.0, time.time() - quando)
        if stato != "fermo" and eta > STANTIO_S:
            return [Reading.unavailable(
                self.key, fonte,
                f"ascolto non aggiornato da {round(eta)} s (ultimo stato dichiarato: {stato}): "
                f"si presume morto, non attivo")]
        # `in_pausa` e' la pausa chiesta a voce; `muto_durante_tts` il microfono muto mentre parla la factory.
        # `attiva_da_secondi` e' la durata della sessione (da `inizio`), distinta dall'eta' del dato.
        attiva_da = None
        try:
            attiva_da = round(max(0.0, quando - _epoca(d["inizio"])), 1)
        except (KeyError, ValueError, TypeError):
            pass
        return [Reading.ok(self.key, stato, fonte, label="Ascolto", data_at=quando,
                           fase=d.get("fase"), segmenti=d.get("segmenti"), eta_secondi=round(eta, 1),
                           in_pausa=bool(d.get("in_pausa", False)),
                           muto_durante_tts=bool(d.get("muto_durante_tts", False)),
                           attiva_da_secondi=attiva_da)]
