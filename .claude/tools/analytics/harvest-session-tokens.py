#!/usr/bin/env python3
# Shim: backward-compat wrapper -> delegates to tools/analytics/harvest-session-tokens.py
# Stesso interprete e nessun secondo avvio: lo script di destinazione gira in questo processo.
import os, runpy, sys
script_dir = os.path.dirname(os.path.abspath(__file__))
factory_root = os.path.dirname(os.path.dirname(os.path.dirname(script_dir)))
target = os.path.join(factory_root, 'tools', 'analytics', os.path.basename(__file__))
sys.argv = [target] + sys.argv[1:]
runpy.run_path(target, run_name="__main__")
