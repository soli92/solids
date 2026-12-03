#!/usr/bin/env python3
"""D4 — Modulo. Generatore degli schizzi F2 (ESPLORAZIONE, non master).

Ogni lettera e' una linea d'asse (polilinea ortogonale) con un raggio per vertice,
spessa `t` con terminali tagliati (butt). Lo spessore viene convertito in contorni
pieni (offset analitico: segmenti paralleli + archi concentrici), quindi l'SVG
contiene SOLO forme piene, nessuno stroke. I pezzi di una stessa lettera possono
sovrapporsi: tutti i contorni esterni hanno lo stesso verso e i fori il verso
opposto, quindi con fill-rule nonzero la sovrapposizione e' un'unione.

Uso: python -I _gen.py   (scrive d4-NN-wordmark.svg, d4-NN-mark.svg e sheet.html)
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EPS = 1e-6


# ---------------------------------------------------------------- geometria
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def mul(a, k): return (a[0] * k, a[1] * k)
def unit(v):
    L = math.hypot(*v)
    return (v[0] / L, v[1] / L)
def nrm(d): return (-d[1], d[0])          # in y-giu': lato destro della marcia
def cross(a, b): return a[0] * b[1] - a[1] * b[0]
def dot(a, b): return a[0] * b[0] + a[1] * b[1]


def line_x(p1, d1, p2, d2):
    den = cross(d1, d2)
    if abs(den) < EPS:
        return p1
    t = cross(sub(p2, p1), d2) / den
    return add(p1, mul(d1, t))


def corner(V, din, dout, r, h, s):
    """Elemento del lato s (+1 destra, -1 sinistra) all'angolo V."""
    cr = cross(din, dout)
    if abs(cr) < EPS:
        return [('P', add(V, mul(nrm(din), s * h)))]
    theta = math.acos(max(-1, min(1, dot(din, dout))))
    inner = (s > 0) == (cr > 0)
    re = r - h if inner else r + h
    if r > EPS and re > EPS:
        dist = r * math.tan(theta / 2)
        T1, T2 = sub(V, mul(din, dist)), add(V, mul(dout, dist))
        A = add(T1, mul(nrm(din), s * h))
        B = add(T2, mul(nrm(dout), s * h))
        return [('A', A, B, re, 1 if cr > 0 else 0)]
    P = line_x(add(V, mul(nrm(din), s * h)), din, add(V, mul(nrm(dout), s * h)), dout)
    return [('P', P)]


def side(pts, radii, h, s, closed):
    n = len(pts)
    items = []
    if closed:
        for k in range(n):
            din = unit(sub(pts[k], pts[k - 1]))
            dout = unit(sub(pts[(k + 1) % n], pts[k]))
            items += corner(pts[k], din, dout, radii[k], h, s)
        return items
    d0 = unit(sub(pts[1], pts[0]))
    items.append(('P', add(pts[0], mul(nrm(d0), s * h))))
    for k in range(1, n - 1):
        din = unit(sub(pts[k], pts[k - 1]))
        dout = unit(sub(pts[k + 1], pts[k]))
        items += corner(pts[k], din, dout, radii[k], h, s)
    dl = unit(sub(pts[-1], pts[-2]))
    items.append(('P', add(pts[-1], mul(nrm(dl), s * h))))
    return items


def reverse(items):
    out = []
    for it in reversed(items):
        if it[0] == 'P':
            out.append(it)
        else:
            out.append(('A', it[2], it[1], it[3], 1 - it[4]))
    return out


def sample(items):
    pts = []
    for it in items:
        if it[0] == 'P':
            pts.append(it[1])
        else:
            pts.append(it[1]); pts.append(it[2])
            # punto medio approssimato per l'area (sufficiente per il segno)
    return pts


def area(items):
    # area con archi: poligono + segmento circolare
    pts = sample(items)
    a = 0
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    a /= 2
    for it in items:
        if it[0] == 'A':
            A, B, r = it[1], it[2], it[3]
            c = math.hypot(*sub(B, A))
            ang = 2 * math.asin(min(1, c / (2 * r)))
            seg = r * r / 2 * (ang - math.sin(ang))
            a += seg if it[4] == 1 else -seg
    return a


def stroke(pts, radii, t, closed=False):
    """Ritorna contorni (liste di elementi). radii: un valore per vertice."""
    h = t / 2
    if closed:
        c1 = side(pts, radii, h, +1, True)
        c2 = side(pts, radii, h, -1, True)
        a1, a2 = area(c1), area(c2)
        outer, inner = (c1, c2) if abs(a1) > abs(a2) else (c2, c1)
        if area(outer) < 0: outer = reverse(outer)
        if area(inner) > 0: inner = reverse(inner)
        return [outer, inner]
    c = side(pts, radii, h, +1, False) + reverse(side(pts, radii, h, -1, False))
    if area(c) < 0:
        c = reverse(c)
    return [c]


def rect(x0, y0, x1, y1):
    return [[('P', (x0, y0)), ('P', (x1, y0)), ('P', (x1, y1)), ('P', (x0, y1))]]


def f(v): return ('%.2f' % v).rstrip('0').rstrip('.')


def to_d(contours, dx=0.0, dy=0.0):
    out = []
    for c in contours:
        first = True
        for it in c:
            if it[0] == 'P':
                p = it[1]
                out.append(('M' if first else 'L') + f(p[0] + dx) + ' ' + f(p[1] + dy))
            else:
                A, B = it[1], it[2]
                out.append(('M' if first else 'L') + f(A[0] + dx) + ' ' + f(A[1] + dy))
                out.append('A%s %s 0 0 %d %s %s' % (f(it[3]), f(it[3]), it[4], f(B[0] + dx), f(B[1] + dy)))
            first = False
        out.append('Z')
    return ''.join(out)


def bbox(contours):
    xs, ys = [], []
    for c in contours:
        for it in c:
            for p in ([it[1]] if it[0] == 'P' else [it[1], it[2]]):
                xs.append(p[0]); ys.append(p[1])
    return min(xs), min(ys), max(xs), max(ys)


def shift(contours, dx, dy=0):
    out = []
    for c in contours:
        cc = []
        for it in c:
            if it[0] == 'P':
                cc.append(('P', (it[1][0] + dx, it[1][1] + dy)))
            else:
                cc.append(('A', (it[1][0] + dx, it[1][1] + dy), (it[2][0] + dx, it[2][1] + dy), it[3], it[4]))
        out.append(cc)
    return out


# ---------------------------------------------------------------- lettere
# baseline y=0, y verso il basso (altezza x a y=-h). Ritornano (contorni, larghezza).
def disk(cx, cy, r):
    return [[('A', (cx - r, cy), (cx + r, cy), r, 1), ('A', (cx + r, cy), (cx - r, cy), r, 1)]]


def g_s(h, w, t, r, ov=0.0, tail=0.0, mid=0.5, caps=(False, False)):
    """s a polilinea: 4 angoli [c1 alto-sx, c2 medio-sx, c3 medio-dx, c4 basso-dx].
    caps: terminale (iniziale alto, finale basso) tondo invece che tagliato."""
    a, b = t / 2, w - t / 2
    yt, yb = -h - ov + t / 2, ov - t / 2
    ym = yt + (yb - yt) * mid
    x0 = b - tail - (t / 2 if caps[0] else 0)
    x1 = a + tail + (t / 2 if caps[1] else 0)
    pts = [(x0, yt), (a, yt), (a, ym), (b, ym), (b, yb), (x1, yb)]
    rr = [0] + list(r) + [0]
    c = stroke(pts, rr, t)
    if caps[0]: c += disk(x0, yt, t / 2)
    if caps[1]: c += disk(x1, yb, t / 2)
    return c, w


def g_o(h, w, t, r, ov=0.0):
    a, b = t / 2, w - t / 2
    yt, yb = -h - ov + t / 2, ov - t / 2
    pts = [(a, yt), (b, yt), (b, yb), (a, yb)]
    rr = r if isinstance(r, (list, tuple)) else [r] * 4
    return stroke(pts, rr, t, closed=True), w


def g_l(asc, t, foot=0.0, rf=0.0, cap=False):
    x = t / 2
    if cap:
        return stroke([(x, -asc + x), (x, -x)], [0, 0], t) + disk(x, -asc + x, x) + disk(x, -x, x), t
    if foot:
        return stroke([(x, -asc), (x, -t / 2), (x + foot, -t / 2)], [0, rf, 0], t), t + foot - t / 2 + t / 2
    return stroke([(x, -asc), (x, 0)], [0, 0], t), t


def g_i(h, t, gap, dot=None, cap=False):
    x = t / 2
    dot = dot or t
    if cap:
        c = stroke([(x, -h + x), (x, -x)], [0, 0], t) + disk(x, -h + x, x) + disk(x, -x, x)
        c += disk(x, -h - gap - x, x)
        return c, t
    c = stroke([(x, -h), (x, 0)], [0, 0], t)
    c += rect(x - dot / 2, -h - gap - dot, x + dot / 2, -h - gap)
    return c, t


def g_L(H, w, t, r):
    x = t / 2
    return stroke([(x, -H), (x, -t / 2), (w, -t / 2)], [0, r, 0], t), w


def g_I(H, t, serif):
    x = serif / 2
    c = stroke([(x, -H), (x, 0)], [0, 0], t)
    c += rect(0, -H, serif, -H + t)
    c += rect(0, -t, serif, 0)
    return c, serif


def word(glyphs, gaps):
    out, x = [], 0.0
    for i, (c, w) in enumerate(glyphs):
        out += shift(c, x)
        x += w + (gaps[i] if i < len(gaps) else 0)
    return out


def svg(contours, pad, square=False, title=''):
    x0, y0, x1, y1 = bbox(contours)
    w, h = x1 - x0, y1 - y0
    if square:
        side_ = max(w, h) + 2 * pad
        vx, vy = x0 - (side_ - w) / 2, y0 - (side_ - h) / 2
        vw = vh = side_
    else:
        vx, vy, vw, vh = x0 - pad, y0 - pad, w + 2 * pad, h + 2 * pad
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s %s %s %s" role="img" aria-label="%s">'
            '<path fill="currentColor" fill-rule="nonzero" d="%s"/></svg>\n'
            % (f(vx), f(vy), f(vw), f(vh), title, to_d(contours)))


# ---------------------------------------------------------------- concetti
CONCEPTS = []


def concept(num, name):
    def deco(fn):
        CONCEPTS.append((num, name, fn)); return fn
    return deco


H = 100.0  # altezza x di riferimento per tutti i concetti


@concept('01', 'Raggio pieno, un gomito vivo')
def c01():
    # u = 4; t = 6u = 24; raggio d'asse pieno R = 20 (semicerchi); accento: c2 della s a 0
    t, R = 24.0, 20.0
    ov = 2.0
    s = g_s(H, 80, t, [R, 0, R, R], ov=ov, tail=8)
    o = g_o(H, 104, t, 38 + ov, ov=ov)
    l = g_l(H + 1.7 * t, t)
    i = g_i(H, t, 0.7 * t)
    wm = word([s, o, l, i], [13, 18, 19])
    mk = g_s(H, 80, t, [R, 0, R, R], ov=ov, tail=8)[0]
    return wm, mk


@concept('02', 'Compatto pesante, appoggio vivo')
def c02():
    # u = 13 (= t/2); t = 26; raggio d'asse r = u (interno 0, esterno 2u); accento: c4 della s a 0
    t, r = 26.0, 13.0
    s = g_s(H, 62, t, [r, r, r, 0])
    o = g_o(H, 66, t, r)
    l = g_l(H + 1.6 * t, t)
    i = g_i(H, t, 0.6 * t)
    wm = word([s, o, l, i], [11, 14, 15])
    mk = g_s(H, 62, t, [r, r, r, 0])[0]
    return wm, mk


@concept('03', 'Ortogonale, un raggio d\'inizio')
def c03():
    # u = 11; t = 2u = 22; tutti gli angoli vivi; accento: c1 della s con raggio pieno (19.5)
    t = 22.0
    R = (H / 2 - t / 2) / 2
    s = g_s(H, 74, t, [R, 0, 0, 0], tail=6)
    o = g_o(H, 84, t, 0)
    l = g_l(H + 1.8 * t, t)
    i = g_i(H, t, 0.8 * t)
    wm = word([s, o, l, i], [15, 17, 18])
    mk = g_s(H, 74, t, [R, 0, 0, 0], tail=6)[0]
    return wm, mk


@concept('04', 'Soli: la S consegna la parola')
def c04():
    # u = 8; t = 3u = 24; raggio d'asse r = 2u = 16 (interno 4, esterno 28); accento: c3 della S a 0
    t, r = 24.0, 16.0
    CAP = 1.36 * H
    S = g_s(CAP, 92, t, [r, r, 0, r], ov=0)
    o = g_o(H, 90, t, r)
    l = g_l(CAP, t)
    i = g_i(H, t, CAP - H - t)
    wm = word([S, o, l, i], [14, 14, 16])
    mk = g_s(CAP, 92, t, [r, r, 0, r])[0]
    return wm, mk


@concept('05', 'SOLI: la squadra')
def c05():
    # u = 11; t = 2u = 22; raggio pieno su S e O; unico angolo vivo: la L (squadra); I con barre
    t = 22.0
    CAP = H
    R = (CAP / 2 - t / 2) / 2
    S = g_s(CAP, 78, t, [R, R, R, R], ov=1.5)
    O = g_o(CAP, 104, t, CAP / 2 - t / 2 + 1.5, ov=1.5)
    L = g_L(CAP, 70, t, 0)
    I = g_I(CAP, t, 66)
    wm = word([S, O, L, I], [14, 16, 12])
    # monogramma: modulo 2x2 S O / L I, stessa costruzione
    k = 0.92
    gap = 16
    S2 = g_s(CAP, 78, t, [R, R, R, R], ov=1.5)[0]
    O2 = g_o(CAP, 86, t, (86 - t) / 2, ov=1.5)[0]
    L2 = g_L(CAP, 78, t, 0)[0]
    I2 = g_I(CAP, t, 86)[0]
    mk = (shift(S2, 4) + shift(O2, 78 + gap) + shift(L2, 0, CAP + gap) + shift(I2, 78 + gap, CAP + gap))
    return wm, mk


@concept('06', 'Tutto tondo, un taglio finale')
def c06():
    # u = 11; t = 2u = 22; raggio d'asse r = u (interno 0, esterno 2u); tutti i terminali TONDI
    # (calotta r = u). Accento: il terminale finale della s (basso-sx) tagliato netto.
    t, r = 22.0, 11.0
    s = g_s(H, 66, t, [r, r, r, r], caps=(True, False))
    o = g_o(H, 72, t, r)
    l = g_l(H + 1.75 * t, t, cap=True)
    i = g_i(H, t, 0.75 * t, cap=True)
    wm = word([s, o, l, i], [12, 15, 16])
    mk = g_s(H, 66, t, [r, r, r, r], caps=(True, False))[0]
    return wm, mk


@concept('07', 'Una misura sola, un terminale tondo')
def c07():
    # u = 20: tratto = contropunzone = spazio fra lettere = u; altezza x = 5u; raggio d'asse u/2
    # (interno 0, esterno u); terminali tagliati. Accento: il terminale iniziale della s tondo
    # (l'attacco della firma, «S» di Simone). Inverso di D4-06.
    u = 20.0
    h = 5 * u
    t = u
    s = g_s(h, 3.5 * u, t, [u / 2] * 4, caps=(True, False))
    o = g_o(h, 3.5 * u, t, u / 2)
    l = g_l(h + 2 * u, t)
    i = g_i(h, t, u)
    wm = word([s, o, l, i], [u, u, u])
    mk = g_s(h, 3.5 * u, t, [u / 2] * 4, caps=(True, False))[0]
    return wm, mk


# ---------------------------------------------------------------- output
def build():
    for num, name, fn in CONCEPTS:
        wm, mk = fn()
        with open(os.path.join(HERE, 'd4-%s-wordmark.svg' % num), 'w') as fh:
            fh.write(svg(wm, 0, title='soli — D4-%s wordmark (esplorazione)' % num))
        with open(os.path.join(HERE, 'd4-%s-mark.svg' % num), 'w') as fh:
            fh.write(svg(mk, 6, square=True, title='soli — D4-%s monogramma (esplorazione)' % num))
    sheet()


def inline(path, height):
    s = open(path).read().strip()
    return s.replace('<svg ', '<svg style="height:%dpx;width:auto;display:block" ' % height, 1)


def sheet():
    rows = []
    for num, name, _ in CONCEPTS:
        wm = os.path.join(HERE, 'd4-%s-wordmark.svg' % num)
        mk = os.path.join(HERE, 'd4-%s-mark.svg' % num)
        panels = []
        for theme in ('light', 'dark'):
            panels.append(
                '<div class="panel %s"><div class="wm">%s%s</div><div class="mk">%s%s%s%s</div></div>'
                % (theme, inline(wm, 120), inline(wm, 24), inline(mk, 240), inline(mk, 48), inline(mk, 32), inline(mk, 16)))
        rows.append('<section><h2>D4-%s — %s</h2><div class="row">%s</div></section>' % (num, name, ''.join(panels)))
    html = '''<!doctype html><html lang="it"><head><meta charset="utf-8"><title>D4 Modulo</title>
<style>
body{margin:0;padding:24px;background:#e9e9e9;font:14px/1.4 -apple-system,Helvetica,Arial,sans-serif;color:#111}
h1{font-size:20px;margin:0 0 4px} p{margin:0 0 16px;color:#555}
section{margin:0 0 20px} h2{font-size:14px;margin:0 0 6px}
.row{display:flex;gap:12px}
.panel{flex:1;padding:20px;display:flex;flex-direction:column;gap:18px}
.light{background:#fff;color:#000}.dark{background:#000;color:#fff}
.wm{display:flex;align-items:flex-end;gap:32px}
.mk{display:flex;align-items:flex-end;gap:24px}
</style></head><body>
<h1>F2 — D4 Modulo · schizzi (esplorazione, solo nero)</h1>
<p>Per ogni concetto: wordmark a 120 e 24 px di altezza; monogramma a 240, 48, 32, 16 px. Sinistra su bianco, destra su nero.</p>
%s</body></html>''' % '\n'.join(rows)
    with open(os.path.join(HERE, 'sheet.html'), 'w') as fh:
        fh.write(html)


if __name__ == '__main__':
    build()
