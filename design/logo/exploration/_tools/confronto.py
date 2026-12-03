#!/usr/bin/env python3
"""Foglio comparativo F2/G2: tutti i concetti di tutte le direzioni, stesse taglie, stesso ordine.

Uso: python confronto.py DIREZIONI_DIR OUT.html
Per ogni concetto: wordmark a 48 e 20 px di altezza; monogramma a 96, 32, 16 px; la variante small (se esiste)
a 16 px. Fondo bianco, nero puro.
"""
import glob
import os
import re
import sys


def inline(path, height):
    svg = open(path).read()
    svg = re.sub(r"<\?xml[^>]*>", "", svg)
    m = re.search(r'viewBox="([\d.\s-]+)"', svg)
    w = h = 1.0
    if m:
        _, _, w, h = [float(x) for x in m.group(1).split()]
    width = height * w / h
    return re.sub(r"<svg\b", f'<svg width="{width:.1f}" height="{height}"', svg, count=1)


def main():
    root, out = sys.argv[1], sys.argv[2]
    rows = []
    for d in sorted(glob.glob(os.path.join(root, "D*"))):
        dname = os.path.basename(d)
        for wm in sorted(glob.glob(os.path.join(d, "*-wordmark.svg"))):
            cid = os.path.basename(wm).replace("-wordmark.svg", "")
            mark = wm.replace("-wordmark.svg", "-mark.svg")
            small = wm.replace("-wordmark.svg", "-mark-small.svg")
            cells = [f"<td class=id>{cid.upper()}</td>",
                     f"<td>{inline(wm, 48)}</td>", f"<td>{inline(wm, 20)}</td>"]
            for s in (96, 32, 16):
                cells.append(f"<td>{inline(mark, s) if os.path.exists(mark) else '—'}</td>")
            cells.append(f"<td>{inline(small, 16) if os.path.exists(small) else ''}</td>")
            rows.append(f"<tr class={dname[:2]}>{''.join(cells)}</tr>")
    page = f"""<!doctype html><html lang=it><meta charset=utf-8><title>Confronto F2</title>
<style>
body{{font:12px system-ui;margin:16px;background:#fff;color:#000}}
table{{border-collapse:collapse}} td{{border-bottom:1px solid #e5e5e5;padding:10px 14px;vertical-align:middle}}
td.id{{font-weight:600;color:#555;white-space:nowrap}}
th{{text-align:left;color:#777;font-weight:500;padding:6px 14px}}
tr.D2 td, tr.D4 td, tr.D6 td{{background:#fafafa}}
</style>
<h1>F2 — confronto delle {len(rows)} bozze (solo nero)</h1>
<p>Stesse taglie per tutti. Esplorazione, non master. Righe alternate per direzione.</p>
<table><tr><th>ID</th><th>wordmark 48</th><th>wordmark 20</th><th>mark 96</th><th>mark 32</th><th>mark 16</th><th>small 16</th></tr>
{''.join(rows)}</table></html>"""
    open(out, "w").write(page)
    print(len(rows), "concetti")


if __name__ == "__main__":
    main()
