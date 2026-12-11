"""Discovery API router.

Every module `visual/api/<name>.py` declares `ROUTES_GET` and/or `ROUTES_POST`: a dictionary
`path -> function(handler)`. A new endpoint is a new file in here; the server is not touched. The
function receives the running `Handler` (`_json`, `_send`, `dashboard`, `path`, `headers`, `rfile`)
and answers by itself.

Modules whose name starts with `_` are not routes. Two modules declaring the same path are an
error at startup, not a silent overwrite.
"""
from __future__ import annotations

import importlib
import pkgutil
from typing import Callable, Dict

ROUTES_GET: Dict[str, Callable] = {}
ROUTES_POST: Dict[str, Callable] = {}


def _discover() -> None:
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        for name, table in (("ROUTES_GET", ROUTES_GET), ("ROUTES_POST", ROUTES_POST)):
            for path, function in getattr(module, name, {}).items():
                if path in table:
                    raise RuntimeError(f"duplicate route {name} {path} in {info.name}")
                table[path] = function


_discover()
