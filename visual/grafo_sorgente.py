"""Descrizione della sorgente del grafo, senza dipendenze.

Sta in un modulo a se' perche' la leggono sia `visual.grafo` sia i collettori che
`visual.grafo` a sua volta importa: tenerla in `visual.grafo` chiudeva un ciclo di import.
"""
SORGENTE = "tools/graph/build_graph.py (wiki/, management/kanban/, raw/)"
