"""Description of the graph source, with no dependencies.

It lives in its own module because both `visual.graph` and the collectors that
`visual.graph` itself imports read it: keeping it in `visual.graph` closed an import cycle.
"""
SOURCE = "tools/graph/build_graph.py (wiki/, management/kanban/, raw/)"
