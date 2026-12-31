"""Prompt, schema and parser for the findings extractor: no call to the model.

Only the block of new segments goes to the cloud model, never the whole transcript. The text the
filter discarded travels marked as such: a finding can be in it. The paraphrase is requested in the
candidate `testo`; the verbatim quote stays in the local state file.
The parser rejects an output outside the schema: it does not repair it.
"""
from __future__ import annotations

import json
from pathlib import Path

SCHEMA = json.loads((Path(__file__).with_name("candidati.schema.json")).read_text(encoding="utf-8"))
FIELDS = SCHEMA["properties"]["candidati"]["items"]["required"]
CLASSES = ("A", "B", "C", "D")
DISCARDED_MARK = "[TESTO SCARTATO DAL FILTRO]"   # sent to the model: part of the prompt text

# The instructions are the text the cloud model reads: they stay Italian, like the field names of the schema.
INSTRUCTIONS = (
    "Sei un estrattore di rilievi di design da un blocco di trascrizione di una riunione. "
    "Restituisci SOLO un oggetto JSON con la chiave `candidati`: un elenco di oggetti con i campi "
    "testo (parafrasi del rilievo, mai la frase originale), citazione (frase testuale presa dal blocco), "
    "segmenti (id dei segmenti che la contengono), ora, classe_proposta (A, B, C o D), motivazione, "
    "parlante (sempre \"non attribuito\"). Non attribuire mai i rilievi a una persona. "
    f"Le righe marcate {DISCARDED_MARK} sono testo che il filtro aveva scartato: puo' contenere rilievi, "
    "valutale come le altre. Se non ci sono rilievi restituisci {\"candidati\": []}."
)


FOLLOW_UP_INSTRUCTIONS = (
    "Sotto RILIEVI GIA' CONFERMATI trovi gli id e la parafrasi dei rilievi gia' confermati. Se un tuo "
    "candidato riprende uno di quei rilievi (stesso argomento, anche con parole diverse) aggiungi il campo "
    "ripresa_di con l'id (per esempio \"C6\"); altrimenti non scrivere il campo."
)


def build_prompt(segments: list[dict], confirmed: list[dict] | None = None) -> str:
    """Prompt for one block: only the segments passed, with the discarded text marked.

    `confirmed`: id and paraphrase of the findings already confirmed (`cn`, `testo`); the quote never travels."""
    lines = []
    for s in segments:
        time_of_day = s.get("ora", "")
        lines.append(f"[{s['id']}] {time_of_day} {s.get('testo', '')}".rstrip())
        if s.get("testo_scartato"):
            lines.append(f"[{s['id']}] {DISCARDED_MARK} {s['testo_scartato']}")
    extra = ""
    if confirmed:
        listing = "\n".join(f"[{r['cn']}] {r.get('testo', '')}" for r in confirmed)
        extra = FOLLOW_UP_INSTRUCTIONS + "\n\nRILIEVI GIA' CONFERMATI:\n" + listing + "\n\n"
    return INSTRUCTIONS + "\n\n" + extra + "BLOCCO:\n" + "\n".join(lines)


class OutOfSchema(ValueError):
    pass


def _check(c: object, i: int) -> None:
    if not isinstance(c, dict):
        raise OutOfSchema(f"candidate {i}: not an object")
    if not set(FIELDS) <= set(c) <= set(FIELDS) | {"ripresa_di"}:
        raise OutOfSchema(f"candidate {i}: fields {sorted(c)} differ from {sorted(FIELDS)}")
    if "ripresa_di" in c and not (isinstance(c["ripresa_di"], str) and c["ripresa_di"].strip()):
        raise OutOfSchema(f"candidate {i}: ripresa_di must be a non-empty id")
    for k in ("testo", "citazione", "ora", "motivazione"):
        if not isinstance(c[k], str) or not c[k].strip():
            raise OutOfSchema(f"candidate {i}: {k} must be a non-empty string")
    segs = c["segmenti"]
    if not isinstance(segs, list) or not segs or not all(isinstance(x, str) and x for x in segs):
        raise OutOfSchema(f"candidate {i}: segmenti must be a non-empty list of ids")
    if c["classe_proposta"] not in CLASSES:
        raise OutOfSchema(f"candidate {i}: classe_proposta outside A-D")
    if c["parlante"] != "non attribuito":
        raise OutOfSchema(f"candidate {i}: parlante must be 'non attribuito'")


def parse_response(response: str) -> list[dict]:
    """Candidates from a model response; raises OutOfSchema without repairing anything."""
    try:
        data = json.loads(response)
    except (TypeError, ValueError) as ex:
        raise OutOfSchema(f"not JSON: {ex}") from ex
    if not isinstance(data, dict) or set(data) != {"candidati"} or not isinstance(data["candidati"], list):
        raise OutOfSchema("expected an object with the single key `candidati` (a list)")
    for i, c in enumerate(data["candidati"]):
        _check(c, i)
    return data["candidati"]
