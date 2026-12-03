#!/usr/bin/env python3
"""Compone sheet.html con gli SVG inline (così currentColor eredita il colore del fondo).
Wordmark a 120 e 24 px di altezza; monogramma a 240, 48, 32, 16 px; fondo bianco e nero."""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TITLES = {}
tfile = os.path.join(HERE, "_titles.txt")
if os.path.exists(tfile):
    for line in open(tfile):
        if "|" in line:
            k, v = line.split("|", 1)
            TITLES[k.strip()] = v.strip()


def svg(name, h):
    s = open(os.path.join(HERE, name)).read().strip()
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s)
    w = float(vb.group(1)) / float(vb.group(2)) * h
    return s.replace("<svg ", f'<svg width="{w:.1f}" height="{h}" ', 1)


nums = sorted({re.match(r"d5-(\d+)-", os.path.basename(f)).group(1)
               for f in glob.glob(os.path.join(HERE, "d5-*-wordmark.svg"))})
rows = []
for n in nums:
    title = TITLES.get(n, "")
    small = os.path.exists(os.path.join(HERE, f"d5-{n}-mark-small.svg"))
    for theme in ("light", "dark"):
        cells = [f'<div class="lab">{n} {title}<br><span>{theme}</span></div>']
        cells.append(f'<div class="c">{svg(f"d5-{n}-wordmark.svg", 120)}</div>')
        cells.append(f'<div class="c">{svg(f"d5-{n}-wordmark.svg", 24)}</div>')
        for h in (240, 48, 32, 16):
            cells.append(f'<div class="c">{svg(f"d5-{n}-mark.svg", h)}</div>')
        if small:
            cells.append(f'<div class="c sm"><em>small</em>{svg(f"d5-{n}-mark-small.svg", 32)}'
                         f'{svg(f"d5-{n}-mark-small.svg", 16)}</div>')
        rows.append(f'<div class="row {theme}">{"".join(cells)}</div>')

html = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<title>D5 Intaglio — foglio</title>
<style>
body{{margin:0;font:12px/1.3 -apple-system,system-ui,sans-serif;background:#fff;color:#000}}
h1{{font-size:18px;margin:16px}} p{{margin:0 16px 12px}}
.row{{display:flex;align-items:center;gap:28px;padding:16px;border-top:1px solid #ddd}}
.row.dark{{background:#000;color:#fff}}
.lab{{width:120px;flex:none;font-weight:600}} .lab span{{font-weight:400;opacity:.6}}
.c{{flex:none;display:flex;align-items:center;gap:10px}} .sm em{{opacity:.6}}
svg{{display:block}}
</style></head><body>
<h1>D5 — Intaglio · schizzi F2 (esplorazione, non master)</h1>
<p>Per riga: wordmark 120 px · wordmark 24 px · monogramma 240 / 48 / 32 / 16 px · variante small (32, 16 px) se presente. Solo nero / solo bianco.</p>
{''.join(rows)}
</body></html>"""
open(os.path.join(HERE, "sheet.html"), "w").write(html)
print("ok", len(nums))
