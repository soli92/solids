"""Fatti del Resoconto: testo, gravita', fonte, eta', verbatim dai collettori.

Funzioni pure sulla lista dei pannelli (forma di `/api/state` e dei messaggi `pannello`).
Il modulo NON compone testi e NON introduce numeri: `testo` e' l'etichetta (o la ragione)
dichiarata dal collettore, `valore` e `unita` sono quelli della lettura. Le uniche parole
scritte qui sono nel dizionario `TESTI_DEL_MODULO`, riportato nel payload.

Gravita':
- `coordinamento.qualita_livelli`: la scala `ERRORE/AVVISO/INFO` del motore, un fatto per
  livello (`errore`, `avviso`, `info`). La vista non deduce un livello da un codice.
- altre fonti (token, costi, sessioni, sprint...): REGOLA PROVVISORIA, dichiarata nel payload:
  `info` come default, oppure il livello che la lettura stessa dichiara in `detail.gravita`.
  Da confermare dal committente (Domanda aperta 5).
- fonte illeggibile: `non_osservabile`, che non e' sulla scala e non e' mai `info`.

Id stabile: `<pannello>:<lettura>` (piu' `:<livello>` per la qualita').
"""
from __future__ import annotations

from typing import Iterable, Mapping

from visual.stato_dati import GUASTA, IN_LETTURA, SPENTA, STANTIA, classifica

QUALITA = "coordinamento.qualita_livelli"
LIVELLI = ("ERRORE", "AVVISO", "INFO")
#: ordine crescente di gravita'; `non_osservabile` e' fuori scala e si riporta a parte
SCALA = ("info", "avviso", "errore")
NON_OSSERVABILE = "non_osservabile"
GRAVITA_DEFAULT = "info"

REGOLA_GRAVITA = {
    "coordinamento.qualita_livelli": "scala del motore ERRORE/AVVISO/INFO, un fatto per livello",
    "altre_fonti": "provvisoria: `info` salvo il livello dichiarato dalla lettura in "
                   "`detail.gravita`; da confermare dal committente (Domanda aperta 5)",
    "fonte_illeggibile": "non_osservabile: fuori scala, mai info",
    "soglia_costo": "soglia di costo superata: avviso; sotto soglia: info (committente, 2026-11-23)",
}

#: Letture che nel Resoconto rappresenta un aggregato della vista, e che quindi non diventano un
#: fatto: lo stesso numero, dalla stessa fonte, comparirebbe due volte. `g-run` («Agenti in corso»)
#: si calcola da `flusso.in_corso` e porta la frase di perimetro (TSK-1176, committente 2026-11-24).
#: Con la fonte guasta il collettore emette una sola lettura `flusso`, che resta un fatto
#: «non osservabile». Il payload lo dichiara in `negli_aggregati`.
NEGLI_AGGREGATI = {"flusso.in_corso": "g-run"}

#: Le sole parole scritte da questo modulo, tutte strutturali.
TESTI_DEL_MODULO = {
    "stantio": "stantio: lettura di {n} min fa",
}


def _vuoto(valore) -> bool:
    return valore == 0 or valore == [] or valore == {} or valore == ""


def _perimetro(r: Mapping) -> dict:
    return {"fonte": r.get("source"), "lettura": r.get("key"),
            "osservato_alle": r.get("observed_at"), "eta_s": r.get("age_seconds")}


def _stantio(r: Mapping) -> dict | None:
    if not (r.get("available") and r.get("stale")):
        return None
    n = max(1, round((r.get("age_seconds") or 0) / 60))
    return {"minuti": n, "avvertenza": TESTI_DEL_MODULO["stantio"].format(n=n)}


def _fatto(id_: str, testo, gravita: str, r: Mapping, **extra) -> dict:
    return {"id": id_, "testo": testo, "gravita": gravita, "fonte": r.get("source"),
            "eta_s": r.get("age_seconds"), "eta_dato_s": r.get("data_age_seconds"),
            "stantio": _stantio(r), **extra}


def _gravita_dichiarata(r: Mapping) -> str:
    g = (r.get("detail") or {}).get("gravita")
    return g if g in SCALA else GRAVITA_DEFAULT


def _fatti_qualita(p: Mapping, r: Mapping) -> tuple:
    """Un fatto per livello, nell'ordine della fonte; l'aggregato porta il livello massimo
    PRESENTE (conteggio > 0), mai `info` per default."""
    base = f"{p['key']}:{r.get('key')}"
    valore = r.get("value") or {}
    detail = r.get("detail") or {}
    interi = (detail.get("disponibile") is True and
              all(isinstance(valore.get(l), int) and not isinstance(valore.get(l), bool)
                  for l in LIVELLI))
    if not interi:
        # Q4: totale senza livello = collasso vietato; il fatto e' «livello non disponibile»
        f = _fatto(base, r.get("label") or r.get("key"), NON_OSSERVABILE, r,
                   stato="livello_non_disponibile", valore=valore, unita=r.get("unit"),
                   dettaglio_totale=detail.get("totale"))
        return [f], {"id": base, "gravita": NON_OSSERVABILE, "parti": [f["id"]]}
    fatti = []
    for livello in LIVELLI:
        n = valore[livello]
        extra = {"stato": "letto", "livello": livello, "valore": n, "unita": r.get("unit"),
                 "negativo": n == 0}
        if n == 0:
            extra["perimetro"] = _perimetro(r)
        fatti.append(_fatto(f"{base}:{livello}", r.get("label") or r.get("key"),
                            livello.lower(), r, **extra))
    presenti = [f for f in fatti if f["valore"] > 0]
    massima = max((f["gravita"] for f in presenti), key=SCALA.index) if presenti else None
    return fatti, {"id": base, "gravita": massima, "parti": [f["id"] for f in fatti],
                   "presenti": [f["id"] for f in presenti]}


def _fatti_pannello(p: Mapping, spente: Mapping) -> tuple:
    c = classifica(p, spente)
    letture = p.get("readings") or []
    fatti, aggregati, visti = [], [], {}

    def ident(base: str) -> str:
        visti[base] = visti.get(base, 0) + 1
        return base if visti[base] == 1 else f"{base}#{visti[base]}"

    for r in letture:
        if r.get("key") in NEGLI_AGGREGATI:
            continue
        base = ident(f"{p['key']}:{r.get('key')}")
        if not r.get("available"):
            stato = {SPENTA: SPENTA, IN_LETTURA: IN_LETTURA}.get(c["stato"], "non_osservabile")
            # testo = la ragione del collettore, in testa; mai un conteggio al suo posto
            fatti.append(_fatto(base, r.get("reason"), NON_OSSERVABILE, r, stato=stato,
                                valore=None, unita=r.get("unit"), titolo=p.get("titolo")))
            continue
        if r.get("key") == QUALITA:
            fs, agg = _fatti_qualita(p, r)
            fatti.extend(fs)
            aggregati.append(agg)
            continue
        valore = r.get("value")
        extra = {"stato": "letto", "valore": valore, "unita": r.get("unit")}
        if _vuoto(valore) or (valore is None):
            extra.update(negativo=True, perimetro=_perimetro(r))
            testo = r.get("vuoto") or r.get("label") or r.get("key")
        else:
            testo = r.get("label") or r.get("key")
        fatti.append(_fatto(base, testo, _gravita_dichiarata(r), r, **extra))
    return fatti, aggregati


def fatti_dei_pannelli(pannelli: Iterable[Mapping], spente: Mapping | None = None) -> dict:
    """Il payload: fatti verbatim, aggregati che conservano la gravita', regola dichiarata."""
    spente = spente or {}
    pannelli = list(pannelli)  # si scorre due volte: fatti e `negli_aggregati`
    fatti, aggregati = [], []
    for p in pannelli:
        f, a = _fatti_pannello(p, spente)
        fatti.extend(f)
        aggregati.extend(a)
    # indici per gravita' come elenchi di id, non conteggi: nessun numero nuovo. Un negativo
    # (conteggio zero) non porta la gravita' del suo livello: non c'e' nulla di quel livello.
    per_gravita = {g: [f["id"] for f in fatti if f["gravita"] == g and not f.get("negativo")]
                   for g in (*reversed(SCALA), NON_OSSERVABILE)}
    massima = next((g for g in reversed(SCALA) if per_gravita[g]), None)
    return {
        "fatti": fatti,
        "aggregati": aggregati,
        "per_gravita": per_gravita,
        "gravita_massima": massima,
        "non_osservabili": per_gravita[NON_OSSERVABILE],
        "scala": list(SCALA),
        "regola_gravita": REGOLA_GRAVITA,
        "testi_del_modulo": TESTI_DEL_MODULO,
        "negli_aggregati": {f"{p['key']}:{r.get('key')}": NEGLI_AGGREGATI[r.get("key")]
                            for p in pannelli for r in (p.get("readings") or [])
                            if r.get("key") in NEGLI_AGGREGATI},
    }
