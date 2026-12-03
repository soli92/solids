#!/usr/bin/env python3
"""Genera sheet.html (SVG inline, così currentColor eredita il colore del fondo)."""
import glob, os, re
OUT = os.path.dirname(os.path.abspath(__file__))
TITLES = {}
for line in open(os.path.join(OUT, "_build.py")):
    pass
src = open(os.path.join(OUT, "_build.py")).read()
for m in re.finditer(r'def (c\d\d)\(\):\n\s+"""(.+?)"""', src):
    TITLES[m.group(1)[1:]] = m.group(2)

def inline(path, h):
    s = open(path).read().strip()
    return s.replace("<svg ", f'<svg style="height:{h}px;width:auto;display:block" ', 1)

rows = []
for n in sorted(TITLES):
    wm, mk = f"{OUT}/d2-{n}-wordmark.svg", f"{OUT}/d2-{n}-mark.svg"
    cells = []
    for bg in ("light", "dark"):
        marks = "".join(f'<div class="m">{inline(mk, s)}<span>{s}</span></div>' for s in (240, 48, 32, 16))
        cells.append(f'<div class="panel {bg}"><div class="wm">{inline(wm, 120)}</div>'
                     f'<div class="wm small">{inline(wm, 24)}</div><div class="marks">{marks}</div></div>')
    rows.append(f'<section><h2>d2-{n} — {TITLES[n]}</h2><div class="pair">{"".join(cells)}</div></section>')

html = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>D2 Legatura sheet</title>
<style>
body{{margin:0;padding:24px;font:13px/1.4 -apple-system,Helvetica,sans-serif;background:#f2f2f2;color:#111}}
h1{{font-size:20px;margin:0 0 4px}} h2{{font-size:14px;margin:24px 0 8px}}
.pair{{display:flex;gap:16px}}
.panel{{flex:1;padding:24px;display:flex;flex-direction:column;gap:20px}}
.light{{background:#fff;color:#000}} .dark{{background:#000;color:#fff}}
.marks{{display:flex;align-items:flex-end;gap:24px}}
.m span{{font-size:10px;opacity:.5}}
</style></head><body>
<h1>F2 · D2 — Legatura «li»</h1>
<p>Schizzi di esplorazione, solo nero. Wordmark a 120 e 24 px di altezza; monogramma a 240, 48, 32, 16 px.</p>
{''.join(rows)}
</body></html>"""
open(os.path.join(OUT, "sheet.html"), "w").write(html)
print("ok")
