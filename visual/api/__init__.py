"""Router API a scoperta.

Ogni modulo `visual/api/<nome>.py` dichiara `ROTTE_GET` e/o `ROTTE_POST`: un dizionario
`percorso -> funzione(handler)`. Un endpoint nuovo e' un file nuovo qui dentro; il server
non si tocca. La funzione riceve l'`Handler` in corso (`_json`, `_send`, `plancia`, `path`,
`headers`, `rfile`) e risponde da se'.

I moduli il cui nome comincia con `_` non sono rotte. Due moduli che dichiarano lo stesso
percorso sono un errore all'avvio, non una sovrascrittura silenziosa.
"""
from __future__ import annotations

import importlib
import pkgutil
from typing import Callable, Dict

ROTTE_GET: Dict[str, Callable] = {}
ROTTE_POST: Dict[str, Callable] = {}


def _scopri() -> None:
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if info.name.startswith("_"):
            continue
        modulo = importlib.import_module(f"{__name__}.{info.name}")
        for nome, tabella in (("ROTTE_GET", ROTTE_GET), ("ROTTE_POST", ROTTE_POST)):
            for percorso, funzione in getattr(modulo, nome, {}).items():
                if percorso in tabella:
                    raise RuntimeError(f"rotta duplicata {nome} {percorso} in {info.name}")
                tabella[percorso] = funzione


_scopri()
