"""Reparto Conoscenza, forma «documenti»: pagine per stato, ultime pagine toccate, relazioni.

Nessun secondo parser della wiki: il calcolo delle pagine e degli archi e' quello del grafo
della conoscenza (`visual.grafo.Grafo`, che a sua volta carica `tools/graph/build_graph.py`).
Le ultime pagine toccate si leggono da `wiki/log.md`: le voci piu' recenti, e le pagine che
ciascuna cita (`[[slug]]` o `wiki/...md`) e che esistono nel grafo.

Cosa NON dice:
- gli archi non hanno una data propria: la loro eta' e' quella della costruzione del grafo
  (`dati.relazioni.eta_secondi`), non quella dell'ultima modifica di una relazione;
- una pagina citata in una voce del log e' «toccata» secondo il log, non secondo git.

Costo: il grafo intero si costruisce in ~1,5 s sul repo reale (misura in `visual/grafo.py`).
Il grafo e' quello della plancia, registrato per radice (`visual.grafo.grafo_per_radice`): una
sola istanza per processo, con la sua cache per impronta.
"""
from __future__ import annotations

import pathlib
import re
import time

from visual.grafo_sorgente import SORGENTE as SORGENTE_GRAFO

REPARTO = "conoscenza"
FORMA = "documenti"
FONTE = f"{SORGENTE_GRAFO} + wiki/log.md"
CAPABILITY = "grafo_conoscenza"

#: Oltre questa eta' dell'ultima voce del log il dato e' «stantio».
STANTIO_DOPO_S = 14 * 24 * 3600
#: Quante voci recenti del log si considerano e quante pagine recenti si riportano.
VOCI_LOG = 8
PAGINE_RECENTI = 10
STATI = ("draft", "review", "approved")

REGOLA_GRAVITA = ("tutte le letture di questo reparto hanno gravità «info» (default dichiarato, "
                  "provvisorio): pagine e relazioni descrivono lo stato della wiki, non un guasto")

_INTESTAZIONE = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\] .*$", re.M)
_WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
_PERCORSO = re.compile(r"wiki/[A-Za-z0-9_./-]+\.md")


def _risposta(stato, ragione=None, data_at=None, letture=None, dati=None) -> dict:
    return {"reparto": REPARTO, "forma": FORMA, "fonte": FONTE, "stato": stato, "ragione": ragione,
            "data_at": data_at,
            "eta_secondi": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
            "letture": letture or [], "dati": dati or {}, "regola_gravita": REGOLA_GRAVITA}


def _capability_accesa(root: pathlib.Path) -> "tuple[bool | None, str | None]":
    """(acceso, ragione). `None` = config illeggibile. Blocco assente = spento."""
    try:
        testo = (root / "factory.config.yaml").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return None, f"factory.config.yaml non leggibile ({type(e).__name__}: {e})"
    blocco = None
    for riga in testo.splitlines():
        if riga[:1].isalpha():
            blocco = riga.split(":")[0]
        elif blocco == CAPABILITY and re.match(r"\s+enabled:\s*true\b", riga):
            return True, None
    return False, None


def _grafo(root: pathlib.Path) -> "Grafo":
    # Import tardivo: `visual.grafo` importa `visual.collectors`, che importa questo modulo.
    from visual.grafo import grafo_per_radice

    return grafo_per_radice(root)


def _voci_log(testo: str) -> list:
    """Voci in ordine di file, con data: [(data_epoch, intestazione, corpo)]."""
    corrispondenze = list(_INTESTAZIONE.finditer(testo))
    voci = []
    for i, m in enumerate(corrispondenze):
        fine = corrispondenze[i + 1].start() if i + 1 < len(corrispondenze) else len(testo)
        try:
            epoca = time.mktime(time.strptime(m.group(1), "%Y-%m-%d"))
        except ValueError:
            continue
        voci.append((epoca, m.group(0), testo[m.end():fine]))
    return voci


def _risolvi(corpo: str, nodi: dict, per_nome: dict) -> list:
    """Id delle pagine wiki del grafo citate nel corpo; un nome ambiguo non si indovina."""
    trovate = []
    for p in _PERCORSO.findall(corpo):
        if p in nodi:
            trovate.append(p)
    for s in _WIKILINK.findall(corpo):
        ids = per_nome.get(s.strip().lower().removesuffix(".md"), [])
        if len(ids) == 1:
            trovate.append(ids[0])
    return list(dict.fromkeys(p for p in trovate if p != "wiki/log.md"))


def leggi(root: pathlib.Path, grafo: "Grafo | None" = None) -> dict:
    """`grafo`: l'istanza gia' tenuta dalla plancia (`Plancia.grafo`), per non costruire il
    grafo due volte (14 s a freddo sul repo reale il 2026-11-23). Senza, quella registrata per radice."""
    try:
        return _leggi(pathlib.Path(root), grafo)
    except Exception as e:   # noqa: BLE001 — un guasto e' un dato, non un'eccezione
        return _risposta("non_osservabile", f"{type(e).__name__}: {e}")


def _leggi(root: pathlib.Path, grafo: "Grafo | None" = None) -> dict:
    acceso, ragione = _capability_accesa(root)
    if acceso is None:
        return _risposta("non_osservabile", ragione)
    if not acceso:
        return _risposta("spenta", f"`{CAPABILITY}.enabled` non è true in factory.config.yaml: "
                                   "il grafo della conoscenza è spento, non guasto")
    lettura = (grafo or _grafo(root)).leggi()
    if not lettura.available:
        return _risposta("non_osservabile", f"grafo della conoscenza non costruibile: {lettura.reason}")
    indice = lettura.value
    nodi = indice["nodi"]
    wiki = {i: n for i, n in nodi.items() if n.get("tipo") == "wiki"}

    per_stato = {s: sum(1 for n in wiki.values() if n.get("status") == s) for s in STATI}
    per_stato["non_dichiarato"] = len(wiki) - sum(per_stato.values())
    archi = [a for lista in indice["uscenti"].values() for a in lista]
    relazioni = {
        "totale": len(archi),
        "per_origine": {o: sum(1 for a in archi if a.get("origin") == o)
                        for o in sorted({a.get("origin") for a in archi})},
        "non_risolte": sum(1 for a in archi if a.get("resolution") in ("unresolved-path", "id-kanban")),
        "eta_secondi": round(lettura.age_seconds(), 1),
        "costruito_in_s": lettura.detail.get("costruito_in_s"),
        "nota_eta": "età della costruzione del grafo: i collegamenti non hanno una data propria",
    }

    try:
        testo_log = (root / "wiki" / "log.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return _risposta("non_osservabile", f"wiki/log.md non leggibile ({type(e).__name__}: {e}); "
                                            "le pagine per stato e le relazioni non si mostrano senza di esso")
    voci = _voci_log(testo_log)
    if not voci:
        return _risposta("non_osservabile", "wiki/log.md senza voci datate (`## [AAAA-MM-GG] ...`)")

    per_nome: dict = {}
    for i in wiki:
        per_nome.setdefault(i.rsplit("/", 1)[-1][:-3].lower(), []).append(i)
    recenti = sorted(voci, key=lambda v: v[0])[-VOCI_LOG:][::-1]   # piu' recente prima
    letture, viste = [], set()
    for epoca, intestazione, corpo in recenti:
        for pagina in _risolvi(corpo, wiki, per_nome):
            if pagina in viste or len(letture) >= PAGINE_RECENTI:
                continue
            viste.add(pagina)
            letture.append({"testo": intestazione, "agente": None, "fonte": "wiki/log.md",
                            "gravita": "info", "data_at": epoca,
                            "eta_secondi": round(max(0.0, time.time() - epoca), 1),
                            "pagina": pagina, "titolo": wiki[pagina].get("titolo"),
                            "stato_pagina": wiki[pagina].get("status")})
    ultima = max(v[0] for v in voci)
    dati = {"pagine_totale": len(wiki), "pagine_per_stato": per_stato, "relazioni": relazioni,
            "voci_log_lette": len(recenti), "ultima_voce_log": time.strftime("%Y-%m-%d", time.localtime(ultima))}
    eta = time.time() - ultima
    if eta > STANTIO_DOPO_S:
        return _risposta("stantia", f"l'ultima voce di wiki/log.md ha più di {STANTIO_DOPO_S // 86400} giorni",
                         ultima, letture, dati)
    return _risposta("leggibile", None, ultima, letture, dati)
