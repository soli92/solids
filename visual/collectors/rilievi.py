"""Candidati a rilievo della review vocale, letti da `<trascrizione>.estrattore.json`.

Lo scrive l'estrattore a blocchi (`voice/review/estrattore.py`, schema `stato_vuoto`/`elabora_blocco`)
accanto alla trascrizione, fuori dal repo. Qui si legge soltanto.

Due livelli, per due destinatari:
- il collettore (`RilieviCollector`) finisce in `/api/state` e nel canale: porta SOLO conteggi per
  stato ed eta' dell'ultimo blocco, mai testo di riunione;
- `candidati_osservabili()` serve l'endpoint `/api/rilievi` (`visual/api/rilievi.py`), che deve
  mostrare testo e citazione perche' una persona li confermi o li scarti.

«Non ho potuto leggere» non e' «nessun rilievo»: con la fonte assente o illeggibile la risposta e'
non osservabile con la ragione, mai una lista vuota. Una lista vuota vale solo se l'estrattore e'
girato e non ha proposto nulla.

L'eta' dell'ultimo blocco e' il mtime del file di stato: l'estrattore lo riscrive atomicamente
a ogni blocco.
"""
from __future__ import annotations

import json
import time

from visual.collectors.ascolto_review import SUFFISSO, ultimo_stato
from visual.collectors.base import Collector, Reading

SUFFISSO_ESTRATTORE = ".estrattore.json"
#: Campi di un candidato che l'API espone. `parlante` e' sempre «non attribuito» per costruzione.
CAMPI = ("id", "testo", "citazione", "ora", "classe_proposta", "motivazione", "stato", "cn",
         "da_testo_scartato")


def _non_osservabile(ragione: str, fonte: str) -> dict:
    return {"osservabile": False, "ragione": ragione, "fonte": fonte, "candidati": None,
            "eta_ultimo_blocco_s": None}


def candidati_osservabili() -> dict:
    """Stato dei candidati dell'ultima sessione di ascolto.

    `osservabile: true` con `candidati` (anche vuota, se l'estrattore e' girato e non ha proposto
    nulla), oppure `osservabile: false` con `ragione` e `candidati: null`.
    """
    stato_ascolto = ultimo_stato()
    if stato_ascolto is None:
        return _non_osservabile("nessuna sessione di ascolto: nessun file di stato nella cartella delle review",
                                "<trascrizione>.estrattore.json")
    nome = stato_ascolto.name[: -len(SUFFISSO)] + SUFFISSO_ESTRATTORE
    percorso = stato_ascolto.with_name(nome)
    if not percorso.is_file():
        return _non_osservabile(f"l'estrattore non è girato: manca {nome} accanto alla trascrizione", nome)
    try:
        d = json.loads(percorso.read_text(encoding="utf-8"))
        grezzi = d["candidati"]
        eta = max(0.0, time.time() - percorso.stat().st_mtime)
        candidati = [{**{k: c.get(k) for k in CAMPI}, "voce_non_attribuita": c.get("parlante") == "non attribuito"}
                     for c in grezzi]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return _non_osservabile(f"lo stato dell'estrattore ({nome}) non è leggibile", nome)
    return {"osservabile": True, "ragione": None, "fonte": nome, "candidati": candidati,
            "eta_ultimo_blocco_s": round(eta, 1), "cursore": d.get("cursore")}


class RilieviCollector(Collector):
    key = "rilievi"
    titolo = "Rilievi proposti"
    descrizione = "Candidati a rilievo estratti dalla review vocale, in attesa di conferma."
    source = "<trascrizione>.estrattore.json (SOLI_REVIEW_DIR)"
    refresh_seconds = 0.5

    def collect(self) -> list[Reading]:
        r = candidati_osservabili()
        if not r["osservabile"]:
            return [Reading.unavailable(self.key, r["fonte"], r["ragione"], label="Rilievi proposti")]
        per_stato: dict = {}
        for c in r["candidati"]:
            per_stato[c["stato"]] = per_stato.get(c["stato"], 0) + 1
        # Ora (dalla trascrizione) del primo candidato ancora da decidere: l'avviso della Panoramica
        # dice «da quando» (TSK-1246). Nell'ordine dell'estrattore, che e' quello della proposta.
        primo = next((c.get("ora") for c in r["candidati"] if c["stato"] == "proposto"), None)
        return [Reading.ok(self.key, per_stato.get("proposto", 0), r["fonte"], unit="candidati",
                           label="Rilievi proposti", vuoto="nessun rilievo proposto",
                           data_at=time.time() - r["eta_ultimo_blocco_s"],
                           per_stato=per_stato, totale=len(r["candidati"]),
                           eta_ultimo_blocco_s=r["eta_ultimo_blocco_s"], primo_proposto_ora=primo)]
