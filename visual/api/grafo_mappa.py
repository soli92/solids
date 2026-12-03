"""Mappa dell'intero corpus della wiki, ricerca e liste di citazioni, tutte senza tetto.

Il compartimento SEGUE la capability `grafo_conoscenza`. A capability spenta le rotte rispondono
200 con `stato: "spento"` e la ragione: «spento» e' una scelta, non un guasto, e non e' un 404.
Una fonte illeggibile e' un'altra cosa: `stato: "non osservabile"` con la ragione, mai un grafo vuoto.

Parametri di paginazione (`da`, `limite`): assenti = tutto. Quando una pagina e' richiesta, `totale`
e `troncato` restano espliciti nella risposta.
"""
from __future__ import annotations

from visual.plancia import GRAFO_CAPABILITY

RAGIONE_SPENTO = f"{GRAFO_CAPABILITY}.enabled: false"


def _intero(q: dict, chiave: str, difetto):
    grezzo = q.get(chiave, "")
    if grezzo == "":
        return difetto
    if not grezzo.isdigit():
        raise ValueError(f"`{chiave}` deve essere un intero non negativo")
    return int(grezzo)


def _servi(h, produci) -> None:
    if not h.plancia.grafo_acceso():
        return h._json({"stato": "spento", "spento": True, "osservabile": None,
                        "ragione": RAGIONE_SPENTO})
    from visual.server import query_di   # import tardivo: server importa questo pacchetto
    q = query_di(h.path)
    try:
        risposta = produci(h.plancia.grafo, q, q.get("aggiorna") == "1")
    except ValueError as errore:
        return h._json({"errore": str(errore)}, 400)
    risposta["stato"] = "ok" if risposta.get("osservabile") else "non osservabile"
    risposta["spento"] = False
    h._json(risposta, 404 if risposta.get("nodo_trovato") is False else 200)


def _mappa(h) -> None:
    _servi(h, lambda g, q, forza: g.mappa(forza))


def _ricerca(h) -> None:
    _servi(h, lambda g, q, forza: g.cerca(q.get("q", ""), forza, _intero(q, "da", 0),
                                          _intero(q, "limite", None)))


def _citazioni(h) -> None:
    def produci(g, q, forza):
        if not q.get("id"):
            raise ValueError("parametro `id` mancante")
        return g.citazioni(q["id"], forza, _intero(q, "da", 0), _intero(q, "limite", None))
    _servi(h, produci)


ROTTE_GET = {"/api/grafo/mappa": _mappa, "/api/grafo/ricerca": _ricerca,
             "/api/grafo/citazioni": _citazioni}
