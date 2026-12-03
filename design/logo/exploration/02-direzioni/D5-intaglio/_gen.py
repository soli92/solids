#!/usr/bin/env python3
"""D5 Intaglio — generatore degli schizzi F2 (esplorazione, NON master).

Parte dai tracciati reali dei caratteri OFL (shaping HarfBuzz con kerning), poi sottrae gli intagli con
operazioni booleane (skia-pathops): l'output è già un unico path per file, senza mask/clipPath.
Il master di F3 si ridisegna comunque a mano (brief §E).

Coordinate di lavoro: unità del font, y verso l'alto, baseline a 0. Tutti i parametri degli intagli sono
espressi in frazioni dell'altezza x (xh) o dell'altezza delle maiuscole (ch), così restano confrontabili
fra caratteri diversi.

Uso: python -I _gen.py  (scrive d5-NN-*.svg nella cartella dello script)
"""
import math
import os
import sys

import pathops
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get(
    "D5_FONTS",
    "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/"
    "2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts",
)
D = pathops.PathOp.DIFFERENCE
U = pathops.PathOp.UNION

_cache = {}


def _inst(font, axes):
    key = (font, tuple(sorted(axes.items())))
    if key not in _cache:
        tt = TTFont(os.path.join(FONTS, font + ".ttf"))
        limits = {a.axisTag: a.defaultValue for a in tt["fvar"].axes}
        limits.update({k: v for k, v in axes.items() if k in limits})
        _cache[key] = instancer.instantiateVariableFont(tt, limits)
    return _cache[key]


def letters(font, text, axes, tracking=0.0):
    """Lista di (char, pathops.Path) già posizionati con kerning, y in su."""
    tt = _inst(font, axes)
    gs, order = tt.getGlyphSet(), tt.getGlyphOrder()
    face = hb.Face(hb.Blob.from_file_path(os.path.join(FONTS, font + ".ttf")))
    f = hb.Font(face)
    f.set_variations(axes)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(f, buf, {"kern": True, "liga": False})
    out, x = [], 0.0
    for i, (info, pos) in enumerate(zip(buf.glyph_infos, buf.glyph_positions)):
        p = pathops.Path()
        gs[order[info.codepoint]].draw(TransformPen(p.getPen(glyphSet=gs), (1, 0, 0, 1, x + pos.x_offset, pos.y_offset)))
        p.simplify()
        out.append((text[i], p))
        x += pos.x_advance + tracking
    os2 = tt["OS/2"]
    return out, os2.sxHeight, os2.sCapHeight


# ---------- primitive di taglio ----------

def poly(pts):
    p = pathops.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    p.close()
    return p


def rect(x0, y0, x1, y1):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def slit(cx, cy, length, width, angle):
    """Rettangolo centrato (cx, cy), lungo `length`, largo `width`, ruotato di `angle` gradi."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    L, W = length / 2, width / 2
    return poly([
        (cx - ux * L - vx * W, cy - uy * L - vy * W),
        (cx + ux * L - vx * W, cy + uy * L - vy * W),
        (cx + ux * L + vx * W, cy + uy * L + vy * W),
        (cx - ux * L + vx * W, cy - uy * L + vy * W),
    ])


def cut(path, *cuts):
    for c in cuts:
        path = pathops.op(path, c, D)
    return path


def merge(paths):
    acc = pathops.Path()
    for p in paths:
        acc = pathops.op(acc, p, U)
    return acc


def bounds(p):
    return p.bounds  # (xmin, ymin, xmax, ymax)


# ---------- output ----------

def to_d(path, sx, tx, ty):
    """Path SVG: scala sx, flip y, traslazione."""
    pen = SVGPathPen(None, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
    path.draw(TransformPen(pen, (sx, 0, 0, -sx, tx, ty)))
    return pen.getCommands()


def write_word(name, path, top, bottom, pad_ratio=0.0):
    """viewBox orizzontale: altezza = da `top` (y in su) a `bottom`, larghezza = bbox del path."""
    xmin, _, xmax, _ = bounds(path)
    h = top - bottom
    pad = h * pad_ratio
    s = 1000.0 / (h + 2 * pad)
    w = (xmax - xmin + 2 * pad) * s
    d = to_d(path, s, (pad - xmin) * s, (top + pad) * s)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} 1000">'
           f'<path fill="currentColor" d="{d}"/></svg>\n')
    open(os.path.join(HERE, name), "w").write(svg)


def write_mark(name, path, fill=0.80, opt_dy=0.0):
    """viewBox quadrato 1000: il lato maggiore del segno occupa `fill` del quadro, centrato."""
    xmin, ymin, xmax, ymax = bounds(path)
    w, h = xmax - xmin, ymax - ymin
    s = 1000.0 * fill / max(w, h)
    tx = (1000 - w * s) / 2 - xmin * s
    ty = (1000 - h * s) / 2 + ymax * s + opt_dy
    d = to_d(path, s, tx, ty)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">'
           f'<path fill="currentColor" d="{d}"/></svg>\n')
    open(os.path.join(HERE, name), "w").write(svg)


def stem(paths_by_char, ch):
    p = paths_by_char[ch]
    x0, y0, x1, y1 = bounds(p)
    return x1 - x0


# ======================================================================
# CONCETTI
# ======================================================================

def full_h(p, y, k, ext=50):
    x0, _, x1, _ = bounds(p)
    return rect(x0 - ext, y - k / 2, x1 + ext, y + k / 2)


SPINE = -28  # gradi: direzione della spina della s (discendente verso destra)
SPINE_LEN = 0.78  # lunghezza del taglio di spina in frazioni della larghezza della s


def c01(small=False):
    """Linea — Inter 900 «soli»: un taglio orizzontale costante attraversa o, l, i; nella s il taglio
    segue la spina (accento) e la divide in due uncini."""
    L, xh, _ = letters("Inter", "soli", {"wght": 900, "opsz": 32}, tracking=10)
    y, k = 0.47 * xh, 0.075 * xh
    out = []
    for ch, p in L:
        if ch == "s":
            x0, y0, x1, y1 = bounds(p)
            p = cut(p, slit((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * SPINE_LEN, k, SPINE))
        else:
            p = cut(p, full_h(p, y, k))
        out.append(p)
    write_word("d5-01-wordmark.svg", merge(out), xh * 1.62, -0.06 * xh)
    s = letters("Inter", "s", {"wght": 900, "opsz": 32})[0][0][1]
    x0, y0, x1, y1 = bounds(s)
    kk = k * (1.8 if small else 1.0)
    s = cut(s, slit((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * SPINE_LEN, kk, SPINE))
    write_mark("d5-01-mark%s.svg" % ("-small" if small else ""), s, 0.78)


def c02(small=False):
    """Tacche — Archivo 900 «soli»: ogni lettera ha una tacca di misura che entra da sinistra alla stessa
    altezza; la tacca della s entra da destra (accento)."""
    L, xh, _ = letters("Archivo", "soli", {"wght": 900, "wdth": 100}, tracking=0)
    y, k, depth = 0.50 * xh, 0.11 * xh, 0.20 * xh
    out = []
    for ch, p in L:
        x0, y0, x1, y1 = bounds(p)
        if ch == "s":
            p = cut(p, rect(x1 - depth, y - k / 2, x1 + 50, y + k / 2))
        else:
            p = cut(p, rect(x0 - 50, y - k / 2, x0 + depth, y + k / 2))
        out.append(p)
    write_word("d5-02-wordmark.svg", merge(out), xh * 1.5, -0.04 * xh)
    s = letters("Archivo", "s", {"wght": 900, "wdth": 100})[0][0][1]
    x0, y0, x1, y1 = bounds(s)
    s = cut(s, rect(x1 - depth, y - k / 2, x1 + 50, y + k / 2))
    write_mark("d5-02-mark.svg", s, 0.78)


def c03(small=False):
    """Ponte — IBM Plex Sans 700 «soli»: intaglio verticale costante al centro di s e o (ponti da
    stencil); la l ha l'unico taglio obliquo (accento) che la separa dalla i."""
    L, xh, _ = letters("IBMPlexSans", "soli", {"wght": 700, "wdth": 100}, tracking=20)
    k = 0.075 * xh
    out = []
    for ch, p in L:
        x0, y0, x1, y1 = bounds(p)
        cx = (x0 + x1) / 2
        if ch in "so":
            p = cut(p, rect(cx - k / 2, y0 - 50, cx + k / 2, y1 + 50))
        elif ch == "l":
            p = cut(p, slit(cx, 0.55 * xh, (x1 - x0) * 3, k, 35))
        out.append(p)
    write_word("d5-03-wordmark.svg", merge(out), xh * 1.5, -0.04 * xh)
    s = letters("IBMPlexSans", "s", {"wght": 700, "wdth": 100})[0][0][1]
    x0, y0, x1, y1 = bounds(s)
    cx = (x0 + x1) / 2
    s = cut(s, rect(cx - k / 2, y0 - 50, cx + k / 2, y1 + 50))
    write_mark("d5-03-mark.svg", s, 0.78)


def c04(small=False):
    """Mezzeria — Archivo 800 largo «SOLI»: un taglio orizzontale a metà altezza attraversa S, O, L;
    la I è tagliata in obliquo (accento) e non si confonde con la L (M6)."""
    ax = {"wght": 800, "wdth": 112}
    L, xh, ch_ = letters("Archivo", "SOLI", ax, tracking=30)
    y, k = 0.5 * ch_, 0.085 * ch_
    out = []
    for c, p in L:
        x0, y0, x1, y1 = bounds(p)
        if c == "I":
            p = cut(p, slit((x0 + x1) / 2, y, (x1 - x0) * 3, k, 40))
        else:
            p = cut(p, full_h(p, y, k))
        out.append(p)
    write_word("d5-04-wordmark.svg", merge(out), ch_ * 1.12, -0.12 * ch_)
    s = letters("Archivo", "S", ax)[0][0][1]
    kk = k * (1.7 if small else 1.0)
    s = cut(s, full_h(s, y, kk))
    write_mark("d5-04-mark%s.svg" % ("-small" if small else ""), s, 0.78)


def c05(small=False):
    """Crasi — DM Sans 900 «Soli»: un solo taglio continuo; nella S scende lungo la spina, alla
    giunzione S|oli piega e prosegue orizzontale in o, l, i. La piega è l'accento."""
    ax = {"wght": 900, "opsz": 40}
    L, xh, ch_ = letters("DMSans", "Soli", ax, tracking=10)
    k = 0.08 * xh * (1.7 if small else 1.0)
    yh = 0.40 * xh
    S = L[0][1]
    x0, y0, x1, y1 = bounds(S)
    ang = math.radians(SPINE)
    length = (x1 - x0) * 1.6
    cx = x1 - math.cos(ang) * length / 2
    cy = yh - math.sin(ang) * length / 2
    diag = slit(cx, cy, length, k, SPINE)
    out = [cut(S, diag, rect(x1 - k / 2, yh - k / 2, x1 + 50, yh + k / 2))]
    for c, p in L[1:]:
        out.append(cut(p, full_h(p, yh, k)))
    if not small:
        write_word("d5-05-wordmark.svg", merge(out), ch_ * 1.1, -0.06 * ch_)
    write_mark("d5-05-mark%s.svg" % ("-small" if small else ""), out[0], 0.78)


def c06(small=False):
    """Bisello — Manrope 800 «soli»: ogni lettera ha un taglio obliquo a 62° costante; la i è tagliata
    con l'angolo opposto (accento)."""
    L, xh, _ = letters("Manrope", "soli", {"wght": 800}, tracking=20)
    k = 0.07 * xh
    out = []
    for ch, p in L:
        x0, y0, x1, y1 = bounds(p)
        a = -62 if ch == "i" else 62
        p = cut(p, slit((x0 + x1) / 2, 0.45 * xh, xh * 1.4, k, a))
        out.append(p)
    write_word("d5-06-wordmark.svg", merge(out), xh * 1.5, -0.06 * xh)
    s = letters("Manrope", "s", {"wght": 800})[0][0][1]
    x0, y0, x1, y1 = bounds(s)
    s = cut(s, slit((x0 + x1) / 2, 0.45 * xh, xh * 1.4, k, 62))
    write_mark("d5-06-mark.svg", s, 0.78)


def c07(small=False):
    """Blocco — costruzione geometrica (non da font): ogni lettera è un blocco pieno, gli intagli
    orizzontali di larghezza costante fanno i contropunzoni; la i è un blocco solo, separato dal suo
    punto da un taglio obliquo (accento) che la distingue dalla l."""
    X = 1000.0
    k = 90.0 * (1.7 if small else 1.0)
    t = 230.0
    asc = 1450.0
    gap = 120.0

    def s_block(x):
        w = 660.0
        b = rect(x, 0, x + w, X)
        a1, a2 = 0.64 * X, 0.36 * X
        return cut(b, rect(x + t, a1 - k / 2, x + w + 50, a1 + k / 2),
                   rect(x - 50, a2 - k / 2, x + w - t, a2 + k / 2)), w

    def o_block(x):
        w = 680.0
        b = rect(x, 0, x + w, X)
        cx = x + w / 2
        return cut(b, rect(cx - k / 2, t, cx + k / 2, X - t)), w

    def l_block(x):
        w = t + 20
        return rect(x, 0, x + w, asc), w

    def i_block(x):
        w = t + 20
        b = rect(x, 0, x + w, asc)
        return cut(b, slit(x + w / 2, X + 100, w * 3, k, 30)), w

    parts, x = [], 0.0
    for f in (s_block, o_block, l_block, i_block):
        p, w = f(x)
        parts.append(p)
        x += w + gap
    if not small:
        write_word("d5-07-wordmark.svg", merge(parts), asc, -0.05 * X)
    s, _ = s_block(0)
    write_mark("d5-07-mark%s.svg" % ("-small" if small else ""), s, 0.72)


def c08(small=False):
    """Zoccolo — Archivo stretto 900 «soli»: un taglio orizzontale basso stacca uno zoccolo comune a tutte
    le lettere (la base su cui la parola appoggia); nella l il taglio è obliquo (accento) e le dà un
    piede che la distingue dalla i."""
    ax = {"wght": 900, "wdth": 80}
    L, xh, _ = letters("Archivo", "soli", ax, tracking=10)
    y, k = 0.20 * xh, 0.075 * xh
    out = []
    for ch, p in L:
        x0, y0, x1, y1 = bounds(p)
        if ch == "l":
            p = cut(p, slit((x0 + x1) / 2, y + 0.06 * xh, (x1 - x0) * 2.4, k, 32))
        else:
            p = cut(p, full_h(p, y, k))
        out.append(p)
    write_word("d5-08-wordmark.svg", merge(out), xh * 1.5, -0.04 * xh)
    s = letters("Archivo", "s", ax)[0][0][1]
    s = cut(s, full_h(s, y, k))
    write_mark("d5-08-mark.svg", s, 0.78)


ALL = [c01, c02, c03, c04, c05, c06, c07, c08]
SMALL = [c01, c04, c05, c07]

if __name__ == "__main__":
    for f in ALL:
        f()
    for f in SMALL:
        f(small=True)
    print("ok")
