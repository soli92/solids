#!/usr/bin/env python3
"""D2 — Legatura «li»: genera gli schizzi (wordmark + monogramma) in SVG.

Esplorazione F2, non master. Coordinate in unità del font, y verso l'alto, baseline 0.
Uso: python -I _build.py   (richiede fonttools, uharfbuzz, skia-pathops)
"""
import os
import sys

import pathops
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONTS = "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/"
OUT = os.path.dirname(os.path.abspath(__file__))
UNION, DIFF, INTER = pathops.PathOp.UNION, pathops.PathOp.DIFFERENCE, pathops.PathOp.INTERSECTION


class Font:
    def __init__(self, name, wght):
        self.file = FONTS + name + ".ttf"
        tt = TTFont(self.file)
        self.axes = {a.axisTag: a.defaultValue for a in tt["fvar"].axes}
        self.axes["wght"] = wght
        tt = instancer.instantiateVariableFont(tt, self.axes)
        self.gs = tt.getGlyphSet()
        self.order = tt.getGlyphOrder()
        self.cmap = tt.getBestCmap()
        self.upm = tt["head"].unitsPerEm
        self.xh = tt["OS/2"].sxHeight
        self.cap = tt["OS/2"].sCapHeight

    def layout(self, text, tracking=0):
        """[(char, x_origin, advance)] con kerning del font."""
        face = hb.Face(hb.Blob.from_file_path(self.file))
        f = hb.Font(face)
        f.set_variations(self.axes)
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(f, buf, {"kern": True, "liga": False})
        x, out = 0, []
        for ch, info, pos in zip(text, buf.glyph_infos, buf.glyph_positions):
            out.append((ch, x, pos.x_advance))
            x += pos.x_advance + tracking
        return out

    def glyph(self, ch, x=0, y=0):
        rec = DecomposingRecordingPen(self.gs)
        self.gs[self.cmap[ord(ch)]].draw(rec)
        p = pathops.Path()
        rec.replay(TransformPen(p.getPen(), (1, 0, 0, 1, x, y)))
        return p

    def bounds(self, ch):
        bp = BoundsPen(self.gs)
        self.gs[self.cmap[ord(ch)]].draw(bp)
        return bp.bounds


def rect(x0, y0, x1, y1):
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo((x0, y0)); pen.lineTo((x1, y0)); pen.lineTo((x1, y1)); pen.lineTo((x0, y1)); pen.closePath()
    return p


def poly(pts, curves=None):
    """Poligono; curves: dict indice->(c1,c2) per curve cubiche verso pts[i]."""
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo(pts[0])
    for i, pt in enumerate(pts[1:], 1):
        if curves and i in curves:
            pen.curveTo(curves[i][0], curves[i][1], pt)
        else:
            pen.lineTo(pt)
    pen.closePath()
    return p


def union(*ps):
    out = pathops.Path()
    for p in ps:
        out = pathops.op(out, p, UNION)
    return out


def diff(a, *bs):
    for b in bs:
        a = pathops.op(a, b, DIFF)
    return a


def inter(a, b):
    return pathops.op(a, b, INTER)


def bbox(p):
    return p.bounds  # (xmin, ymin, xmax, ymax)


def to_svg(p, fname, square=False, pad=0.0, fill=0.8, vbox=None):
    xmin, ymin, xmax, ymax = vbox or bbox(p)
    w, h = xmax - xmin, ymax - ymin
    if square:
        side = max(w, h) / fill
        ox = xmin - (side - w) / 2
        oy = ymax + (side - h) / 2  # top in y-up
        vw = vh = side
    else:
        padu = pad * h
        ox, oy = xmin - padu, ymax + padu
        vw, vh = w + 2 * padu, h + 2 * padu
    pen = SVGPathPen(None)
    p.draw(TransformPen(pen, (1, 0, 0, -1, -ox, oy)))
    d = pen.getCommands()
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw:.0f} {vh:.0f}">'
           f'<path fill="currentColor" d="{d}"/></svg>\n')
    with open(os.path.join(OUT, fname), "w") as f:
        f.write(svg)


def word(font, text, tracking=0, skip=""):
    """Unisce i glifi della parola tranne quelli in skip; ritorna (path, layout dict per carattere)."""
    lay = font.layout(text, tracking)
    p = pathops.Path()
    pos = {}
    for ch, x, adv in lay:
        pos.setdefault(ch, x)
        if ch not in skip:
            p = union(p, font.glyph(ch, x))
    return p, pos


# ---------------------------------------------------------------- concetti

def stem_bounds(f, ch, x, ytop):
    """Bounds dell'asta (parte del glifo sotto ytop) posizionata a x."""
    return bbox(inter(f.glyph(ch, x), rect(-1e4, -1e3, 1e5, ytop)))


def dot(f, x):
    return inter(f.glyph("i", x), rect(-1e4, f.xh + 10, 1e5, 1e4))


def c01():
    """Inter 700, soli — piede comune squadrato: l e i poggiano su un'unica base."""
    f = Font("Inter", 700)
    def li(lx, ix):
        l0, _, l1, _ = stem_bounds(f, "l", lx, 1e4)
        i0, _, i1, _ = stem_bounds(f, "i", ix, f.xh)
        t = 0.8 * (l1 - l0)
        return union(f.glyph("l", lx), f.glyph("i", ix), rect(l0, 0, i1, t))
    p, pos = word(f, "soli", skip="li")
    to_svg(union(p, li(pos["l"], pos["i"])), "d2-01-wordmark.svg", pad=0.04)
    lay = f.layout("li")
    to_svg(li(lay[0][1], lay[1][1]), "d2-01-mark.svg", square=True)


def c02():
    """Archivo 800, soli — tendine: giunzione sottile alla base, più spessa nel monogramma (taglio ottico)."""
    f = Font("Archivo", 800)
    def li(lx, ix, k):
        l0, _, l1, _ = stem_bounds(f, "l", lx, 1e4)
        i0, _, i1, _ = stem_bounds(f, "i", ix, f.xh)
        return union(f.glyph("l", lx), f.glyph("i", ix), rect(l1 - 1, 0, i0 + 1, k * (l1 - l0)))
    p, pos = word(f, "soli", skip="li")
    to_svg(union(p, li(pos["l"], pos["i"], 0.22)), "d2-02-wordmark.svg", pad=0.04)
    lay = f.layout("li")
    to_svg(li(lay[0][1], lay[1][1], 0.55), "d2-02-mark.svg", square=True)


def c03():
    """IBM Plex Sans 700, SOLI — la base della L diventa la grazia inferiore della I."""
    f = Font("IBMPlexSans", 700)
    def LI(Lx, Ix):
        return union(f.glyph("L", Lx), f.glyph("I", Ix), rect(Lx + 494, 0, Ix + 382, 135))
    p, pos = word(f, "SOLI", skip="LI")
    to_svg(union(p, LI(pos["L"], pos["I"])), "d2-03-wordmark.svg", pad=0.04)
    lay = f.layout("LI")
    to_svg(LI(lay[0][1], lay[1][1]), "d2-03-mark.svg", square=True)


def c04():
    """DM Sans 800, soli — blocco unico con un intaglio: una forma che contiene due lettere."""
    f = Font("DMSans", 800)
    def li(lx):
        l0, _, l1, _ = stem_bounds(f, "l", lx, 1e4)
        sw = l1 - l0
        slit = 0.5 * sw
        ix = l1 + slit - 71  # asta della i (71..211 nel glifo) subito dopo l'intaglio
        block = union(f.glyph("l", lx), rect(l0, 0, ix + 211, f.xh), dot(f, ix))
        return diff(block, rect(l1, 0.24 * f.xh, l1 + slit, f.xh + 5)), ix + 277 - (ix + 211) + (ix + 211)
    p, pos = word(f, "so", skip="")
    lay = f.layout("sol")
    shape, _ = li(lay[2][1])
    to_svg(union(p, shape), "d2-04-wordmark.svg", pad=0.04)
    shape, _ = li(0)
    to_svg(shape, "d2-04-mark.svg", square=True)


def c05():
    """Manrope 800, Soli — squadretta: un rinforzo a V (45°) irrigidisce il giunto fra l e i."""
    f = Font("Manrope", 800)
    def li(lx, ix):
        l1, i0 = lx + 432, ix + 160
        mid, half = (l1 + i0) / 2, (i0 - l1) / 2
        b = 0.2 * f.xh
        return union(f.glyph("l", lx), f.glyph("i", ix),
                     poly([(l1 - 1, 0), (i0 + 1, 0), (i0 + 1, b + half), (mid, b), (l1 - 1, b + half)]))
    p, pos = word(f, "Soli", skip="li")
    to_svg(union(p, li(pos["l"], pos["i"])), "d2-05-wordmark.svg", pad=0.04)
    lay = f.layout("li")
    to_svg(li(lay[0][1], lay[1][1]), "d2-05-mark.svg", square=True)


def c06():
    """Inter 700, Soli — la l scende sotto la linea e regge la i da sotto."""
    f = Font("Inter", 700)
    def li(lx, ix):
        l0, _, l1, _ = stem_bounds(f, "l", lx, 1e4)
        i0, _, i1, _ = stem_bounds(f, "i", ix, f.xh)
        sw = l1 - l0
        g, t = 0.5 * sw, 0.8 * sw
        return union(f.glyph("l", lx), f.glyph("i", ix),
                     rect(l0, -g - t, l1, 0), rect(l0, -g - t, i1, -g))
    p, pos = word(f, "Soli", skip="li")
    to_svg(union(p, li(pos["l"], pos["i"])), "d2-06-wordmark.svg", pad=0.04)
    lay = f.layout("li")
    to_svg(li(lay[0][1], lay[1][1]), "d2-06-mark.svg", square=True)


def c07():
    """IBM Plex Sans 700, soli — la coda della l (già nel carattere) prosegue fino alla i."""
    f = Font("IBMPlexSans", 700)
    def li(lx, ix):
        return union(f.glyph("l", lx), f.glyph("i", ix), rect(lx + 216, 0, ix + 70, 115))
    p, pos = word(f, "soli", skip="li")
    to_svg(union(p, li(pos["l"], pos["i"])), "d2-07-wordmark.svg", pad=0.04)
    lay = f.layout("li")
    to_svg(li(lay[0][1], lay[1][1]), "d2-07-mark.svg", square=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or [n for n in dir() if n.startswith("c0")]:
        globals()[name]()
        print("ok", name)
