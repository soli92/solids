"""Prompt, schema e parser per l'estrattore di rilievi: nessuna chiamata al modello.

Al modello in cloud va solo il blocco di segmenti nuovi, mai la trascrizione intera. Il testo che il
filtro ha scartato viaggia marcato come tale: un rilievo puo' stare li'. Nel `testo` del candidato
si chiede la parafrasi; la citazione verbatim resta nel file di stato locale.
Il parser rifiuta un output fuori schema: non lo ripara.
"""
from __future__ import annotations

import json
from pathlib import Path

SCHEMA = json.loads((Path(__file__).with_name("candidati.schema.json")).read_text(encoding="utf-8"))
CAMPI = SCHEMA["properties"]["candidati"]["items"]["required"]
CLASSI = ("A", "B", "C", "D")
MARCA_SCARTATO = "[TESTO SCARTATO DAL FILTRO]"

ISTRUZIONI = (
    "Sei un estrattore di rilievi di design da un blocco di trascrizione di una riunione. "
    "Restituisci SOLO un oggetto JSON con la chiave `candidati`: un elenco di oggetti con i campi "
    "testo (parafrasi del rilievo, mai la frase originale), citazione (frase testuale presa dal blocco), "
    "segmenti (id dei segmenti che la contengono), ora, classe_proposta (A, B, C o D), motivazione, "
    "parlante (sempre \"non attribuito\"). Non attribuire mai i rilievi a una persona. "
    f"Le righe marcate {MARCA_SCARTATO} sono testo che il filtro aveva scartato: puo' contenere rilievi, "
    "valutale come le altre. Se non ci sono rilievi restituisci {\"candidati\": []}."
)


ISTRUZIONI_RIPRESA = (
    "Sotto RILIEVI GIA' CONFERMATI trovi gli id e la parafrasi dei rilievi gia' confermati. Se un tuo "
    "candidato riprende uno di quei rilievi (stesso argomento, anche con parole diverse) aggiungi il campo "
    "ripresa_di con l'id (per esempio \"C6\"); altrimenti non scrivere il campo."
)


def costruisci_prompt(segmenti: list[dict], confermati: list[dict] | None = None) -> str:
    """Prompt per un blocco: solo i segmenti passati, con il testo scartato marcato.

    `confermati`: id e parafrasi dei rilievi gia' confermati (`cn`, `testo`); la citazione non viaggia mai."""
    righe = []
    for s in segmenti:
        ora = s.get("ora", "")
        righe.append(f"[{s['id']}] {ora} {s.get('testo', '')}".rstrip())
        if s.get("testo_scartato"):
            righe.append(f"[{s['id']}] {MARCA_SCARTATO} {s['testo_scartato']}")
    extra = ""
    if confermati:
        elenco = "\n".join(f"[{r['cn']}] {r.get('testo', '')}" for r in confermati)
        extra = ISTRUZIONI_RIPRESA + "\n\nRILIEVI GIA' CONFERMATI:\n" + elenco + "\n\n"
    return ISTRUZIONI + "\n\n" + extra + "BLOCCO:\n" + "\n".join(righe)


class FuoriSchema(ValueError):
    pass


def _controlla(c: object, i: int) -> None:
    if not isinstance(c, dict):
        raise FuoriSchema(f"candidato {i}: non e' un oggetto")
    if not set(CAMPI) <= set(c) <= set(CAMPI) | {"ripresa_di"}:
        raise FuoriSchema(f"candidato {i}: campi {sorted(c)} diversi da {sorted(CAMPI)}")
    if "ripresa_di" in c and not (isinstance(c["ripresa_di"], str) and c["ripresa_di"].strip()):
        raise FuoriSchema(f"candidato {i}: ripresa_di deve essere un id non vuoto")
    for k in ("testo", "citazione", "ora", "motivazione"):
        if not isinstance(c[k], str) or not c[k].strip():
            raise FuoriSchema(f"candidato {i}: {k} deve essere una stringa non vuota")
    segs = c["segmenti"]
    if not isinstance(segs, list) or not segs or not all(isinstance(x, str) and x for x in segs):
        raise FuoriSchema(f"candidato {i}: segmenti deve essere un elenco non vuoto di id")
    if c["classe_proposta"] not in CLASSI:
        raise FuoriSchema(f"candidato {i}: classe_proposta fuori da A-D")
    if c["parlante"] != "non attribuito":
        raise FuoriSchema(f"candidato {i}: parlante deve essere 'non attribuito'")


def analizza_risposta(risposta: str) -> list[dict]:
    """Candidati da una risposta del modello; solleva FuoriSchema senza riparare nulla."""
    try:
        dati = json.loads(risposta)
    except (TypeError, ValueError) as ex:
        raise FuoriSchema(f"non e' JSON: {ex}") from ex
    if not isinstance(dati, dict) or set(dati) != {"candidati"} or not isinstance(dati["candidati"], list):
        raise FuoriSchema("atteso un oggetto con la sola chiave `candidati` (elenco)")
    for i, c in enumerate(dati["candidati"]):
        _controlla(c, i)
    return dati["candidati"]
