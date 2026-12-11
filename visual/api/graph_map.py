"""Map of the whole wiki corpus, search and citation lists, all without a ceiling.

The compartment FOLLOWS the `grafo_conoscenza` capability. With the capability off the routes answer
200 with `status: "spento"` and the reason: "off" is a choice, not a fault, and not a 404.
An unreadable source is something else: `status: "non osservabile"` with the reason, never an empty graph.

Pagination parameters (`offset`, `limit`): absent = everything. When a page is requested, `total`
and `truncated` stay explicit in the answer.
"""
from __future__ import annotations

from visual.dashboard import GRAPH_CAPABILITY

OFF_REASON = f"{GRAPH_CAPABILITY}.enabled: false"


def _integer(q: dict, key: str, default):
    raw = q.get(key, "")
    if raw == "":
        return default
    if not raw.isdigit():
        raise ValueError(f"`{key}` deve essere un intero non negativo")
    return int(raw)


def _serve(h, produce) -> None:
    if not h.dashboard.graph_enabled():
        return h._json({"status": "spento", "disabled": True, "observable": None,
                        "reason": OFF_REASON})
    from visual.server import query_params   # late import: server imports this package
    q = query_params(h.path)
    try:
        answer = produce(h.dashboard.graph, q, q.get("refresh") == "1")
    except ValueError as error:
        return h._json({"error": str(error)}, 400)
    answer["status"] = "ok" if answer.get("observable") else "non osservabile"
    answer["disabled"] = False
    h._json(answer, 404 if answer.get("node_found") is False else 200)


def _map(h) -> None:
    _serve(h, lambda g, q, force: g.map(force))


def _search(h) -> None:
    _serve(h, lambda g, q, force: g.search(q.get("q", ""), force, _integer(q, "offset", 0),
                                           _integer(q, "limit", None)))


def _citations(h) -> None:
    def produce(g, q, force):
        if not q.get("id"):
            raise ValueError("parametro `id` mancante")
        return g.citations(q["id"], force, _integer(q, "offset", 0), _integer(q, "limit", None))
    _serve(h, produce)


ROUTES_GET = {"/api/grafo/mappa": _map, "/api/grafo/ricerca": _search,
              "/api/grafo/citazioni": _citations}
