"""Compone sheet.html con gli SVG inline (currentColor)."""
import glob, os, re
OUT = os.path.dirname(os.path.abspath(__file__))
NAMES = {1: "Tenone", 2: "Coda di rondine", 3: "Pettine", 4: "Ganci", 5: "Spina", 6: "Tenone tondo", 7: "Coda laterale"}
def svg(fn, h):
    s = open(fn).read().strip()
    return s.replace("<svg ", f'<svg style="height:{h}px;width:auto;display:block" ', 1)
rows = []
for n in sorted(NAMES):
    w = f"{OUT}/d6-{n:02d}-wordmark.svg"; m = f"{OUT}/d6-{n:02d}-mark.svg"
    if not os.path.exists(w):
        continue
    cells = []
    for theme in ("light", "dark"):
        cells.append(f'''<div class="panel {theme}">
  <div class="r">{svg(m,240)}<div class="c">{svg(w,120)}{svg(w,24)}</div></div>
  <div class="r small">{svg(m,48)}{svg(m,32)}{svg(m,16)}</div></div>''')
    rows.append(f'<section><h2>D6-{n:02d} · {NAMES[n]}</h2><div class="pair">{"".join(cells)}</div></section>')
html = f'''<!doctype html><html lang="it"><head><meta charset="utf-8"><title>D6 Incastro</title>
<style>
body{{margin:0;font:13px/1.3 system-ui,sans-serif;background:#eee;color:#000}}
h1{{margin:16px 24px 0;font-size:18px}} h2{{margin:0 0 8px;font-size:13px;font-weight:600}}
section{{padding:14px 24px}}
.pair{{display:flex;gap:16px}}
.panel{{padding:20px;flex:1}} .light{{background:#fff;color:#000}} .dark{{background:#000;color:#fff}}
.r{{display:flex;align-items:flex-end;gap:28px}} .c{{display:flex;flex-direction:column;gap:22px}}
.small{{margin-top:18px;align-items:center;gap:20px}}
</style></head><body><h1>D6 — Incastro · esplorazione F2 (solo nero, non master)</h1>
{"".join(rows)}</body></html>'''
open(f"{OUT}/sheet.html", "w").write(html)
print("sheet ok")
