#!/usr/bin/env python3
"""Converte una parola in tracciati SVG con un font (anche variabile), con kerning del font.

Strumento di ESPLORAZIONE (F2): l'output non è un master. Il master di F3 si costruisce a mano.

Uso:
  python word2svg.py FONT.ttf "soli" --axes wght=600 [--tracking -20] [--out file.svg] [--path-only]

- --axes: assi variabili, es. "wght=700,wdth=90,opsz=32"
- --tracking: spaziatura aggiuntiva in unità del font (UPM), applicata tra le lettere
- --path-only: stampa JSON {d, width, ascender, descender, upm, xheight, capheight}
  utile per comporre lockup in altri script

Dipendenze: fonttools, uharfbuzz.
"""
import argparse
import json
import sys

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer


def parse_axes(s):
    axes = {}
    if s:
        for part in s.split(","):
            k, v = part.split("=")
            axes[k.strip()] = float(v)
    return axes


def shape(font_path, text, axes):
    blob = hb.Blob.from_file_path(font_path)
    face = hb.Face(blob)
    font = hb.Font(face)
    if axes:
        font.set_variations(axes)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": False})
    return buf.glyph_infos, buf.glyph_positions


def word_path(font_path, text, axes=None, tracking=0.0):
    axes = axes or {}
    tt = TTFont(font_path)
    if "fvar" in tt:
        limits = {a.axisTag: a.defaultValue for a in tt["fvar"].axes}
        limits.update({k: v for k, v in axes.items() if k in limits})
        tt = instancer.instantiateVariableFont(tt, limits)
    glyph_set = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    upm = tt["head"].unitsPerEm
    os2 = tt["OS/2"]
    asc = tt["hhea"].ascent
    desc = tt["hhea"].descent
    infos, positions = shape(font_path, text, axes)

    pen = SVGPathPen(glyph_set)
    x = 0.0
    n = len(infos)
    for i, (info, pos) in enumerate(zip(infos, positions)):
        name = order[info.codepoint]
        # flip Y: SVG ha Y verso il basso; baseline a y = asc
        tpen = TransformPen(pen, (1, 0, 0, -1, x + pos.x_offset, asc - pos.y_offset))
        glyph_set[name].draw(tpen)
        x += pos.x_advance + (tracking if i < n - 1 else 0)
    return {
        "d": pen.getCommands(),
        "width": x,
        "ascender": asc,
        "descender": desc,
        "upm": upm,
        "xheight": getattr(os2, "sxHeight", 0),
        "capheight": getattr(os2, "sCapHeight", 0),
        "baseline": asc,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("font")
    ap.add_argument("text")
    ap.add_argument("--axes", default="")
    ap.add_argument("--tracking", type=float, default=0.0)
    ap.add_argument("--out")
    ap.add_argument("--path-only", action="store_true")
    a = ap.parse_args()
    r = word_path(a.font, a.text, parse_axes(a.axes), a.tracking)
    if a.path_only:
        print(json.dumps(r))
        return
    h = r["ascender"] - r["descender"]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {r["width"]:.0f} {h:.0f}">'
        f'<path d="{r["d"]}" fill="currentColor"/></svg>\n'
    )
    if a.out:
        with open(a.out, "w") as f:
            f.write(svg)
    else:
        sys.stdout.write(svg)


if __name__ == "__main__":
    main()
