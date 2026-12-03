#!/usr/bin/env python3
"""Compone sheet.html con gli schizzi D3 (SVG inline, così currentColor segue il fondo)."""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

NAMES = {}
rows = []
for wm in sorted(glob.glob(os.path.join(HERE, "d3-*-wordmark.svg"))):
    n = os.path.basename(wm).split("-")[1]
    mk = wm.replace("-wordmark.svg", "-mark.svg")
    w = open(wm).read().strip()
    m = open(mk).read().strip()
    title = re.search(r"<title>D3-\d+ (.*?) —", w).group(1)

    def sized(s, style):
        return s.replace("<svg ", f'<svg style="{style}" ', 1)

    def cell(theme):
        return f"""
      <div class="panel {theme}">
        <div class="wm">{sized(w, 'height:120px;width:auto')}</div>
        <div class="wm small">{sized(w, 'height:24px;width:auto')}</div>
        <div class="marks">
          {sized(m, 'width:240px;height:240px')}
          {sized(m, 'width:48px;height:48px')}
          {sized(m, 'width:32px;height:32px')}
          {sized(m, 'width:16px;height:16px')}
        </div>
      </div>"""

    rows.append(f"""
  <section>
    <h2>D3-{n} · {title}</h2>
    <div class="pair">{cell('light')}{cell('dark')}</div>
  </section>""")

html = f"""<!doctype html>
<html lang="it"><head><meta charset="utf-8">
<title>D3 Crasi schizzi</title>
<style>
  body {{ margin: 0; padding: 24px; background: #f2f2f2; color: #111;
         font: 14px/1.4 -apple-system, system-ui, sans-serif; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  p.sub {{ margin: 0 0 20px; color: #555; }}
  section {{ margin-bottom: 28px; }}
  h2 {{ font-size: 15px; margin: 0 0 8px; }}
  .pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  .panel {{ padding: 24px; display: flex; flex-direction: column; gap: 20px; }}
  .light {{ background: #fff; color: #000; }}
  .dark {{ background: #000; color: #fff; }}
  .marks {{ display: flex; align-items: flex-end; gap: 28px; }}
  svg {{ display: block; }}
</style></head><body>
<h1>F2 · D3 — Crasi S·oli · schizzi (solo nero)</h1>
<p class="sub">Wordmark a 120 e 24 px di altezza; monogramma a 240, 48, 32, 16 px. Esplorazione, non master.</p>
{''.join(rows)}
</body></html>
"""
open(os.path.join(HERE, "sheet.html"), "w").write(html)
print("sheet.html", len(rows), "concetti")
