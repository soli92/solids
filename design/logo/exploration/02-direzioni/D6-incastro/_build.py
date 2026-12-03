"""Genera gli schizzi D6 — Incastro. Esplorazione F2, non master.
Monogrammi: coordinate 0..100, y in giu'. Wordmark: coordinate font, y in su."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *

OUT = os.path.dirname(os.path.abspath(__file__))
G = 7.0  # fuga del giunto nel monogramma (>= 1 px a 16 px)


def save(n, mark, word, name):
    write_svg(f"{OUT}/d6-{n:02d}-mark.svg", mark, flip=False, square=True, pad_frac=0.06, title=f"D6-{n:02d} {name} monogramma")
    write_svg(f"{OUT}/d6-{n:02d}-wordmark.svg", word, flip=True, pad_frac=0.10, title=f"D6-{n:02d} {name} wordmark soli")


def stem_of(gl, y0, y1):
    """bounds della parte del glifo fra y0 e y1"""
    return hslice(gl["path"], y0, y1).bounds


# ---------- 01 Tenone (Inter 700) ----------
def c01():
    A = rect(8, 8, 36, 92)                    # S: un pezzo stretto
    B = rect(36 + G, 8, 92, 92)               # oli: il pezzo largo
    T = rect(30, 39, 70, 61)                  # tenone cieco
    mark = union(A, T, diff(B, grow(T, G)))
    L, m = letters("Inter", "soli", {"wght": 700, "opsz": 32}, tracking=10)
    s, o, l, i = L
    xh = m["xh"]; sw = l["b"][2] - l["b"][0]
    th = xh * 0.17; cy = xh * 0.30
    sx = hslice(s["path"], cy - th / 2, cy + th / 2).bounds[2]
    ox = hslice(o["path"], cy - th / 2, cy + th / 2).bounds[0]
    Tw = rect(sx - sw * 0.45, cy - th / 2, ox + sw * 0.6, cy + th / 2)
    rest = union(o["path"], l["path"], i["path"])
    word = union(s["path"], Tw, diff(rest, grow(Tw, sw * 0.16)))
    save(1, mark, word, "Tenone")


# ---------- 02 Coda di rondine (Archivo 800) ----------
def c02():
    base = rect(8, 60, 92, 92)
    tail = poly([(38, 60 + 1), (62, 60 + 1), (68, 26), (32, 26)])  # piu' largo in alto: tiene
    tail = union(tail, rect(38, 60, 62, 64))
    top = diff(rect(8, 8, 92, 60 - G), grow(tail, G))
    mark = union(base, tail, top)
    L, m = letters("Archivo", "soli", {"wght": 800, "wdth": 100}, tracking=0)
    s, o, l, i = L
    xh = m["xh"]
    st = stem_of(i, 0, xh)              # asta della i
    dot = diff(i["path"], rect(-1e5, -1e3, 1e5, xh + 5))
    db = dot.bounds; sw = st[2] - st[0]; cx = (st[0] + st[2]) / 2
    flare = sw * 0.22        # stessa svasatura del monogramma
    new_dot = poly([(cx - sw / 2, db[1]), (cx + sw / 2, db[1]), (cx + sw / 2 + flare, db[3]), (cx - sw / 2 - flare, db[3])])
    word = union(s["path"], o["path"], l["path"], diff(i["path"], dot), new_dot)
    save(2, mark, word, "Coda di rondine")


# ---------- 03 Pettine (IBM Plex Sans 700, SOLI) ----------
def c03():
    bands = [8 + k * 21 for k in range(5)]  # 4 dita
    seam_l, seam_r = 38, 62
    A = union(*[rect(8, bands[k], seam_r if k % 2 == 0 else seam_l, bands[k + 1]) for k in range(4)])
    B = diff(rect(8, 8, 92, 92), grow(A, G))
    mark = union(A, B)
    L, m = letters("IBMPlexSans", "SOLI", {"wght": 700}, tracking=20)
    S, O, Ll, Ii = L
    cap = m["cap"]
    ft = stem_of(Ll, 0, 5)  # piede della L
    foot_h = hslice(Ll["path"], 0, cap * 0.5).bounds
    # spessore del piede: misuro l'asta orizzontale bassa
    fth = 0
    for y in range(0, int(cap * 0.5), 2):
        bb = hslice(Ll["path"], y, y + 2).bounds
        if bb[2] - bb[0] > (foot_h[2] - foot_h[0]) * 0.8:
            fth = y + 2
    ist = stem_of(Ii, cap * 0.3, cap * 0.7)
    F = rect(Ll["b"][0] + 1, 0, Ii["b"][2], fth)       # piede lungo sotto la I
    Ttn = rect(ist[0], 0, ist[2], fth)                # tenone passante della I
    g = (ist[2] - ist[0]) * 0.14
    I2 = union(diff(Ii["path"], grow(F, g)), Ttn)     # la I perde la grazia bassa, passa nel piede
    F2 = diff(union(Ll["path"], F), grow(Ttn, g))
    word = union(S["path"], O["path"], F2, I2)
    save(3, mark, word, "Pettine")


# ---------- 04 Ganci (Manrope 800) ----------
def c04():
    # fuga a «s» ortogonale: due ganci pieni che si tengono
    seam = [(100, 33), (31, 33), (31, 50), (69, 50), (69, 67), (0, 67)]
    pa = pathops.Path(); pa.moveTo(*seam[0])
    for q in seam[1:]:
        pa.lineTo(*q)
    pa.stroke(G, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 10)
    mark = diff(rect(8, 8, 92, 92), pa)
    L, m = letters("Manrope", "soli", {"wght": 800}, tracking=0)
    s, o, l, i = L
    xh = m["xh"]; b = s["b"]; cx = (b[0] + b[2]) / 2; cy = xh / 2
    sw = l["b"][2] - l["b"][0]; a = sw * 0.32; g = sw * 0.16
    cut = pathops.Path()
    cut.moveTo(b[0] - 50, cy + a); cut.lineTo(cx, cy + a); cut.lineTo(cx, cy - a); cut.lineTo(b[2] + 50, cy - a)
    cut.stroke(g, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 10)
    s2 = diff(s["path"], inter(cut, rect(b[0] + sw * 0.9, -1e4, b[2] - sw * 0.9, 1e4)))
    word = union(s2, o["path"], l["path"], i["path"])
    save(4, mark, word, "Ganci")


# ---------- 05 Spina (DM Sans 700) ----------
def c05():
    xs = 42
    A = rect(8, 8, xs - G / 2, 92); B = rect(xs + G / 2, 8, 92, 92)
    C = circle(xs, 50, 17)
    mark = union(diff(union(A, B), grow(C, G)), C)
    L, m = letters("DMSans", "soli", {"wght": 700, "opsz": 40}, tracking=0)
    s, o, l, i = L
    xh = m["xh"]
    st = stem_of(i, 0, xh); sw = st[2] - st[0]; cx = (st[0] + st[2]) / 2
    dot = diff(i["path"], rect(-1e5, -1e3, 1e5, xh + 5)); db = dot.bounds
    r = (db[2] - db[0]) / 2 * 1.0
    dcy = xh + r * 0.55                       # la spina affonda nell'asta
    stem = union(rect(st[0], 0, st[2], dcy), diff(i["path"], dot))
    g = sw * 0.17
    i2 = union(diff(stem, grow(circle(cx, dcy, r), g)), circle(cx, dcy, r))
    word = union(s["path"], o["path"], l["path"], i2)
    save(5, mark, word, "Spina")


# ---------- 06 Tenone tondo S·O (Inter 800, Soli) ----------
def c06():
    # fuga verticale con un solo tenone tondo: il pezzo S «entra» con una testa tonda nel pezzo oli
    xs = 40
    A = rect(8, 8, xs, 92)
    head = union(rect(xs - 2, 50 - 13, xs + 14, 50 + 13), circle(xs + 14, 50, 13))
    Apart = union(A, head)
    B = diff(rect(xs, 8, 92, 92), grow(head, G), rect(xs - 1, 0, xs + G, 100))
    mark = union(Apart, B)
    L, m = letters("Inter", "Soli", {"wght": 800, "opsz": 32}, tracking=0)
    S, o, l, i = L
    xh = m["xh"]; sw = l["b"][2] - l["b"][0]
    # la S entra nella o con una testa tonda alla mezza x-height
    cy = xh * 0.30; hh = xh * 0.11
    sx = hslice(S["path"], cy - hh, cy + hh).bounds[2]
    ox = hslice(o["path"], cy - hh, cy + hh).bounds[0]
    hx = ox + sw * 0.45
    head_w = union(rect(sx - sw * 0.45, cy - hh, hx, cy + hh), circle(hx, cy, hh))
    rest = union(o["path"], l["path"], i["path"])
    word = union(S["path"], head_w, diff(rest, grow(head_w, sw * 0.15)))
    save(6, mark, word, "Tenone tondo")


# ---------- 07 Coda di rondine laterale (Inter 700) ----------
def c07():
    # pezzo S stretto a sinistra; una sola coda orizzontale che si allarga verso destra
    xs = 38
    A = rect(8, 8, xs, 92)
    tail = poly([(xs - 1, 40), (70, 31), (70, 69), (xs - 1, 60)])
    B = diff(rect(xs + G, 8, 92, 92), grow(tail, G))
    mark = union(A, tail, B)
    # wordmark: la cima della l si allarga come la coda (e distingue l da i, M2/M5)
    L, m = letters("Inter", "soli", {"wght": 700, "opsz": 32}, tracking=8)
    s, o, l, i = L
    lb = l["b"]; sw = lb[2] - lb[0]; top = lb[3]; h = top * 0.30
    fl = sw * 0.24
    cap = poly([(lb[0], top - h), (lb[2], top - h), (lb[2] + fl, top), (lb[0] - fl, top)])
    word = union(s["path"], o["path"], l["path"], cap, i["path"])
    save(7, mark, word, "Coda laterale")


for f in (c01, c02, c03, c04, c05, c06, c07):
    f()
print("ok")
