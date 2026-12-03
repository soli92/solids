#!/usr/bin/env python3
"""Campionario F2: grafie di «soli» × caratteri candidati × pesi, in tracciati SVG, su una pagina HTML.

Uso: python specimen.py FONTS_DIR OUT.html
Ogni cella mostra la parola a 72 px e a 16 px (controllo l/i/1 e misreading a piccola taglia).
"""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from word2svg import word_path  # noqa: E402

FONTS = [
    ("Inter", "Inter.ttf", "DS heading (default)"),
    ("DM Sans", "DMSans.ttf", "DS, alcuni temi"),
    ("IBM Plex Sans", "IBMPlexSans.ttf", "OFL, grottesco ingegneristico"),
    ("Archivo", "Archivo.ttf", "OFL, grottesco con larghezze"),
    ("Manrope", "Manrope.ttf", "OFL, semi-geometrico"),
    ("Space Grotesk", "SpaceGrotesk.ttf", "OFL, grottesco con dettagli"),
]
WORDS = ["soli", "Soli", "SOLI"]
WEIGHTS = [400, 600, 800]


def svg_inline(r, height_px):
    h = r["ascender"] - r["descender"]
    w = r["width"]
    width_px = height_px * w / h
    return (
        f'<svg viewBox="0 0 {w:.0f} {h:.0f}" width="{width_px:.1f}" height="{height_px}" '
        f'aria-label="soli"><path d="{r["d"]}" fill="currentColor"/></svg>'
    )


def main():
    fonts_dir, out = sys.argv[1], sys.argv[2]
    rows = []
    for name, file, note in FONTS:
        path = os.path.join(fonts_dir, file)
        cells = []
        for word in WORDS:
            for wght in WEIGHTS:
                try:
                    r = word_path(path, word, {"wght": wght})
                except Exception as e:  # peso fuori range
                    cells.append(f"<td class=err>{html.escape(str(e))[:40]}</td>")
                    continue
                cells.append(
                    f'<td><div class=big>{svg_inline(r, 72)}</div>'
                    f'<div class=small>{svg_inline(r, 16)}</div>'
                    f"<div class=lbl>{word} · {wght}</div></td>"
                )
        rows.append(
            f"<tr><th>{html.escape(name)}<br><small>{html.escape(note)}</small></th>{''.join(cells)}</tr>"
        )
    head = "".join(f"<th>{w} · {g}</th>" for w in WORDS for g in WEIGHTS)
    page = f"""<!doctype html><html lang=it><meta charset=utf-8><title>Campionario soli</title>
<style>
body{{font:12px system-ui;margin:16px;background:#fff;color:#111}}
table{{border-collapse:collapse}} td,th{{border:1px solid #ddd;padding:8px;vertical-align:bottom}}
th{{text-align:left;font-weight:600}} small{{font-weight:400;color:#666}}
.big{{height:80px;display:flex;align-items:flex-end}} .small{{margin-top:8px}}
.lbl{{color:#888;margin-top:4px}} .err{{color:#b00}}
</style>
<h1>F2 — campionario delle grafie di «soli»</h1>
<p>Tracciati generati con <code>_tools/word2svg.py</code> (kerning del font, nessuna modifica). Riga piccola = 16 px di altezza.</p>
<table><tr><th>Carattere</th>{head}</tr>{''.join(rows)}</table></html>"""
    with open(out, "w") as f:
        f.write(page)


if __name__ == "__main__":
    main()
