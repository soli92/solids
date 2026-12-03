"""Genera gli schizzi D1 «Punto» (F2, esplorazione: NON master).

Uso: venv/bin/python -I _gen.py   (scrive d1-NN-wordmark.svg e d1-NN-mark.svg accanto a questo file)

Ogni concetto parte dai tracciati reali di un font OFL e cambia SOLO il punto della «i»
(e, dove dichiarato, la sua posizione nel monogramma). Le misure dell'accento sono
derivate da misure del font (spessore dell'asta W, altezza x, altezza maiuscole), mai a occhio.
"""
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _lib import (bounds, circle, diff, poly, rect, rot_rect, split_dot,  # noqa: E402
                  to_svg, translate, union, word)


def save(n, kind, svg):
    with open(os.path.join(HERE, f"d1-{n:02d}-{kind}.svg"), "w") as f:
        f.write(svg)


def base(font, text, axes, tracking=0.0):
    L, m = word(font, text, axes, tracking)
    i = L[-1]
    stem, dot = split_dot(i["path"])
    sx0, sy0, sx1, sy1 = bounds(stem)
    W = sx1 - sx0
    rest = union([l["path"] for l in L[:-1]] + [stem])
    return L, m, rest, stem, dot, W, (sx0 + sx1) / 2


def beside(s_path, dot_shape, gap):
    """Monogramma «affiancato»: il punto a destra della s, alla stessa quota che ha sulla i.
    Giro 2: luce orizzontale 0 (il punto parte dal filo destro della s): con la luce asta-punto
    il punto galleggiava staccato dalla lettera."""
    x0, _, x1, _ = bounds(s_path)
    dx0, _, _, _ = bounds(dot_shape)
    return union([s_path, translate(dot_shape, x1 + gap - dx0)])


# ---------------------------------------------------------------------------------------
# 01 — Inter 700: punto quadrato fra forme tonde. Lato = W, asse sull'asta, base invariata.
def c01():
    L, m, rest, stem, dot, W, cx = base("Inter.ttf", "soli", {"wght": 700, "opsz": 32})
    dy0 = bounds(dot)[1]
    gap = dy0 - m["xh"]
    sq = rect(cx - W / 2, dy0, cx + W / 2, dy0 + W)
    save(1, "wordmark", to_svg(union([rest, sq]), comment="D1-01 Inter 700, punto quadrato lato=W"))
    save(1, "mark", to_svg(beside(L[0]["path"], sq, 0), pad=60, square=True,
                           comment="D1-01 mark: s + punto quadrato, distanza = luce asta-punto"))


# 02 — DM Sans 700: punto tondo spostato in avanti di W (lo scarto «curioso», misurato).
#      Giro 2: W/2 sembrava un errore del font; W è uno scarto netto e leggibile come voluto.
def c02():
    L, m, rest, stem, dot, W, cx = base("DMSans.ttf", "soli", {"wght": 700, "opsz": 40})
    x0, y0, x1, y1 = bounds(dot)
    r = W / 2
    cy = m["xh"] + (y0 - m["xh"]) + r
    d = circle(cx + W, cy, r)
    save(2, "wordmark", to_svg(union([rest, d]), comment="D1-02 DM Sans 700, punto tondo fuori asse di W/2"))
    # mark: il punto sta sopra la fine del terminale alto della s, con lo stesso scarto W/2
    s = L[0]["path"]
    sx0, sy0, sx1, sy1 = bounds(s)
    dm = circle(sx1 + W / 2, cy + (sy1 - m["xh"]) - W / 2, r)
    save(2, "mark", to_svg(union([s, dm]), pad=60, square=True,
                           comment="D1-02 mark: s con il punto sporto in avanti sopra il terminale"))


# 03 — IBM Plex 600 «Soli»: punto quadrato con il lato alto sulla linea delle maiuscole.
def c03():
    L, m, rest, stem, dot, W, cx = base("IBMPlexSans.ttf", "Soli", {"wght": 600})
    cap = m["cap"]
    sq = rect(cx - W / 2, cap - W, cx + W / 2, cap)
    save(3, "wordmark", to_svg(union([rest, sq]), comment="D1-03 Plex 600 Soli, punto quadrato allineato all'altezza della S"))
    gap = (cap - W) - m["xh"]
    save(3, "mark", to_svg(beside(L[0]["path"], sq, 0), pad=60, square=True,
                           comment="D1-03 mark: S + quadrato sulla linea delle maiuscole"))


# 04 — Archivo 750 «SOLİ»: la I maiuscola tiene il punto. Punto tondo, diametro = W.
def c04():
    L, m, rest, stem, dot, W, cx = base("Archivo.ttf", "SOLI", {"wght": 750, "wdth": 100}, tracking=20)
    # SOLI non ha punto: split_dot restituisce lo stesso contorno, quindi ricostruisco
    allp = union([l["path"] for l in L])
    I = L[-1]["path"]
    ix0, iy0, ix1, iy1 = bounds(I)
    W = ix1 - ix0
    cx = (ix0 + ix1) / 2
    gap = W * 0.5
    r = W / 2
    d = circle(cx, iy1 + gap + r, r)
    save(4, "wordmark", to_svg(union([allp, d]), comment="D1-04 Archivo 750 SOLİ, I maiuscola con punto tondo"))
    S = L[0]["path"]
    sx0, sy0, sx1, sy1 = bounds(S)
    dm = circle((sx0 + sx1) / 2, sy1 + gap + r, r)
    save(4, "mark", to_svg(union([S, dm]), pad=60, square=True, comment="D1-04 mark: Ṡ, la S porta il punto"))


# 05 — Manrope 800: il terminale alto della «s» diventa il punto della «i» (giro 2).
#      La s si apre con un punto e la parola si chiude con un punto: stessa forma, stessa misura.
#      Taglio verticale del terminale a x=330; punto tondo diametro W, luce = W/2.
def c05():
    L, m, rest, stem, dot, W, cx = base("Manrope.ttf", "soli", {"wght": 800})
    r = W / 2
    x0, y0, x1, y1 = bounds(dot)

    def dotted_s(s_path, dx):
        cut = poly([(dx + 330, 330), (dx + 700, 330), (dx + 700, 800), (dx + 330, 800)])
        return union([diff(s_path, cut), circle(dx + 330 + W / 2 + r, 440, r)])

    s = L[0]["path"]
    sd = dotted_s(s, L[0]["x0"])
    others = union([l["path"] for l in L[1:-1]] + [stem])
    # la s si allarga: sposto il resto della parola della sporgenza del punto
    grow = bounds(sd)[2] - bounds(s)[2]
    d = circle(cx, y0 + r, r)
    wm = union([sd, translate(union([others, d]), grow)])
    save(5, "wordmark", to_svg(wm, comment="D1-05 Manrope 800, terminale della s = punto, punto della i tondo"))
    save(5, "mark", to_svg(dotted_s(s, 0), pad=60, square=True,
                           comment="D1-05 mark: s con il terminale alto staccato in un punto"))


# 06 — IBM Plex 600 «soli»: punto a rombo (quadrato a 45°), diagonale = 1.3 W, asse sull'asta.
#      Giro 2: la rotazione di 12° si leggeva come accento acuto «í» (scartata).
def c06():
    L, m, rest, stem, dot, W, cx = base("IBMPlexSans.ttf", "soli", {"wght": 600})
    x0, y0, x1, y1 = bounds(dot)
    side = 1.3 * W / 2 ** 0.5
    cy = y0 + 1.3 * W / 2
    sq = rot_rect(cx, cy, side, side, 45)
    save(6, "wordmark", to_svg(union([rest, sq]), comment="D1-06 Plex 600, punto a rombo"))
    gap = y0 - m["xh"]
    save(6, "mark", to_svg(beside(L[0]["path"], sq, 0), pad=60, square=True,
                           comment="D1-06 mark: s + rombo"))


# 07 — Inter 800: il punto è grande quanto il contropunzone della «o».
def c07():
    L, m, rest, stem, dot, W, cx = base("Inter.ttf", "soli", {"wght": 800, "opsz": 32})
    o = L[1]["path"]
    cs = sorted(list(o.contours), key=lambda c: (c.bounds[2] - c.bounds[0]))
    counter = cs[0].bounds
    dcount = counter[2] - counter[0]
    r = dcount / 2
    gap = bounds(dot)[1] - m["xh"]
    d = circle(cx, m["xh"] + gap + r, r)
    save(7, "wordmark", to_svg(union([rest, d]), comment="D1-07 Inter 800, punto = contropunzone della o"))
    save(7, "mark", to_svg(beside(L[0]["path"], d, 0), pad=60, square=True,
                           comment="D1-07 mark: s + punto grande"))


if __name__ == "__main__":
    for c in (c01, c02, c03, c04, c05, c06, c07):
        c()
    print("ok")
