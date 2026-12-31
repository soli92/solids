"""Choice of the action to run: the model proposes, here it is validated.

The model that interprets the phrase is external and injected (`model`): it receives only the phrase and
the list of actions (id, role, accessible name), never the whole transcript nor the page content.
What it returns is not trusted: only an id that really is in the list is run, one only, and only if the
phrase has an intent.

Outcome: `Choice(id, reason)`. `id` is None every time nothing must be run, and `reason` says why (to be
shown to the person; it stays Italian). Two "no action" outcomes are kept apart: the phrase asks nothing
(`NO_REQUEST`), or it asks for something that no control of the page does (`NO_CONTROL`, the model answers
`{"id": null, "manca": true}`). A wrong action that is run is worse than a "there is none" (TSK-1235).

Second step (TSK-1235): when the first action changed the section, the navigator re-reads the actions of
the new page and asks again, with `gia_eseguita` = name of the action just run. Only that name goes to the
model in addition (it is already in the list of the previous step); if it proposes an action with the same
name it is not run (`SAME_ACTION`), so the second step does not repeat the first.

The keys of the data exchanged with the model and the navigator (`frase`, `azioni`, `ruolo`, `nome`, `id`,
`gia_eseguita`, `manca`) are the wire format: they stay as they are.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import re

from voice.review.logica import (_ARTICOLI as _ARTICLES, _RIEMPITIVI as _FILLERS, _VERBI_NAV as _NAV_VERBS,
                                 _normalizza as _normalize)


# The three reasons are shown to the person: they stay Italian.
NO_REQUEST = "nessuna richiesta nella frase"
NO_CONTROL = "nessun controllo della pagina per questa richiesta"
SAME_ACTION = "stessa azione del passo precedente"


@dataclass(frozen=True)
class Choice:
    id: str | None
    reason: str | None = None


def payload(phrase: str, listing: dict, already_run: str | None = None) -> dict:
    """What goes to the model: the phrase and, for every action, only id, role and name; at the second
    step also the name of the action just run."""
    p = {
        "frase": phrase,
        "azioni": [{"id": a["id"], "ruolo": a["ruolo"], "nome": a["nome"]} for a in listing["azioni"]],
    }
    if already_run:
        p["gia_eseguita"] = already_run
    return p


def _without_intent(phrase: str) -> bool:
    words = _normalize(phrase).split()
    return all(w in _FILLERS for w in words)   # empty or only fillers: «perfetto», «ok»


# Italian words of the spoken phrases (language data, not code).
_REQUEST_VERBS = _NAV_VERBS + ("attiva", "premi", "clicca", "cambia", "metti", "imposta", "scrivi",
                               "rispondi", "chiudi", "ridimensiona", "espandi", "visualizza")
_GENERIC_WORDS = _ARTICLES | {"su", "sul", "sulla", "sullo", "sui", "sugli", "sulle", "a", "al", "alla", "allo", "ai",
                              "alle", "in", "nel", "nella", "nei", "con", "un", "una", "uno", "per", "favore", "mi",
                              "ti", "pagina", "sezione", "schermata", "pulsante", "bottone", "tasto", "vista",
                              "e", "che", "da", "dal"}


def _matches(word: str, name: list[str]) -> bool:
    """A word of the request is a word of the control name, even with a different ending
    (same first four characters: «reparto» / «reparti»)."""
    for n in name:
        k = 0
        while k < min(len(word), len(n)) and word[k] == n[k]:
            k += 1
        if word == n or k >= 4:
            return True
    return False


def _request_without_control(phrase: str, listing: dict) -> str | None:
    """The object of a request («apri il report mensile») that no name in the list names, or None.
    Valid only for a phrase that starts (after the fillers) with a request verb and has an object. It never
    makes anything run: it only decides the reason of a non-action already decided by the model."""
    names = [_normalize(a["nome"]).split() for a in listing["azioni"]]
    for piece in re.split(r"[.!?;]+", phrase):
        words = _normalize(piece).split()
        while words and words[0] in _FILLERS:
            words = words[1:]
        if not words or words[0] not in _REQUEST_VERBS:
            continue
        obj = [w for w in words[1:] if w not in _GENERIC_WORDS]
        if obj and not any(_matches(w, n) for w in obj for n in names):
            return " ".join(obj)
    return None


_ARTICULATED_PREPOSITIONS = {"dei", "degli", "delle", "dello"}
_NOT_IN_NAME = _GENERIC_WORDS | _ARTICULATED_PREPOSITIONS
SECTORS_MENU = "nel menu Settori"   # value of `dove` in the action list: wire format


def _named_section(phrase: str, listing: dict) -> str | None:
    """The id of the section that the direct object of a request names, or None (TSK-1323).

    Fallback of the code when the model chooses nothing. The first step of the model stays the one of
    TSK-1235: four variants of the prompt (and the sentence on the sections of TSK-1323) moved theme and
    colour to Settings. Here the rule is narrow: a piece of phrase that starts (after the fillers) with a
    request verb; the head of the object, that is the first full word after the verb, must match ONE
    entry only of the Settori menu (`dove`). «attiva un flusso ... sul grafo» -> the head is «flusso», not
    «grafo»; «imposta tema scuro» -> «tema», no section. The menu entries without `dove` (menu already
    open) do not count: the rule misses a case rather than widening."""
    sections = [(a["id"], [n for n in _normalize(a["nome"]).split() if n not in _NOT_IN_NAME])
                for a in listing["azioni"] if a.get("ruolo") == "link" and a.get("dove") == SECTORS_MENU]
    if not sections:
        return None
    for piece in re.split(r"[.!?;,]+", phrase):
        words = _normalize(piece).split()
        while words and words[0] in _FILLERS:
            words = words[1:]
        if not words or words[0] not in _REQUEST_VERBS:
            continue
        obj = [w for w in words[1:] if w not in _NOT_IN_NAME and w not in _REQUEST_VERBS]
        if not obj:
            continue
        found = [i for i, name in sections if _matches(obj[0], name)]
        return found[0] if len(found) == 1 else None
    return None


def _ids(response: Any) -> list[str] | None:
    """Extracts the ids from the model response; None if the shape is not the expected one."""
    if not isinstance(response, dict):
        return None
    if "ids" in response:
        v = response["ids"]
    elif "id" in response:
        v = [] if response["id"] is None else [response["id"]]
    else:
        return None
    if not isinstance(v, (list, tuple)) or not all(isinstance(x, str) for x in v):
        return None
    return list(dict.fromkeys(v))   # the same id repeated = one candidate only


def choose(phrase: str, listing: dict, model: Callable[[dict], Any], already_run: str | None = None) -> Choice:
    if _without_intent(phrase):
        return Choice(None, NO_REQUEST)   # the model is not even asked
    response = model(payload(phrase, listing, already_run))
    ids = _ids(response)
    if ids is None:
        return Choice(None, "risposta del modello non valida")
    if not ids:
        missing = isinstance(response, dict) and response.get("manca") is True
        if missing:
            return Choice(None, NO_CONTROL)
        section = None if already_run else _named_section(phrase, listing)
        if section:
            return Choice(section)
        obj = _request_without_control(phrase, listing)   # the code, not only the model, says «there is none»
        return Choice(None, f'nessun controllo "{obj}"' if obj else NO_REQUEST)
    by_id = {a["id"]: a for a in listing["azioni"]}
    for i in ids:
        if i not in by_id:   # an invented action is not run
            return Choice(None, f'nessun controllo "{i}"')
    if len(ids) > 1:
        return Choice(None, "due candidati: " + ", ".join(by_id[i]["nome"] for i in ids)
                      if len(ids) == 2 else f"{len(ids)} candidati: " + ", ".join(by_id[i]["nome"] for i in ids))
    if already_run and by_id[ids[0]]["nome"] == already_run:
        return Choice(None, SAME_ACTION)
    return Choice(ids[0])
