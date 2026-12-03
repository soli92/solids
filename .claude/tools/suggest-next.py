#!/usr/bin/env python3
# Shim: backward-compat wrapper -> delegates to tools/runtime/suggest-next.py
# Stesso interprete e nessun secondo avvio: lo script di destinazione gira in questo processo.
import os, runpy, sys
script_dir = os.path.dirname(os.path.abspath(__file__))
factory_root = os.path.dirname(os.path.dirname(script_dir))
target = os.path.join(factory_root, "tools", "runtime", "suggest-next.py")
sys.argv = [target] + sys.argv[1:]
runpy.run_path(target, run_name="__main__")
