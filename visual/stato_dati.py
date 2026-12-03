"""Stato dei dati: una riga per fonte, con uno stato esplicito.

Funzioni pure: ricevono la lista dei pannelli (la forma di `panels` in `/api/state` e dei
messaggi `pannello` del canale push) e restituiscono il payload. Lo stesso calcolo serve la
rotta HTTP e il client che riceve i pannelli dal canale: nessun secondo percorso di lettura.

Stati di una fonte:

- `letta`       almeno una lettura disponibile e nessuna stantia;
- `stantia`     disponibile ma letta da piu' di `stale_after_seconds`: porta l'eta';
- `guasta`      nessuna lettura disponibile e la fonte non e' spenta: porta la ragione;
- `spenta`      la capability e' spenta nella configurazione: porta la ragione, NON e' un guasto;
- `in_lettura`  una lettura e' in volo e non c'e' ancora un valore: porta da quanti secondi
                (`in_lettura_da_s`). Oltre `LIMITE_IN_LETTURA_S` la fonte e' `guasta`: una
                lettura che non finisce mai non resta neutra per sempre (TSK-1250 D4).

Spento non e' guasto: i due conteggi sono separati. `guasti.n` non e' mai un «0» quando
qualche fonte e' ancora in lettura: `guasti.completo` lo dichiara.
"""
from __future__ import annotations

from typing import Iterable, Mapping

LETTA, STANTIA, GUASTA, SPENTA, IN_LETTURA = "letta", "stantia", "guasta", "spenta", "in_lettura"
STATI = (LETTA, STANTIA, GUASTA, SPENTA, IN_LETTURA)

#: La parola che una persona legge, dichiarata qui: la vista non la compone.
PAROLE = {LETTA: "osservabile", STANTIA: "stantia", GUASTA: "non osservabile",
          SPENTA: "spenta", IN_LETTURA: "in lettura"}

#: Pannello -> blocco di `factory.config.yaml` che lo accende. Una capability spenta rende il
#: pannello non osservabile per scelta, non per guasto. Elenco dichiarato, non dedotto dal
#: testo di una ragione.
CAPABILITY_DEI_PANNELLI = {"cost_alert": "cost_alert"}

#: La ragione di ogni fonte che puo' essere spenta per scelta, in frase per le persone: niente
#: chiavi di configurazione ne' percorsi.
RAGIONE_SPENTA = {"cost_alert": "Il controllo dei costi è spento nella configurazione."}

#: Oltre questi secondi una fonte ancora «in lettura» e' un guasto visibile (TSK-1250 D4,
#: decisione del maintainer del 2026-11-27).
LIMITE_IN_LETTURA_S = 60

#: I gruppi del settore Stato dei dati (TSK-1250 D3): la domanda a cui il dato risponde e
#: dove si interviene se e' guasto. Ordine fisso, non per gravita'. Una fonte nuova senza
#: gruppo finisce in «Altre fonti» e un test lo segnala: l'elenco si tiene qui, a mano.
GRUPPI = (
    {"id": "adesso", "titolo": "Adesso",
     "domanda": "Cosa succede ora, su questa macchina.",
     "fonti": ("sessione", "sessions", "subagenti_in_corso")},
    {"id": "attivita", "titolo": "Attività e agenti",
     "domanda": "Cosa è stato fatto, e da chi.",
     "fonti": ("events", "flusso", "flussi_sessioni", "reparti", "reparti_letture")},
    {"id": "avanzamento", "titolo": "Avanzamento del lavoro",
     "domanda": "A che punto sono lo sprint e le attività.",
     "fonti": ("sprint", "coordinamento")},
    {"id": "costi", "titolo": "Costi",
     "domanda": "Quanto è stato speso, e contro quali soglie.",
     "fonti": ("tokens", "cost_alert")},
    {"id": "review", "titolo": "Review vocale",
     "domanda": "L'ascolto della review e i rilievi proposti.",
     "fonti": ("ascolto_review", "rilievi")},
)
ALTRE = {"id": "altre", "titolo": "Altre fonti",
         "domanda": "Fonti che non hanno ancora un gruppo.", "fonti": ()}
_GRUPPO_DI = {k: g["id"] for g in GRUPPI for k in g["fonti"]}

#: Le fonti che aprono «Valori letti» (PROPOSTA.md di TSK-1250 §3, approvata): solo quelle i cui valori
#: non scalari non hanno un'altra sede nella plancia. Flusso, Flussi per sessione, Reparti e Letture di
#: dettaglio dei reparti hanno il loro settore: ripeterli qui era un muro di chiavi tecniche (visual
#: oracle iter 1, D1 e D2). Elenco dichiarato, non dedotto.
CON_VALORI_LETTI = frozenset({"sessione", "events", "sprint", "coordinamento", "sessions", "subagenti_in_corso"})


def spente_da_config(pannelli: Iterable[Mapping], attive: Iterable[str]) -> dict:
    """`{chiave pannello: ragione}` per i pannelli la cui capability non e' tra le attive."""
    attive = set(attive)
    spente = {}
    for p in pannelli:
        blocco = CAPABILITY_DEI_PANNELLI.get(p.get("key"))
        if blocco and blocco not in attive:
            spente[p["key"]] = RAGIONE_SPENTA.get(p["key"]) or (
                f"La fonte «{p.get('titolo') or p['key']}» è spenta nella configurazione.")
    return spente


def _spento_dichiarato(p: Mapping, spente: Mapping) -> str | None:
    """Ragione di spegnimento se il pannello e' spento e non osservabile; altrimenti None."""
    if p.get("observable"):
        return None
    if p.get("key") in spente:
        return spente[p["key"]]
    letture = p.get("readings") or []
    if p.get("spento") is True or (letture and all(r.get("spento") is True for r in letture)):
        return next((r.get("reason") for r in letture if r.get("reason")), "spenta")
    return None


def classifica(p: Mapping, spente: Mapping | None = None) -> dict:
    """Stato esplicito di un pannello: `{stato, ragione, capability_spenta}`."""
    spente = spente or {}
    letture = p.get("readings") or []
    ragione_spento = _spento_dichiarato(p, spente)
    if ragione_spento is not None:
        return {"stato": SPENTA, "ragione": ragione_spento}
    if p.get("in_lettura") is True and not p.get("observable"):
        da = p.get("in_lettura_da_s")
        if da is not None and da > LIMITE_IN_LETTURA_S:
            return {"stato": GUASTA,
                    "ragione": f"lettura in corso da {round(da)} s, oltre il limite di "
                               f"{LIMITE_IN_LETTURA_S} s: la fonte non risponde"}
        return {"stato": IN_LETTURA,
                "ragione": next((r.get("reason") for r in letture if r.get("reason")), None)}
    if not p.get("observable"):
        ragioni = [r.get("reason") for r in letture if r.get("reason")]
        return {"stato": GUASTA, "ragione": "; ".join(dict.fromkeys(ragioni)) or "nessuna ragione dichiarata"}
    if any(r.get("available") and r.get("stale") for r in letture):
        eta = max(r.get("age_seconds") or 0 for r in letture if r.get("available") and r.get("stale"))
        return {"stato": STANTIA, "ragione": f"stantio: lettura di {max(1, round(eta / 60))} min fa"}
    return {"stato": LETTA, "ragione": None}


def _scalare(v) -> bool:
    return v is None or isinstance(v, (str, int, float, bool))


def _vuoto(v) -> bool:
    return v is None or (isinstance(v, (list, dict, str)) and not v)


def valori_letti(p: Mapping) -> list:
    """Le letture che il settore apre in «Valori letti» (TSK-1250 D1, finding 2'): solo per le fonti
    di `CON_VALORI_LETTI`, e solo quelle disponibili, NON scalari e NON vuote. Gli scalari hanno gia'
    una sede (il Resoconto) e un elenco vuoto non mostra niente: una fonte senza valori di questo
    tipo non ha il controllo, cosi' nulla si apre per ripetere la riga."""
    if p.get("key") not in CON_VALORI_LETTI:
        return []
    return [r for r in (p.get("readings") or [])
            if r.get("available") and not _scalare(r.get("value")) and not _vuoto(r.get("value"))]


def riga(p: Mapping, spente: Mapping | None = None) -> dict:
    letture = p.get("readings") or []
    c = classifica(p, spente)
    utili = [r for r in letture if r.get("available")] or letture
    etas = [r["age_seconds"] for r in utili if r.get("age_seconds") is not None]
    dati = [r["data_age_seconds"] for r in utili if r.get("data_age_seconds") is not None]
    non_disp = [r for r in letture if not r.get("available")]
    return {
        "key": p.get("key"),
        "titolo": p.get("titolo"),
        "source": p.get("source"),
        "stato": c["stato"],
        "parola": PAROLE[c["stato"]],
        "ragione": c["ragione"],
        # la lettura piu' vecchia tra quelle che contano: non si annuncia fresca una fonte
        # di cui una parte e' vecchia
        "age_seconds": max(etas) if etas else None,
        "data_age_seconds": max(dati) if dati else None,
        "letture": len(letture),
        "letture_non_disponibili": len(non_disp),
        # fonte osservabile solo in parte: le ragioni delle letture mancanti, verbatim
        "parziale": c["stato"] in (LETTA, STANTIA) and bool(non_disp),
        "ragioni_letture_mancanti": [r.get("reason") for r in non_disp] if c["stato"] in (LETTA, STANTIA) else [],
        "in_lettura_da_s": p.get("in_lettura_da_s") if p.get("in_lettura") else None,
        "gruppo": _GRUPPO_DI.get(p.get("key"), ALTRE["id"]),
        "descrizione": p.get("descrizione"),
        "valori": valori_letti(p),
    }


def stato_dei_dati(pannelli: Iterable[Mapping], spente: Mapping | None = None) -> dict:
    """Il payload: righe, e guasti e spenti contati a parte."""
    righe = [riga(p, spente) for p in pannelli]
    per_stato = {s: [r["key"] for r in righe if r["stato"] == s] for s in STATI}
    return {
        "righe": righe,
        "fonti": len(righe),
        "per_stato": {s: len(k) for s, k in per_stato.items()},
        # separati: spento non e' guasto. `completo` falso = c'e' ancora qualcuno in lettura,
        # e allora «0 guasti» non e' una misura ma un'assenza di lettura.
        "guasti": {"n": len(per_stato[GUASTA]), "fonti": per_stato[GUASTA],
                   "completo": not per_stato[IN_LETTURA]},
        "spenti": {"n": len(per_stato[SPENTA]), "fonti": per_stato[SPENTA]},
        "stantie": {"n": len(per_stato[STANTIA]), "fonti": per_stato[STANTIA]},
        "in_lettura": {"n": len(per_stato[IN_LETTURA]), "fonti": per_stato[IN_LETTURA]},
        "parole": PAROLE,
        "limite_in_lettura_s": LIMITE_IN_LETTURA_S,
        # i gruppi con almeno una fonte, nell'ordine fisso; l'esito del gruppo lo calcola la
        # vista (TSK-1250 D6) dagli stati delle sue righe
        "gruppi": [{k: g[k] for k in ("id", "titolo", "domanda")}
                   for g in (*GRUPPI, ALTRE) if any(r["gruppo"] == g["id"] for r in righe)],
    }
