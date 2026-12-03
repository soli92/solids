"""Compositore deterministico a regole del Resoconto: dai fatti al piano.

Il compositore sceglie la DISPOSIZIONE, mai le affermazioni. Dato lo stato (i fatti di
`visual.fatti`) produce un piano: l'ordine dei blocchi, i fatti per `id` e le parole di
collegamento. Non scrive un fatto, non introduce un numero, non toglie un livello di
gravita', non scrive «va tutto bene» ne' un negativo non osservato.

Regole, scritte qui e dichiarate nel piano (`regole`):
- raggruppamento: «per gravita'» se almeno un fatto letto e' sopra `info` o una fonte non e'
  osservabile, altrimenti «per reparto»;
- promozione: il primo blocco, `testa`, porta la gravita' massima, ogni fatto a quel livello (se sopra `info`),
  ogni fonte non osservabile e la caduta del canale; vale per entrambi i raggruppamenti;
- ordine: gravita' decrescente, poi `id` (decisione del maintainer, DECISIONI EP-122, TSK-1247): l'eta' della
  lettura NON conta, perche' cambia a ogni lettura e rimescolava i fatti di pari gravita' fra due letture, facendo
  saltare il pannello sotto gli occhi di chi legge (TSK-963). Nessun tempo, nessun caso, nessun insieme iterato
  senza ordinamento: a fatti uguali, piano uguale.

Le sole parole del piano sono quelle di `VOCABOLARIO` (cornici e collegamenti). Il piano e'
una struttura di dati: nessun modello a runtime.
"""
from __future__ import annotations

import re
from typing import Iterable, Mapping

from visual.collectors.reparti import _carica_reparti
from visual.fatti import NON_OSSERVABILE, SCALA, fatti_dei_pannelli

REPARTI = _carica_reparti()                       # slug -> nome esteso, dal lint
REPARTI_ORDINE = tuple(REPARTI)

PER_REPARTO = "per_reparto"
PER_GRAVITA = "per_gravita"
ID_GRAVITA_MASSIMA = "gravita_massima"

#: Parole dei collegamenti tra fatti.
COLLEGAMENTI = ("e", "inoltre", "ancora", "poi")

#: Pannello -> reparto, per le letture che non dichiarano il campo `reparto`.
#: PROVVISORIA, da confermare dal committente; un pannello non elencato va nel default.
REPARTO_DEL_PANNELLO = {
    "coordinamento": "qualita",
    "events": "esercizio",
    "sessions": "esercizio",
    "sessione": "esercizio",
    "flusso": "esercizio",
    "reparti": "governo",
    "tokens": "governo",
    "cost_alert": "governo",
    "sprint": "prodotto",
}
REPARTO_DEFAULT = "governo"

_RANGO = {"info": 0, "avviso": 1, "errore": 2, NON_OSSERVABILE: 3}
_GRAVI = ("avviso", "errore", NON_OSSERVABILE)

CORNICE_TESTA = "In testa:"
CORNICE_AGGREGATI = "Segnalazioni per livello e agenti:"
CORNICE_INFO = "Informazioni"
CORNICE_INFO_ALTRE = "Mostra le altre informazioni"
CORNICE_LIVELLO = {"errore": "Errori", "avviso": "Avvisi"}


def cornice_reparto(slug: str) -> str:
    return "Per " + REPARTI[slug].lower() + " risulta:"


def cornice_reparto_altri(slug: str) -> str:
    return "Altri fatti di " + REPARTI[slug]


def cornice_livello(gravita: str) -> str:
    return CORNICE_LIVELLO[gravita]


def _parole(testo: str) -> list:
    return [m.lower() for m in re.findall(r"[^\W\d_]+|\d+", testo)]


_BASE = ("in testa altri fatti gravità massima letta fonti fonte non osservabili osservabile "
         "segnalazioni per livello agenti reparto risulta inoltre e ancora poi con dal più "
         "recente livello informativo info avviso errore guasta riepilogo canale del la il lo "
         "di a da dei delle degli").split()
#: Parole dei titoli dei gruppi (una riga per fatto): approvate dal maintainer con le altre
#: modifiche alla resa del piano (DECISIONI EP-122, TSK-1247 Q3).
_GRUPPI = ("altre avvisi dalla errori già gli guaste informazione informazioni le mostra nessun "
           "nessuna restanti segnalazione sono").split()
#: Le sole parole ammesse nelle cornici e nei collegamenti del piano.
VOCABOLARIO = tuple(sorted(set(_BASE) | set(_GRUPPI) | {w for n in REPARTI.values() for w in _parole(n)}))

REGOLE = {
    "scelta": "Per gravità se almeno un fatto letto è sopra info o una fonte non è osservabile; "
              "altrimenti per reparto.",
    "raggruppamento": "Per reparto: un blocco per reparto, i fatti sopra info in chiaro e gli "
                      "altri chiusi. Per gravità: un blocco per livello, dal più grave; delle "
                      "informazioni resta in vista la prima, le altre in un blocco chiuso. Un "
                      "fatto per riga.",
    "promozione": "In testa, in entrambi i raggruppamenti: la gravità massima, ogni fatto a "
                  "quel livello, ogni fonte non osservabile e la caduta del canale.",
    "ordine": "Gravità decrescente, poi per identificativo: l'ordine non cambia da una lettura "
              "all'altra se non cambiano i fatti.",
    "limite": "Il piano dispone i fatti per identificativo: non li riscrive, non aggiunge "
              "numeri, non toglie un livello di gravità.",
}


class PianoNonValido(ValueError):
    """Il piano omette un fatto, o contiene un numero o una parola fuori vocabolario."""


# -- reparto ------------------------------------------------------------------------------
def _reparti_dichiarati(pannelli: Iterable[Mapping]) -> dict:
    """(pannello, lettura) -> slug, dal campo `reparto` della lettura se valido."""
    out = {}
    for p in pannelli:
        for r in p.get("readings") or []:
            if r.get("reparto") in REPARTI:
                out[(p.get("key"), r.get("key"))] = r["reparto"]
    return out


def _reparto_del_fatto(fid: str, dichiarati: Mapping) -> str:
    pannello, _, resto = fid.partition(":")
    resto = resto.split("#")[0]
    for candidato in (resto, resto.rsplit(":", 1)[0]):
        if (pannello, candidato) in dichiarati:
            return dichiarati[(pannello, candidato)]
    return REPARTO_DEL_PANNELLO.get(pannello, REPARTO_DEFAULT)


# -- composizione -------------------------------------------------------------------------
def _chiave(f: Mapping):
    return (-_RANGO.get(f["gravita"], 0), f["id"])


def _chiave_id(f: Mapping):
    return f["id"]


def _grave(f: Mapping) -> bool:
    return f["gravita"] in _GRAVI and not f.get("negativo")


def _voci(ids: list, collegamenti: tuple | None) -> list:
    voci = []
    for i, fid in enumerate(ids):
        coll = None if (i == 0 or not collegamenti) else collegamenti[(i - 1) % len(collegamenti)]
        voci.append({"collegamento": coll, "fatto": fid})
    return voci


def _blocco(tipo, cornice, ids, *, reparto=None, chiuso=False, collegamenti=None, **extra):
    b = {"tipo": tipo, "cornice": cornice, "reparto": reparto, "chiuso": chiuso,
         "voci": _voci(ids, collegamenti)}
    b.update(extra)
    return b


def _testa(payload: Mapping, fatti: list) -> tuple:
    massima = payload.get("gravita_massima")
    massima = massima if massima in ("avviso", "errore") else None   # `info` non si promuove
    scelti = []
    for f in fatti:
        if f["id"] in payload["non_osservabili"] or f.get("kind") == "canale" \
                or str(f["id"]).startswith("canale:") \
                or (massima and f["gravita"] == massima and not f.get("negativo")):
            scelti.append(f)
    scelti.sort(key=_chiave)
    ids = [ID_GRAVITA_MASSIMA] + [f["id"] for f in scelti]
    return _blocco("testa", CORNICE_TESTA, ids), {f["id"] for f in scelti}


def _piano_per_reparto(payload, fatti, in_testa, testa, dichiarati) -> dict:
    blocchi = [testa]
    agg = sorted(a["id"] for a in payload["aggregati"] if a["id"] not in in_testa)
    if agg:
        blocchi.append(_blocco("aggregati", CORNICE_AGGREGATI, agg))
    resto = [f for f in fatti if f["id"] not in in_testa]
    for slug in REPARTI_ORDINE:
        suoi = sorted((f for f in resto if _reparto_del_fatto(f["id"], dichiarati) == slug),
                      key=_chiave)
        segnalati = [f for f in suoi if f["gravita"] != "info" and not f.get("negativo")]
        altri = [f for f in suoi if f not in segnalati]
        if segnalati:
            blocchi.append(_blocco("reparto", cornice_reparto(slug),
                                   [f["id"] for f in segnalati], reparto=slug))
        if altri:
            cornice = cornice_reparto_altri(slug) if segnalati else REPARTI[slug]
            blocchi.append(_blocco("reparto", cornice, [f["id"] for f in altri],
                                   reparto=slug, chiuso=True))
    return {"blocchi": blocchi}


def _piano_per_gravita(payload, fatti, in_testa, testa) -> dict:
    blocchi = [testa]
    agg = sorted(a["id"] for a in payload["aggregati"] if a["id"] not in in_testa)
    if agg:
        blocchi.append(_blocco("aggregati", CORNICE_AGGREGATI, agg))
    resto = [f for f in fatti if f["id"] not in in_testa]
    for livello in ("errore", "avviso"):
        L = sorted((f for f in resto if f["gravita"] == livello and not f.get("negativo")),
                   key=_chiave_id)
        if L:
            blocchi.append(_blocco("livello", cornice_livello(livello), [f["id"] for f in L],
                                   livello=livello))
    visti = {v["fatto"] for b in blocchi for v in b["voci"]}
    info = sorted((f for f in resto if f["id"] not in visti), key=_chiave_id)
    if info:
        # la prima per identificativo resta in vista, le altre in un blocco chiuso (un fatto grave
        # non e' mai qui: le gravi stanno in testa o nei livelli)
        blocchi.append(_blocco("info", CORNICE_INFO, [info[0]["id"]], livello="info"))
        if len(info) > 1:
            blocchi.append(_blocco("info_altre", CORNICE_INFO_ALTRE, [f["id"] for f in info[1:]],
                                   chiuso=True, livello="info"))
    return {"blocchi": blocchi}


def scegli_raggruppamento(payload: Mapping) -> str:
    sopra_info = payload.get("gravita_massima") in ("avviso", "errore")
    return PER_GRAVITA if (sopra_info or payload.get("non_osservabili")) else PER_REPARTO


def componi_dai_fatti(payload: Mapping, pannelli: Iterable[Mapping]) -> dict:
    """Il piano a partire dal payload di `fatti_dei_pannelli` e dai pannelli che l'hanno prodotto."""
    dichiarati = _reparti_dichiarati(pannelli)
    fatti = sorted(payload["fatti"], key=_chiave)
    testa, in_testa = _testa(payload, fatti)
    return {
        "raggruppamento": scegli_raggruppamento(payload),
        "regole": dict(REGOLE),
        "vocabolario": list(VOCABOLARIO),
        "piani": {
            PER_REPARTO: _piano_per_reparto(payload, fatti, in_testa, testa, dichiarati),
            PER_GRAVITA: _piano_per_gravita(payload, fatti, in_testa, testa),
        },
    }


def componi(pannelli: Iterable[Mapping], spente: Mapping | None = None) -> dict:
    pannelli = list(pannelli)
    return componi_dai_fatti(fatti_dei_pannelli(pannelli, spente), pannelli)


# -- controllo ----------------------------------------------------------------------------
def valida_piano(piano: Mapping, fatti: Mapping) -> None:
    """Solleva `PianoNonValido` se il piano non rispetta le regole; altrimenti ritorna."""
    errori = []
    per_id = {f["id"]: f for f in fatti["fatti"]}
    noti = set(per_id) | {a["id"] for a in fatti["aggregati"]} | {ID_GRAVITA_MASSIMA}
    ammesse = set(VOCABOLARIO)
    if piano.get("vocabolario") != list(VOCABOLARIO):
        errori.append("il vocabolario del piano non e' quello dichiarato")
    if piano.get("raggruppamento") not in (PER_REPARTO, PER_GRAVITA):
        errori.append("raggruppamento sconosciuto")
    for nome in (PER_REPARTO, PER_GRAVITA):
        blocchi = ((piano.get("piani") or {}).get(nome) or {}).get("blocchi") or []
        if not blocchi or blocchi[0].get("tipo") != "testa":
            errori.append(f"{nome}: il primo blocco non e' la testa")
            continue
        visti = []
        for b in blocchi:
            for parola in _parole(b.get("cornice") or "") + _parole(b.get("elenco") or ""):
                if parola not in ammesse:
                    errori.append(f"{nome}: parola fuori vocabolario o numero: {parola!r}")
            if b.get("reparto") not in (None, *REPARTI):
                errori.append(f"{nome}: reparto sconosciuto")
            for v in b.get("voci") or []:
                if v.get("collegamento") is not None and v["collegamento"] not in COLLEGAMENTI:
                    errori.append(f"{nome}: collegamento fuori vocabolario: {v['collegamento']!r}")
                if v.get("fatto") not in noti:
                    errori.append(f"{nome}: fatto sconosciuto: {v.get('fatto')!r}")
                    continue
                visti.append(v["fatto"])
                f = per_id.get(v["fatto"])
                if f is None:
                    continue
                if b.get("tipo") == "livello" and f["gravita"] != b.get("livello"):
                    errori.append(f"{nome}: {f['id']} ha gravita' {f['gravita']} "
                                  f"in un blocco {b.get('livello')}")
                if b.get("chiuso") and _grave(f):
                    errori.append(f"{nome}: {f['id']} ({f['gravita']}) in un blocco chiuso")
        testa_ids = {v["fatto"] for v in blocchi[0].get("voci") or []}
        if ID_GRAVITA_MASSIMA not in testa_ids:
            errori.append(f"{nome}: la testa non porta la gravita' massima")
        massima = fatti.get("gravita_massima")
        massima = massima if massima in ("avviso", "errore") else None
        richiesti = set(fatti.get("non_osservabili") or [])
        richiesti |= {f["id"] for f in fatti["fatti"]
                      if (massima and f["gravita"] == massima and not f.get("negativo"))
                      or f.get("kind") == "canale"}
        for fid in sorted(richiesti - testa_ids):
            errori.append(f"{nome}: {fid} manca dalla testa")
        for fid in sorted(set(per_id) - set(visti)):
            errori.append(f"{nome}: il fatto {fid} manca dal piano")
        doppi = sorted({x for x in visti if visti.count(x) > 1})
        for fid in doppi:
            errori.append(f"{nome}: il fatto {fid} compare piu' volte")
    if errori:
        raise PianoNonValido("; ".join(errori))
