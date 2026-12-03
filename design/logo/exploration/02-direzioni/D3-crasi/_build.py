#!/usr/bin/env python3
"""D3 — Crasi S·oli: genera gli schizzi SVG (wordmark + monogramma) di F2.

Strumento di ESPLORAZIONE: l'output non è un master (brief §E).
Lavora in unità font (y verso l'alto), con operazioni booleane skia-pathops,
e scrive SVG pieni (fill=currentColor) con la y ribaltata.

Uso: python -I _build.py   (dalla venv con fonttools, uharfbuzz, skia-pathops)
"""
import math
import os
import sys

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from pathops import Path, PathOp, op

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get(
    "D3_FONTS",
    "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/"
    "2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/",
)

# ---------------------------------------------------------------- primitive
_cache = {}


def inst(font, axes):
    key = (font, tuple(sorted(axes.items())))
    if key not in _cache:
        path = os.path.join(FONTS, font + ".ttf")
        tt = TTFont(path)
        limits = {a.axisTag: a.defaultValue for a in tt["fvar"].axes}
        limits.update(axes)
        _cache[key] = (instancer.instantiateVariableFont(tt, limits), path)
    return _cache[key]


def U(*paths):
    out = Path()
    for p in paths:
        out = op(out, p, PathOp.UNION)
    return out


def D(a, b):
    return op(a, b, PathOp.DIFFERENCE)


def I(a, b):
    return op(a, b, PathOp.INTERSECTION)


def X(a, b):
    return op(a, b, PathOp.XOR)


def T(p, dx=0, dy=0, sx=1, sy=None):
    out = Path()
    p.draw(TransformPen(out.getPen(), (sx, 0, 0, sx if sy is None else sy, dx, dy)))
    return U(out)


def glyph(font, ch, axes, dx=0, dy=0, s=1.0):
    tt, _ = inst(font, axes)
    gs = tt.getGlyphSet()
    name = tt.getBestCmap()[ord(ch)]
    p = Path()
    gs[name].draw(TransformPen(p.getPen(glyphSet=gs), (s, 0, 0, s, dx, dy)))
    return U(p), gs[name].width * s


def word(font, text, axes, dx=0, tracking=0):
    """Parola con kerning harfbuzz; restituisce (lista di path per lettera, avanzamento)."""
    tt, path = inst(font, axes)
    face = hb.Face(hb.Blob.from_file_path(path))
    f = hb.Font(face)
    f.set_variations(axes)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(f, buf, {"kern": True, "liga": False})
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    x = dx
    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        p = Path()
        gs[order[info.codepoint]].draw(TransformPen(p.getPen(glyphSet=gs), (1, 0, 0, 1, x + pos.x_offset, pos.y_offset)))
        out.append(U(p))
        x += pos.x_advance + tracking
    return out, x - tracking


def rect(x0, y0, x1, y1):
    p = Path()
    p.moveTo(x0, y0)
    p.lineTo(x1, y0)
    p.lineTo(x1, y1)
    p.lineTo(x0, y1)
    p.close()
    return p


K = 0.5522847498


def ellipse(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    p = Path()
    p.moveTo(cx + rx, cy)
    p.cubicTo(cx + rx, cy + K * ry, cx + K * rx, cy + ry, cx, cy + ry)
    p.cubicTo(cx - K * rx, cy + ry, cx - rx, cy + K * ry, cx - rx, cy)
    p.cubicTo(cx - rx, cy - K * ry, cx - K * rx, cy - ry, cx, cy - ry)
    p.cubicTo(cx + K * rx, cy - ry, cx + rx, cy - K * ry, cx + rx, cy)
    p.close()
    return U(p)


def ring(cx, cy, r_out, w):
    return D(ellipse(cx, cy, r_out), ellipse(cx, cy, r_out - w))


def fat(p, g):
    """Contorno allargato di g (margine bianco costante), via stroke con giunti tondi."""
    from pathops import LineCap, LineJoin
    q = T(p)
    q.stroke(2 * g, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4)
    q.convertConicsToQuads()
    return U(p, q)


def bounds(p):
    return p.bounds  # xMin, yMin, xMax, yMax


# ---------------------------------------------------------------- output
def svg(p, square=False, margin=0.0, title=""):
    x0, y0, x1, y1 = bounds(p)
    w, h = x1 - x0, y1 - y0
    if square:
        side = max(w, h) * (1 + 2 * margin)
        vx = x0 + w / 2 - side / 2
        vy = -(y0 + h / 2) - side / 2
        vb = f"{vx:.1f} {vy:.1f} {side:.1f} {side:.1f}"
    else:
        m = h * margin
        vb = f"{x0 - m:.1f} {-y1 - m:.1f} {w + 2 * m:.1f} {h + 2 * m:.1f}"
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    p.draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
    t = f"<title>{title}</title>" if title else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{t}'
        f'<path fill="currentColor" d="{pen.getCommands()}"/></svg>\n'
    )


# ---------------------------------------------------------------- concetti
CONCEPTS = {}


def concept(n):
    def deco(fn):
        CONCEPTS[n] = fn
        return fn
    return deco


@concept("01")
def c01():
    """Due pesi — Inter: S/s 900 (nome), oli 400 (cognome), passaggio stretto."""
    s, sw = glyph("Inter", "s", {"wght": 900, "opsz": 32})
    oli, _ = word("Inter", "oli", {"wght": 430, "opsz": 32}, dx=sw - 40)
    wm = U(s, *oli)
    # monogramma: S pesante che entra nella O leggera, la O resta aperta dove la S la attraversa
    S, Sw = glyph("Inter", "S", {"wght": 900, "opsz": 32})
    O, Ow = glyph("Inter", "O", {"wght": 380, "opsz": 32}, dx=Sw * 0.52)
    # la S taglia la O con un margine bianco (spazio di respiro) e la O si chiude dietro
    gap = 70
    Sx0, _, Sx1, _ = bounds(S)
    # della O resta solo la parte a destra della spina della S (niente frammenti nei vuoti della S)
    keep = rect(Sx0 + (Sx1 - Sx0) * 0.86, -1000, 10000, 3000)
    mk = U(S, I(D(O, fat(S, gap)), keep))
    return wm, mk


@concept("02")
def c02():
    """Linea d'unione — DM Sans 700: il braccio alto della s corre dritto sull'altezza x e diventa la spalla della o."""
    ax = {"wght": 700, "opsz": 40}
    letters, adv = word("DMSans", "soli", ax)
    s, o, l, i = letters
    sx0, sy0, sx1, sy1 = bounds(s)
    ox0, oy0, ox1, oy1 = bounds(o)
    ocx, ocy = (ox0 + ox1) / 2, (oy0 + oy1) / 2
    t = 92  # spessore del tratto orizzontale (≈ braccio alto della s a 700)
    # tratto d'unione: dal centro della s fino all'asse della o, appoggiato sull'altezza x
    scx = (sx0 + sx1) / 2
    bar = rect(scx - 70, oy1 - t, ocx, oy1)
    # il controforma della o resta intatto
    counter = ellipse(ocx, ocy, (ox1 - ox0) / 2 - 104, (oy1 - oy0) / 2 - 92)
    # il terminale originale della s si toglie sotto il tratto: resta un solo braccio
    s2 = D(s, rect(scx + 10, ocy + 95, sx1 + 5, oy1 - t))
    joined = D(U(s2, o, bar), counter)
    wm = U(joined, l, i)
    return wm, joined


@concept("03")
def c03():
    """Giunto piatto — Archivo 800: s e o tagliate sulla stessa verticale e accostate."""
    ax = {"wght": 800, "wdth": 100}
    letters, adv = word("Archivo", "soli", ax)
    s, o, l, i = letters
    sx0, sy0, sx1, sy1 = bounds(s)
    ox0, oy0, ox1, oy1 = bounds(o)
    cut_s = 34  # rifilo destro della s
    cut_o = 34  # rifilo sinistro della o
    s2 = D(s, rect(sx1 - cut_s, -100, sx1 + 10, 900))
    o2 = D(o, rect(ox0 - 10, -100, ox0 + cut_o, 900))
    joint = sx1 - cut_s
    dx = joint - (ox0 + cut_o)
    o2 = T(o2, dx=dx)
    l2, i2 = T(l, dx=dx), T(i, dx=dx)
    wm = U(s2, o2, l2, i2)
    # monogramma: S e O maiuscole, stesso giunto
    S, Sw = glyph("Archivo", "S", ax)
    O, Ow = glyph("Archivo", "O", ax)
    Sx0, _, Sx1, _ = bounds(S)
    Ox0, _, Ox1, _ = bounds(O)
    cs, co = 48, 48
    S2 = D(S, rect(Sx1 - cs, -100, Sx1 + 10, 900))
    O2 = D(O, rect(Ox0 - 10, -100, Ox0 + co, 900))
    O2 = T(O2, dx=(Sx1 - cs) - (Ox0 + co))
    mk = U(S2, O2)
    return wm, mk


@concept("04")
def c04():
    """Parte comune — Manrope 700: s e o si sovrappongono, la parte comune è vuota."""
    ax = {"wght": 700}
    letters, adv = word("Manrope", "soli", ax)
    s, o, l, i = letters
    sx0, _, sx1, _ = bounds(s)
    ox0, _, ox1, _ = bounds(o)
    ov = 150  # sovrapposizione (unità su 2000 UPM)
    dx = -(ox0 - sx1) - ov
    o2, l2, i2 = (T(p, dx=dx) for p in (o, l, i))
    so = X(s, o2)
    wm = U(so, l2, i2)
    S, Sw = glyph("Manrope", "S", ax)
    O, Ow = glyph("Manrope", "O", ax)
    Sx0, _, Sx1, _ = bounds(S)
    Ox0, _, Ox1, _ = bounds(O)
    O2 = T(O, dx=Sx1 - Ox0 - 260)
    mk = X(S, O2)
    return wm, mk


# --- 05: costruzione geometrica propria (nessun font): la s è una o tagliata a metà e spostata
XH, W = 500.0, 104.0


def half(cx, cy, r_out, w, side, k=1.0):
    """Metà di un anello (k = rapporto larghezza/altezza, ellittico se k > 1)."""
    rx, ry = r_out * k, r_out
    rg = D(ellipse(cx, cy, rx, ry), ellipse(cx, cy, rx - w * 1.04, ry - w))
    if side == "L":
        return I(rg, rect(cx - rx - 1, cy - ry - 1, cx, cy + ry + 1))
    return I(rg, rect(cx, cy - ry - 1, cx + rx + 1, cy + ry + 1))


def geo_s(x0, h=XH, w=W, k=1.45):
    rc = (h - w) / 4.0
    ro = rc + w / 2
    rx = ro * k
    cx = x0 + rx
    top = half(cx, h - w / 2 - rc, ro, w, "L", k)
    bot = half(cx, w / 2 + rc, ro, w, "R", k)
    t1 = rect(cx, h - w, cx + rx * 0.82, h)
    t2 = rect(cx - rx * 0.82, 0, cx, w)
    return U(top, bot, t1, t2), 2 * rx


@concept("05")
def c05():
    """O spostata — costruzione propria: la s è fatta delle due metà di una o."""
    gap = 62
    s, sw = geo_s(0)
    r = XH / 2
    ox = sw + gap + r
    o = ring(ox, r, r, W)
    lx = ox + r + gap
    l = rect(lx, 0, lx + W, 720)
    ix = lx + W + gap
    i = U(rect(ix, 0, ix + W, XH), rect(ix, XH + 72, ix + W, XH + 72 + W))
    wm = U(s, o, l, i)
    # monogramma: una O tagliata in verticale, metà destra abbassata di mezzo diametro
    R, w = 300.0, 124.0
    sh = R  # spostamento
    left = half(0, sh, R, w, "L")
    right = half(0, 0, R, w, "R")
    mk = U(left, right)
    return wm, mk


@concept("06")
def c06():
    """SO in legatura — IBM Plex Sans 700, grafia SOLI: la S presta la curva bassa alla O."""
    ax = {"wght": 700, "wdth": 100}
    letters, adv = word("IBMPlexSans", "SOLI", ax)
    S, O, L, Ii = letters
    Sx0, Sy0, Sx1, Sy1 = bounds(S)
    Ox0, Oy0, Ox1, Oy1 = bounds(O)
    ov = 150
    dx = -(Ox0 - Sx1) - ov
    O2, L2, I2 = (T(p, dx=dx) for p in (O, L, Ii))
    Ox0, Oy0, Ox1, Oy1 = bounds(O2)
    # la S si ferma dove incontra l'esterno della O: niente doppio tratto
    ocx, ocy = (Ox0 + Ox1) / 2, (Oy0 + Oy1) / 2
    O_out = ellipse(ocx, ocy, (Ox1 - Ox0) / 2, (Oy1 - Oy0) / 2)
    S2 = D(S, O_out)
    SO = U(S2, O2)
    wm = U(SO, L2, I2)
    return wm, SO


@concept("07")
def c07():
    """La S apre — Inter 800, grafia Soli: la o entra sotto il braccio alto della S."""
    ax = {"wght": 800, "opsz": 32}
    S, Sw = glyph("Inter", "S", ax)
    oli, adv = word("Inter", "oli", ax, dx=0)
    o = oli[0]
    Sx0, Sy0, Sx1, Sy1 = bounds(S)
    ox0, oy0, ox1, oy1 = bounds(o)
    # sotto il braccio alto della S c'è un vuoto: la o ci entra fino a toccare la spina
    dx = Sx1 - ox0 - 330
    oli2 = [T(p, dx=dx) for p in oli]
    o2 = oli2[0]
    # respiro bianco costante fra S e o
    gap = 64
    o_fat = fat(o2, gap)
    S2 = D(S, o_fat)
    wm = U(S2, *oli2)
    mk = U(S2, o2)
    return wm, mk


def main():
    only = sys.argv[1:]
    for n, fn in sorted(CONCEPTS.items()):
        if only and n not in only:
            continue
        wm, mk = fn()
        name = (fn.__doc__ or "").split("—")[0].strip()
        with open(os.path.join(HERE, f"d3-{n}-wordmark.svg"), "w") as f:
            f.write(svg(wm, title=f"D3-{n} {name} — wordmark (schizzo F2)"))
        with open(os.path.join(HERE, f"d3-{n}-mark.svg"), "w") as f:
            f.write(svg(mk, square=True, margin=0.06, title=f"D3-{n} {name} — monogramma (schizzo F2)"))
        print(n, name)


if __name__ == "__main__":
    main()
