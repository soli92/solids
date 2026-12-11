"""Scelta dell'azione da eseguire: il modello propone, qui si valida.

Il modello che interpreta la frase e' esterno e iniettato (`modello`): riceve solo la frase e
l'elenco delle azioni (id, ruolo, nome accessibile), mai la trascrizione intera ne' il contenuto
della pagina. Quello che restituisce non e' fidato: si esegue solo un id che sta davvero
nell'elenco, uno solo, e solo se la frase ha un'intenzione.

Esito: `Scelta(id, motivo)`. `id` vale None ogni volta che non si deve eseguire nulla, e
`motivo` dice perche' (da mostrare alla persona). Due «nessuna azione» si tengono distinte: la frase
non chiede nulla (`NESSUNA_RICHIESTA`), oppure chiede una cosa che nessun controllo della pagina fa
(`NESSUN_CONTROLLO`, il modello risponde `{"id": null, "manca": true}`). Un'azione sbagliata eseguita
e' peggio di un «non c'e'» (TSK-1235).

Secondo passo (TSK-1235): quando la prima azione ha cambiato compartimento, il navigatore rilegge le azioni
della pagina nuova e chiede di nuovo, con `gia_eseguita` = nome dell'azione appena eseguita. Al modello va
in piu' solo quel nome (che sta gia' nell'elenco del passo precedente); se ripropone un'azione con lo stesso
nome non si esegue (`STESSA_AZIONE`), cosi' il secondo passo non ripete il primo.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import re

from voice.review.logica import _ARTICOLI, _RIEMPITIVI, _VERBI_NAV, _normalizza


NESSUNA_RICHIESTA = "nessuna richiesta nella frase"
NESSUN_CONTROLLO = "nessun controllo della pagina per questa richiesta"
STESSA_AZIONE = "stessa azione del passo precedente"


@dataclass(frozen=True)
class Scelta:
    id: str | None
    motivo: str | None = None


def payload(frase: str, elenco: dict, gia_eseguita: str | None = None) -> dict:
    """Quello che parte verso il modello: la frase e, per ogni azione, solo id, ruolo e nome; al secondo
    passo anche il nome dell'azione appena eseguita."""
    p = {
        "frase": frase,
        "azioni": [{"id": a["id"], "ruolo": a["ruolo"], "nome": a["nome"]} for a in elenco["azioni"]],
    }
    if gia_eseguita:
        p["gia_eseguita"] = gia_eseguita
    return p


def _senza_intento(frase: str) -> bool:
    parole = _normalizza(frase).split()
    return all(p in _RIEMPITIVI for p in parole)   # vuota o fatta solo di riempitivi: «perfetto», «ok»


_VERBI_RICHIESTA = _VERBI_NAV + ("attiva", "premi", "clicca", "cambia", "metti", "imposta", "scrivi",
                                 "rispondi", "chiudi", "ridimensiona", "espandi", "visualizza")
_GENERICHE = _ARTICOLI | {"su", "sul", "sulla", "sullo", "sui", "sugli", "sulle", "a", "al", "alla", "allo", "ai",
                          "alle", "in", "nel", "nella", "nei", "con", "un", "una", "uno", "per", "favore", "mi",
                          "ti", "pagina", "sezione", "schermata", "pulsante", "bottone", "tasto", "vista",
                          "e", "che", "da", "dal"}


def _corrisponde(parola: str, nome: list[str]) -> bool:
    """Una parola della richiesta e' una parola del nome del controllo, anche con desinenza diversa
    (stessi primi quattro caratteri: «reparto» / «reparti»)."""
    for n in nome:
        k = 0
        while k < min(len(parola), len(n)) and parola[k] == n[k]:
            k += 1
        if parola == n or k >= 4:
            return True
    return False


def _richiesta_senza_controllo(frase: str, elenco: dict) -> str | None:
    """L'oggetto di una richiesta («apri il report mensile») che nessun nome dell'elenco nomina, oppure None.
    Vale solo per una frase che comincia (dopo i riempitivi) con un verbo di richiesta e ha un oggetto. Non fa
    mai eseguire nulla: decide solo il motivo di una non-azione gia' decisa dal modello."""
    nomi = [_normalizza(a["nome"]).split() for a in elenco["azioni"]]
    for pezzo in re.split(r"[.!?;]+", frase):
        parole = _normalizza(pezzo).split()
        while parole and parole[0] in _RIEMPITIVI:
            parole = parole[1:]
        if not parole or parole[0] not in _VERBI_RICHIESTA:
            continue
        oggetto = [p for p in parole[1:] if p not in _GENERICHE]
        if oggetto and not any(_corrisponde(p, n) for p in oggetto for n in nomi):
            return " ".join(oggetto)
    return None


_DI_ARTICOLATE = {"dei", "degli", "delle", "dello"}
_FUORI_DAL_NOME = _GENERICHE | _DI_ARTICOLATE
MENU_SETTORI = "nel menu Settori"


def _sezione_nominata(frase: str, elenco: dict) -> str | None:
    """L'id della sezione che il complemento oggetto di una richiesta nomina, oppure None (TSK-1323).

    Ripiego del codice quando il modello non sceglie nulla. Il primo passo del modello resta quello di
    TSK-1235: quattro varianti del prompt (e la frase sulle sezioni di TSK-1323) spostavano tema e colore
    su Impostazioni. Qui la regola e' stretta: un pezzo di frase che comincia (dopo i riempitivi) con un
    verbo di richiesta; la testa del complemento, cioe' la prima parola piena dopo il verbo, deve
    corrispondere a UNA sola voce del menu Settori (`dove`). «attiva un flusso ... sul grafo» -> la testa e'
    «flusso», non «grafo»; «imposta tema scuro» -> «tema», nessuna sezione. Le voci del menu senza `dove`
    (menu gia' aperto) non entrano: la regola manca un caso piuttosto che allargarsi."""
    sezioni = [(a["id"], [n for n in _normalizza(a["nome"]).split() if n not in _FUORI_DAL_NOME])
               for a in elenco["azioni"] if a.get("ruolo") == "link" and a.get("dove") == MENU_SETTORI]
    if not sezioni:
        return None
    for pezzo in re.split(r"[.!?;,]+", frase):
        parole = _normalizza(pezzo).split()
        while parole and parole[0] in _RIEMPITIVI:
            parole = parole[1:]
        if not parole or parole[0] not in _VERBI_RICHIESTA:
            continue
        oggetto = [p for p in parole[1:] if p not in _FUORI_DAL_NOME and p not in _VERBI_RICHIESTA]
        if not oggetto:
            continue
        trovate = [i for i, nome in sezioni if _corrisponde(oggetto[0], nome)]
        return trovate[0] if len(trovate) == 1 else None
    return None


def _ids(risposta: Any) -> list[str] | None:
    """Estrae gli id dalla risposta del modello; None se la forma non e' quella attesa."""
    if not isinstance(risposta, dict):
        return None
    if "ids" in risposta:
        v = risposta["ids"]
    elif "id" in risposta:
        v = [] if risposta["id"] is None else [risposta["id"]]
    else:
        return None
    if not isinstance(v, (list, tuple)) or not all(isinstance(x, str) for x in v):
        return None
    return list(dict.fromkeys(v))   # stesso id ripetuto = un solo candidato


def scegli(frase: str, elenco: dict, modello: Callable[[dict], Any], gia_eseguita: str | None = None) -> Scelta:
    if _senza_intento(frase):
        return Scelta(None, NESSUNA_RICHIESTA)   # il modello non viene nemmeno interpellato
    risposta = modello(payload(frase, elenco, gia_eseguita))
    ids = _ids(risposta)
    if ids is None:
        return Scelta(None, "risposta del modello non valida")
    if not ids:
        manca = isinstance(risposta, dict) and risposta.get("manca") is True
        if manca:
            return Scelta(None, NESSUN_CONTROLLO)
        sezione = None if gia_eseguita else _sezione_nominata(frase, elenco)
        if sezione:
            return Scelta(sezione)
        oggetto = _richiesta_senza_controllo(frase, elenco)   # il codice, non solo il modello, dice «non c'e'»
        return Scelta(None, f'nessun controllo "{oggetto}"' if oggetto else NESSUNA_RICHIESTA)
    per_id = {a["id"]: a for a in elenco["azioni"]}
    for i in ids:
        if i not in per_id:   # un'azione inventata non si esegue
            return Scelta(None, f'nessun controllo "{i}"')
    if len(ids) > 1:
        return Scelta(None, "due candidati: " + ", ".join(per_id[i]["nome"] for i in ids)
                      if len(ids) == 2 else f"{len(ids)} candidati: " + ", ".join(per_id[i]["nome"] for i in ids))
    if gia_eseguita and per_id[ids[0]]["nome"] == gia_eseguita:
        return Scelta(None, STESSA_AZIONE)
    return Scelta(ids[0])
