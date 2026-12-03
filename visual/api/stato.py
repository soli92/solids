"""Rotte di lettura della plancia: stato, identita', salute, vista del coordinamento."""
from __future__ import annotations

from visual.collectors.coordinamento import vista_corrente


def _stato(h) -> None:
    h._json(h.plancia.observe())


def _identita(h) -> None:
    h._json(h.plancia.identity())


def _salute(h) -> None:
    h._send(200, b"ok", "text/plain; charset=utf-8")


def _vista_coordinamento(h) -> None:
    # La pagina prodotta dal motore all'ultima misura riuscita, servita cosi' com'e':
    # e' autosufficiente e i suoi numeri sono gli stessi del riquadro. Mai una vista
    # di una misura precedente a uno scostamento L0: `vista_corrente` legge solo
    # l'esito dell'ultima impronta.
    vista = vista_corrente(h.plancia.root)
    if vista is None:
        return h._send(404, "nessuna vista del coordinamento: il riquadro "
                       "dichiara perché".encode(), "text/plain; charset=utf-8")
    h._send(200, vista.read_bytes(), "text/html; charset=utf-8")


ROTTE_GET = {
    "/api/state": _stato,
    "/api/identity": _identita,
    "/healthz": _salute,
    "/coordinamento/vista": _vista_coordinamento,
}
