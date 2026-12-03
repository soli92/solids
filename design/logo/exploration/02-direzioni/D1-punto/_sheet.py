"""Compone sheet.html (SVG inline, così currentColor segue il fondo)."""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TITLES = {}
try:
    for line in open(os.path.join(HERE, "_titles.txt")):
        n, t = line.rstrip("\n").split("\t", 1)
        TITLES[n] = t
except FileNotFoundError:
    pass


def svg(path, h):
    s = open(path).read()
    s = re.sub(r"<!--.*?-->\n?", "", s)
    return s.replace("<svg ", f'<svg style="height:{h}px;width:auto;display:block" ', 1)


rows = []
nums = sorted({re.search(r"d1-(\d+)-", p).group(1) for p in glob.glob(os.path.join(HERE, "d1-*-mark.svg"))})
for n in nums:
    wm = os.path.join(HERE, f"d1-{n}-wordmark.svg")
    mk = os.path.join(HERE, f"d1-{n}-mark.svg")
    cells = []
    for bg in ("light", "dark"):
        cells.append(
            f'<div class="panel {bg}">'
            f'<div class="wm">{svg(wm, 120)}</div>'
            f'<div class="row">{svg(wm, 24)}'
            + "".join(f'<div class="mk">{svg(mk, h)}</div>' for h in (240, 48, 32, 16))
            + "</div></div>"
        )
    rows.append(f'<section><h2>D1-{n} <span>{TITLES.get(n, "")}</span></h2><div class="pair">{"".join(cells)}</div></section>')

html = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<title>D1 Punto — schizzi</title>
<style>
:root{{--ink:#000;--paper:#fff}}
body{{margin:0;padding:24px;font:13px/1.4 system-ui,sans-serif;background:#f2f2f2;color:#000}}
h1{{font-size:20px;margin:0 0 4px}} p.note{{margin:0 0 16px;color:#444}}
section{{margin:0 0 20px}} h2{{font-size:14px;margin:0 0 6px}} h2 span{{font-weight:400;color:#444}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.panel{{padding:20px;display:flex;flex-direction:column;gap:20px}}
.light{{background:#fff;color:#000}} .dark{{background:#000;color:#fff}}
.row{{display:flex;align-items:flex-end;gap:28px}}
.mk svg{{outline:1px dashed rgba(128,128,128,.35)}}
</style></head><body>
<h1>F2 · D1 «Punto» — schizzi (esplorazione, non master)</h1>
<p class="note">Per ogni concetto: wordmark a 120 px e 24 px di altezza (viewBox sui limiti del segno);
monogramma a 240, 48, 32, 16 px (riquadro tratteggiato = viewBox quadrato). Solo nero / solo bianco.</p>
{''.join(rows)}
</body></html>"""
open(os.path.join(HERE, "sheet.html"), "w").write(html)
print(len(nums), "concetti")
