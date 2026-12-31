"""Nucleo dell'estrattore di rilievi a blocchi (EP-117), senza modello e senza rete.

Il modello e' iniettato: una funzione che riceve i segmenti nuovi e restituisce candidati
grezzi (`testo`, `citazione`, `segmenti`, `classe_proposta`, `motivazione`). Qui vivono solo le
parti che si possono provare da codice:

- cursore: ogni blocco legge solo i segmenti oltre l'ultimo gia' letto;
- stato dei candidati su file, accanto alla trascrizione e mai dentro il repo;
- verifica delle citazioni (`logica.verifica_citazioni`): chi non passa va in `scartati`, non corretto;
- deduplicazione: un segmento gia' usato non genera un secondo candidato; chi riprende un rilievo
  confermato e' una «ripresa di Cn» e non apre un candidato nuovo: la riconosce il segmento condiviso
  oppure il modello, che riceve id e parafrasi dei rilievi confermati e marca `ripresa_di`.

Un candidato nasce sempre `proposto` e con parlante non attribuito: confermarlo spetta a una persona.
La citazione e' verbatim e resta solo nel file di stato locale; il verbale riceve la parafrasi.
"""
from __future__ import annotations

import inspect
import json
import os
import re
from pathlib import Path
from typing import Callable

from voice.review.session_costs import append_record
from voice.review.logica import verifica_citazioni

CLASSI = ("A", "B", "C", "D")
_RADICE_REPO = Path(__file__).resolve().parents[2]


def _spazi(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def percorso_stato(trascrizione: str | os.PathLike) -> Path:
    """File di stato accanto alla trascrizione; rifiuta un percorso dentro il repo."""
    p = Path(trascrizione).resolve()
    stato = p.with_name(p.name + ".estrattore.json")
    if _RADICE_REPO in stato.parents:
        raise ValueError(f"lo stato dei candidati non puo' stare nel repo: {stato}")
    return stato


def stato_vuoto() -> dict:
    return {"cursore": None, "n_candidati": 0, "candidati": [], "scartati": [], "riprese": [], "duplicati": []}


def carica(percorso: Path) -> dict:
    if not percorso.exists():
        return stato_vuoto()
    return json.loads(percorso.read_text(encoding="utf-8"))


def salva(stato: dict, percorso: Path) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    tmp = percorso.with_name(percorso.name + ".tmp")
    tmp.write_text(json.dumps(stato, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, percorso)


def segmenti_nuovi(segmenti: list[dict], cursore: str | None) -> list[dict]:
    """I soli segmenti dopo il cursore (id dell'ultimo segmento letto), in ordine."""
    if cursore is None:
        return list(segmenti)
    ids = [s["id"] for s in segmenti]
    if cursore not in ids:
        raise ValueError(f"cursore {cursore!r} assente dalla trascrizione")
    return segmenti[ids.index(cursore) + 1:]


def _usati(stato: dict, stato_candidato: str) -> dict[str, str]:
    """segmento -> etichetta del candidato (il Cn se confermato), per i candidati in quello stato."""
    return {s: c.get("cn", c["id"]) for c in stato["candidati"] if c["stato"] == stato_candidato
            for s in c["segmenti"]}


def rilievi_confermati(stato: dict) -> list[dict]:
    """Id e parafrasi dei rilievi confermati: e' tutto cio' che del passato va al modello, mai la citazione."""
    return [{"cn": c["cn"], "testo": c.get("testo", "")} for c in stato["candidati"]
            if c["stato"] == "confermato" and c.get("cn")]


def _accetta_confermati(modello: Callable) -> bool:
    try:
        return "confirmed" in inspect.signature(modello).parameters
    except (TypeError, ValueError):
        return False


def _da_testo_scartato(c: dict, segmenti: dict[str, dict]) -> bool:
    tenuto = _spazi(" ".join(segmenti[s].get("testo", "") for s in c["segmenti"]))
    return _spazi(c["citazione"]) not in tenuto


def elabora_blocco(stato: dict, segmenti: list[dict], modello: Callable[[list[dict]], list[dict]],
                   dedup: bool = True, costi_su: Path | None = None) -> dict:
    """Legge i segmenti nuovi, interroga il modello iniettato e aggiorna lo stato.

    Se il modello solleva, lo stato resta com'era (cursore compreso): il blocco si riprova.
    `dedup=False` esiste solo per la prova per mutazione.
    """
    nuovi = segmenti_nuovi(segmenti, stato["cursore"])
    if not nuovi:
        return stato
    elenco = rilievi_confermati(stato)
    gia = len(getattr(modello, "costs", ()))
    # Ai modelli che lo accettano arrivano id e parafrasi dei rilievi confermati (mai la citazione).
    grezzi = modello(nuovi, confirmed=elenco) if elenco and _accetta_confermati(modello) else modello(nuovi)
    for r in list(getattr(modello, "costs", ()))[gia:] if costi_su else ():
        append_record(costi_su, r)           # un record per blocco, in coda al file della sessione
    per_id = {s["id"]: s for s in nuovi}
    # Gli id interni li assegna questo modulo: il modello non sceglie gli identificativi.
    numerati = [{**c, "id": f"K{stato['n_candidati'] + i + 1}"} for i, c in enumerate(grezzi)]
    validi, scartati = verifica_citazioni(per_id, numerati)
    stato["scartati"].extend(scartati)
    confermati, aperti = _usati(stato, "confermato"), _usati(stato, "proposto")
    for c in numerati:
        if c["id"] not in validi:
            continue
        if dedup:
            cn = next((confermati[s] for s in c["segmenti"] if s in confermati), None)
            dichiarata = c.get("ripresa_di")
            if not cn and dichiarata in {r["cn"] for r in elenco}:
                cn = dichiarata  # il modello riconosce la ripresa anche con segmenti nuovi
            if cn:
                stato["riprese"].append({"citazione": c["citazione"], "segmenti": c["segmenti"],
                                         "testo": c.get("testo", ""), "ripresa_di": cn})
                continue
            di = next((aperti[s] for s in c["segmenti"] if s in aperti), None)
            if di:
                stato["duplicati"].append({"citazione": c["citazione"], "segmenti": c["segmenti"], "di": di})
                continue
        classe = c.get("classe_proposta")
        stato["candidati"].append({
            "id": c["id"], "testo": c.get("testo", ""), "citazione": c["citazione"],
            "segmenti": c["segmenti"], "ora": c.get("ora"),
            "classe_proposta": classe if classe in CLASSI else None,
            "motivazione": c.get("motivazione", ""), "parlante": "non attribuito",
            "stato": "proposto", "da_testo_scartato": _da_testo_scartato(c, per_id),
        })
        for s in c["segmenti"]:
            aperti[s] = c["id"]
    stato["n_candidati"] += len(numerati)
    stato["cursore"] = nuovi[-1]["id"]
    return stato


def conferma(stato: dict, id_candidato: str, cn: str, classe: str | None = None) -> None:
    """Segna un candidato confermato da una persona con il suo numero di rilievo (es. «C6»).

    `classe` e' la classe scelta dalla persona (riclassifica); senza, vale la proposta."""
    if classe is not None and classe not in CLASSI:
        raise ValueError(f"classe fuori da {'-'.join(CLASSI)}: {classe!r}")
    for c in stato["candidati"]:
        if c["id"] == id_candidato:
            c["stato"], c["cn"] = "confermato", cn
            if classe is not None:
                c["classe_confermata"] = classe
            return
    raise KeyError(id_candidato)


def scarta(stato: dict, id_candidato: str, motivo: str) -> None:
    """Segna un candidato scartato da una persona, con il motivo. Resta nel file locale, mai nel verbale."""
    if not motivo or not motivo.strip():
        raise ValueError("lo scarto vuole un motivo")
    for c in stato["candidati"]:
        if c["id"] == id_candidato:
            c["stato"], c["motivo_scarto"] = "scartato", motivo.strip()
            return
    raise KeyError(id_candidato)
