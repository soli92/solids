#!/usr/bin/env python3
"""Candidato A — D5-05 «Crasi», GIRO 2 (F3): tre varianti del taglio sulla base di costruzione.

BASE DI COSTRUZIONE, non master definitivo (brief §E): il master lo rifinisce a mano l'autore.
Il giro 1 (cartella superiore) non viene toccato: il foglio lo legge solo per il confronto.

Varianti (costruzione.md §3):
  A2-corto  taglio orizzontale che esce verso «oli» + tratto diagonale corto (3:4) che resta nel nodo
            spalla-fianco e si ferma prima del centro della spina;
  A2-piega  solo la piega: tacca orizzontale con l'estremo cieco piegato a 3:4 (circa una larghezza di taglio);
  A2-giunto nessuna piega: tacca orizzontale cieca nella S che continua, oltre lo spazio, in una tacca cieca
            nel fianco sinistro della o (la crasi come incastro S|o).

Coordinate di costruzione: y verso l'alto, linea di base a 0. Master: 1 u = 10 unità di disegno.
Small: 1 unità = 1 px. In uscita la y si ribalta; tutti i punti (nodi e maniglie) sono interi.
Convenzione di direzione: esterni antiorari, interni orari nel sistema y-su.

Uso: <venv>/bin/python -I _build.py   (scrive le cartelle delle varianti, sheet.html, lint.txt)
"""
import math
import os
import re

import pathops

HERE = os.path.dirname(os.path.abspath(__file__))
GIRO1 = os.path.dirname(HERE)
FONTS = os.environ.get(
    "LOGO_FONTS",
    "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/"
    "2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts",
)
DIFF, UNION = pathops.PathOp.DIFFERENCE, pathops.PathOp.UNION
LOG = []
VARIANTS = ("A2-corto", "A2-piega", "A2-giunto")

# ======================================================================
# PARAMETRI — master (lato del monogramma = 24 u = 240). Ragioni in costruzione.md §3.
# ======================================================================
M = dict(
    W=140, H=180, ov=3,       # S 14 × 18 u, overshoot 0,3 u (come giro 1)
    Tv=40, Th=34,             # fianchi 4 u, archi 3,4 u (85 %)
    C=(70, 90), sd=(4, -3),   # centro e pendenza della spina 3:4 (come giro 1)
    sp=20,                    # semispessore della spina: 4 u = Tv (giro 1: 5 u, perché ospitava il taglio)
    yL=131,                   # estremo esterno sinistro
    yLi=130,                  # estremo interno sinistro (giro 1: 140 → controforma alta pizzicata)
    yRi=48,                   # estremo interno destro (giro 1: 40 → controforma bassa a goccia); quasi simmetrico a yLi
    ytl=50,                   # terminale basso = bordo basso del taglio (5 u; giro 1: 6 u, quasi coincidente)
    yth=130,                  # terminale alto = altezza x (13 u)
    tl=(2, 44), th=(96, 138), xb=70,
    cut=(50, 65),             # taglio orizzontale: da 5 a 6,5 u → k = 1,5 u (giro 1: 1 u, da 4,6 a 5,6)
)
K = M["cut"][1] - M["cut"][0]                  # 15 = 1,5 u
YF = (M["cut"][0] + M["cut"][1]) / 2           # 52,5: asse del taglio
XF = 124                                       # piega a 1,6 u dal bordo destro (nel nodo spalla-fianco, sopra la controforma)
CUTS = {
    "A2-corto": dict(kind="piega", L=25),      # tratto diagonale: 2,5 u dalla piega (il massimo con pareti ≥ 1 u)
    "A2-piega": dict(kind="piega", L=15),      # tratto diagonale: 1,5 u = una larghezza di taglio
    "A2-giunto": dict(kind="tacca", xs=116),   # tacca cieca profonda 2,4 u
}
O_NOTCH = 22                                   # A2-*: profondità della tacca nella o (2,2 u dal bordo sinistro)

XH = 130
O = dict(w=134, Tv=40, Th=34, ov=3, r_out=0.58, r_in=0.56)
STEM, L_H, DOT_D, DOT_GAP = 40, 186, 44, 12
GAP = {"So": 14, "ol": 22, "li": 26}

# ======================================================================
# GEOMETRIA DI BASE
# ======================================================================


def unit(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def add(a, b, s=1.0):
    return (a[0] + b[0] * s, a[1] + b[1] * s)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def lnorm(t):
    t = unit(t)
    return (-t[1], t[0])


def ctrl(p0, t0, p1, t1, r0, r1):
    """Cubica da p0 (tangente uscente t0) a p1 (tangente entrante t1); maniglia = r × proiezione della corda."""
    t0, t1 = unit(t0), unit(t1)
    ch = sub(p1, p0)
    l0 = abs(ch[0] * t0[0] + ch[1] * t0[1]) * r0
    l1 = abs(ch[0] * t1[0] + ch[1] * t1[1]) * r1
    return (p0, add(p0, t0, l0), add(p1, t1, -l1), p1)


def build(ops):
    p = pathops.Path()
    pen = p.getPen()
    for op in ops:
        if op[0] == "M":
            pen.moveTo(op[1])
        elif op[0] == "L":
            pen.lineTo(op[1])
        elif op[0] == "C":
            pen.curveTo(op[1], op[2], op[3])
        elif op[0] == "Z":
            pen.closePath()
    return p


def poly(pts):
    return build([("M", pts[0])] + [("L", q) for q in pts[1:]] + [("Z",)])


def rect(x0, y0, x1, y1):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def transform(p, s=1, dx=0, dy=0):
    q = pathops.Path()
    pen = q.getPen()
    T = lambda pt: (pt[0] * s + dx, pt[1] * s + dy)  # noqa: E731
    for verb, pts in p.segments:
        P = [T(x) for x in pts]
        if verb == "moveTo":
            pen.moveTo(P[0])
        elif verb == "lineTo":
            pen.lineTo(P[0])
        elif verb == "curveTo":
            pen.curveTo(*P)
        elif verb == "qCurveTo":
            pen.qCurveTo(*P)
        elif verb == "closePath":
            pen.closePath()
    return q


def union(*ps):
    acc = pathops.Path()
    for p in ps:
        acc = pathops.op(acc, p, UNION)
    return acc


def diff(a, *bs):
    for b in bs:
        a = pathops.op(a, b, DIFF)
    return a


def bez(c, t):
    a, b, d, e = c
    mt = 1 - t
    return (mt**3 * a[0] + 3 * mt * mt * t * b[0] + 3 * mt * t * t * d[0] + t**3 * e[0],
            mt**3 * a[1] + 3 * mt * mt * t * b[1] + 3 * mt * t * t * d[1] + t**3 * e[1])


def kappa(c, t):
    a, b, d, e = c
    mt = 1 - t
    d1 = [3 * mt * mt * (b[i] - a[i]) + 6 * mt * t * (d[i] - b[i]) + 3 * t * t * (e[i] - d[i]) for i in (0, 1)]
    d2 = [6 * mt * (d[i] - 2 * b[i] + a[i]) + 6 * t * (e[i] - 2 * d[i] + b[i]) for i in (0, 1)]
    n = math.hypot(*d1)
    return (d1[0] * d2[1] - d1[1] * d2[0]) / max(n, 1e-9) ** 3


# ======================================================================
# LA S: nodi, catene e tensioni delle maniglie
# ======================================================================
UP, DN, LF, RT = (0, 1), (0, -1), (-1, 0), (1, 0)


def S_nodes(P):
    n = lnorm(P["sd"])
    W, H, ov, Tv, Th = P["W"], P["H"], P["ov"], P["Tv"], P["Th"]
    return dict(
        N1=(P["tl"][0], P["ytl"]), N2=(P["xb"], -ov),
        N3a=(W, P["cut"][0]), N3b=(W, P["cut"][1]),          # estremo destro diviso sui bordi del taglio
        N4=add(P["C"], n, P["sp"]), N5=(Tv, P["yLi"]), N6=(P["xb"], H + ov - Th),
        N7=(P["th"][0], P["yth"]), N8=(P["th"][1], P["yth"]), N9=(P["xb"], H + ov),
        N10=(0, P["yL"]), N11=add(P["C"], n, -P["sp"]), N12=(W - Tv, P["yRi"]),
        N13=(P["xb"], -ov + Th), N14=(P["tl"][1], P["ytl"]),
    )


def chains(P):
    sd = P["sd"]
    back = (-sd[0], -sd[1])
    return [
        [("N1", DN), ("N2", RT), ("N3a", UP)],
        [("N3b", UP), ("N4", back), ("N5", UP), ("N6", RT), ("N7", DN)],
        [("N8", UP), ("N9", LF), ("N10", DN), ("N11", sd), ("N12", DN), ("N13", LF), ("N14", UP)],
    ]


def chain_curves(N, chain, rs):
    out = []
    for i in range(len(chain) - 1):
        (a, ta), (b, tb) = chain[i], chain[i + 1]
        out.append(ctrl(N[a], ta, N[b], tb, rs[2 * i], rs[2 * i + 1]))
    return out


# tensioni dei tondi come giro 1 (0,58 esterni, 0,56 interni)
R_OUT, R_IN = 0.58, 0.56
R_IN_X = 0.68   # uscita dagli estremi interni N5 e N12: maniglia più lunga, la controforma non si chiude a goccia
# Tensioni scelte a mano guardando il pettine di curvatura (sheet §1): per catena, due valori per segmento
# (uscita, arrivo). Spina: maniglia corta sul flesso, lunga sull'estremo interno, così la controforma
# arriva tonda all'estremo invece di chiudersi a goccia (difetto N5/N6 e N12 del giro 1).
_SP = [0.60, 0.50, 0.50, 0.80]   # N3b→N4 e N10→N11 (0,60 ; 0,50) · N4→N5 e N11→N12 (0,50 ; 0,80)
TENSIONS = [
    [R_OUT, R_OUT, R_OUT, R_OUT],
    [_SP[0], _SP[1], _SP[2], _SP[3], R_IN_X, R_IN, R_IN, R_IN],
    [R_OUT, R_OUT, R_OUT, R_OUT, _SP[0], _SP[1], _SP[2], _SP[3], R_IN_X, R_IN, R_IN, R_IN],
]
def S_outline(P, tensions=None):
    """Contorno della S (un solo contorno, 15 nodi). Tensioni: TENSIONS (scelte a mano, vedi sopra)."""
    N = {k: (round(v[0]), round(v[1])) for k, v in S_nodes(P).items()}
    chs = chains(P)
    if tensions is None:
        tensions = TENSIONS
    cA, cB, cC = (chain_curves(N, ch, rs) for ch, rs in zip(chs, tensions))
    R = lambda q: (round(q[0]), round(q[1]))  # noqa: E731
    ops = [("M", N["N1"])]
    ops += [("C", R(c[1]), R(c[2]), R(c[3])) for c in cA]
    ops += [("L", N["N3b"])]
    ops += [("C", R(c[1]), R(c[2]), R(c[3])) for c in cB]
    ops += [("L", N["N8"])]
    ops += [("C", R(c[1]), R(c[2]), R(c[3])) for c in cC]
    ops += [("Z",)]
    return build(ops), N, tensions


# ======================================================================
# IL TAGLIO (master)
# ======================================================================


def cut_master(var, x_end):
    """Poligono del taglio in u×10, y-su. Orizzontale su y ∈ [45, 60] fino a x_end (fuori dalla S)."""
    spec = CUTS[var]
    y0, y1 = M["cut"]
    if spec["kind"] == "tacca":
        return rect(spec["xs"], y0, x_end, y1), [(spec["xs"], YF), (x_end, YF)]
    d = unit((-M["sd"][0], -M["sd"][1]))          # verso alto-sinistra, 3:4
    n = (-d[1], d[0])
    n = n if n[1] > 0 else (-n[0], -n[1])         # normale verso l'alto
    n = n if n[0] > 0 else n                      # (0,6 ; 0,8)
    F = (XF, YF)
    h = K / 2
    lo_line, hi_line = add(F, n, -h), add(F, n, h)
    # piega: intersezione dei bordi diagonali con i bordi orizzontali (spigolo vivo, giunto a mitra)
    P_lo = add(lo_line, d, (y0 - lo_line[1]) / d[1])
    P_hi = add(hi_line, d, (y1 - hi_line[1]) / d[1])
    E = add(F, d, spec["L"])
    E_lo, E_hi = add(E, n, -h), add(E, n, h)
    pts = [(x_end, y0), P_lo, E_lo, E_hi, P_hi, (x_end, y1)]
    return poly([(round(x), round(y)) for x, y in pts]), [E, F, (x_end, YF)]


def walls(S_uncut, centerline, k):
    """Pareti ai lati del taglio: dai punti della linea mediana si lanciano raggi lungo la normale fino al
    bordo della S non tagliata; parete = distanza − k/2. Ritorna (min sopra, min sotto) in u×10."""
    pts = []
    for verb, P in S_uncut.segments:
        if verb == "moveTo":
            cur = P[0]
        elif verb == "lineTo":
            for j in range(1, 21):
                pts.append(add(cur, sub(P[0], cur), j / 20))
            cur = P[0]
        elif verb == "curveTo":
            c = (cur, P[0], P[1], P[2])
            for j in range(1, 61):
                pts.append(bez(c, j / 60))
            cur = P[2]
    segs = list(zip(pts, pts[1:] + pts[:1]))

    def ray(p, v):
        best = 1e9
        for a, b in segs:
            e = sub(b, a)
            den = v[0] * e[1] - v[1] * e[0]
            if abs(den) < 1e-12:
                continue
            w = sub(a, p)
            t = (w[0] * e[1] - w[1] * e[0]) / den
            s = (w[0] * v[1] - w[1] * v[0]) / den
            if t > 0 and 0 <= s <= 1:
                best = min(best, t)
        return best

    res = {"sopra": 1e9, "sotto": 1e9}
    for (a, b) in zip(centerline, centerline[1:]):
        if a[0] >= M["W"] - 1:
            break
        nn = lnorm(sub(b, a))
        nn = nn if nn[1] >= 0 else (-nn[0], -nn[1])
        for j in range(0, 41):
            p = add(a, sub(b, a), j / 40)
            if p[0] > M["W"] - 8:
                continue
            res["sopra"] = min(res["sopra"], ray(p, nn) - k / 2)
            res["sotto"] = min(res["sotto"], ray(p, (-nn[0], -nn[1])) - k / 2)
    return res


# ======================================================================
# o, l, i
# ======================================================================


def o_outline(w, xh, Tv, Th, ov, r_out, r_in, x0=0):
    cx, cy = x0 + w / 2, xh / 2
    a, b, c, e = (cx, -ov), (x0 + w, cy), (cx, xh + ov), (x0, cy)
    outer = [("M", a), ("C",) + ctrl(a, RT, b, UP, r_out, r_out)[1:], ("C",) + ctrl(b, UP, c, LF, r_out, r_out)[1:],
             ("C",) + ctrl(c, LF, e, DN, r_out, r_out)[1:], ("C",) + ctrl(e, DN, a, RT, r_out, r_out)[1:], ("Z",)]
    a2, b2 = (cx, -ov + Th), (x0 + w - Tv, cy)
    c2, e2 = (cx, xh + ov - Th), (x0 + Tv, cy)
    inner = [("M", a2), ("C",) + ctrl(a2, LF, e2, UP, r_in, r_in)[1:], ("C",) + ctrl(e2, UP, c2, RT, r_in, r_in)[1:],
             ("C",) + ctrl(c2, RT, b2, DN, r_in, r_in)[1:], ("C",) + ctrl(b2, DN, a2, LF, r_in, r_in)[1:], ("Z",)]
    return build(outer + inner)


def circle(cx, cy, r, k=0.5523):
    a, b, c, e = (cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)
    return build([("M", a), ("C",) + ctrl(a, RT, b, UP, k, k)[1:], ("C",) + ctrl(b, UP, c, LF, k, k)[1:],
                  ("C",) + ctrl(c, LF, e, DN, k, k)[1:], ("C",) + ctrl(e, DN, a, RT, k, k)[1:], ("Z",)])


# ======================================================================
# VARIANTI SMALL — ridisegnate sulla griglia dei pixel (y-su, 1 = 1 px, coordinate della S prima di "off")
# Il taglio è fatto SOLO di lati orizzontali e verticali su righe e colonne intere: nessun pixel grigio
# nel taglio. La piega diventa una scala di gradini da 1 px (45° in pixel, alta 2 px per colonna). A 16 px
# le tre varianti hanno la stessa tacca 2 × 2 px: la piega non sta con pareti ≥ 1 px (costruzione.md §5).
# ======================================================================
SMALL = {
    # 16 px: disegnata a mano pixel per pixel (bitmap → contorno a lati orizzontali e verticali: zero pixel
    # grigi). '#' = pieno, 'x' = taglio, '.' = vuoto. Righe dall'alto (y in basso). La costruzione
    # parametrica a 16 px non teneva la topologia (controforme di 1 px, spina spezzata).
    16: dict(bitmap={
        "A2-giunto": [
            ".....######.....",
            "...##########...",
            "..############..",
            "..####....####..",
            "..####..........",
            "...######.......",
            "....########....",
            "......########..",
            "........######..",
            "..........##xx..",
            "..........##xx..",
            "..###.....####..",
            "..####...#####..",
            "..############..",
            "...##########...",
            ".....######.....",
        ]}),
    # 24 e 32 px: il contorno della S del master (senza taglio) in scala con nodi e maniglie arrotondati al
    # pixel; scala orizzontale un po' più larga della verticale (controforme aperte, come giro 1). Il taglio
    # è ridisegnato: rettangoli su righe/colonne intere (coordinate della S in px, y-su, prima di "off").
    24: dict(off=(3, 1), sx=18 / 140, sy=22 / 186,
             cuts={"A2-giunto": [(15, 6, 20, 8)],
                   "A2-piega": [(16, 6, 20, 8), (15, 7, 17, 9)],
                   "A2-corto": [(16, 6, 20, 8), (15, 7, 17, 9), (14, 8, 16, 10)]}),
    32: dict(off=(5, 2), sx=22 / 140, sy=28 / 186,
             cuts={"A2-giunto": [(18, 8, 24, 10)],
                   "A2-piega": [(19, 8, 24, 10), (18, 9, 20, 11)],
                   "A2-corto": [(19, 8, 24, 10), (18, 9, 20, 11), (17, 10, 19, 12), (16, 11, 18, 13)]}),
}


def mark_small(size, var):
    if "bitmap" in SMALL[size]:
        bm = SMALL[size]["bitmap"]
        rows = bm.get(var, bm["A2-giunto"])   # a 16 px la piega non sta: stessa tacca per le tre varianti
        rs = [rect(x, size - 1 - y, x + 1, size - y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == "#"]
        return union(*rs)
    if "sx" in SMALL[size]:
        sp_ = SMALL[size]
        S_m, _, _ = S_outline(M)
        q = pathops.Path()
        pen = q.getPen()
        for verb, pts in S_m.segments:
            P = [(round(x * sp_["sx"]), round((y + M["ov"]) * sp_["sy"])) for x, y in pts]
            getattr(pen, verb)(*P)
        cut = union(*[rect(*r) for r in sp_["cuts"][var]])
        return transform(diff(q, cut), 1, *sp_["off"])
    if "svg_d" in SMALL[size]:
        flip = lambda q: (q[0], size - q[1])  # noqa: E731
        ops = []
        for cont in parse_d(SMALL[size]["svg_d"]):
            ops.append(("M", flip(cont[0][1])))
            for sgm in cont:
                ops.append(("L", flip(sgm[2])) if sgm[0] == "L" else ("C",) + tuple(flip(q) for q in sgm[2:]))
            ops.append(("Z",))
        cut = union(*[rect(x0, size - y1, x1, size - y0) for x0, y0, x1, y1 in SMALL[size]["cuts_svg"][var]])
        return diff(build(ops), cut)
    raise ValueError(size)


# ======================================================================
# PULIZIA, USCITA SVG, LINT
# ======================================================================


def rounded(path):
    q = pathops.Path()
    pen = q.getPen()
    for verb, pts in path.segments:
        P = [(round(x), round(y)) for x, y in pts]
        getattr(pen, {"moveTo": "moveTo", "lineTo": "lineTo", "curveTo": "curveTo",
                      "qCurveTo": "qCurveTo", "closePath": "closePath"}[verb])(*P)
    return q


def orient(path):
    cs = list(path.contours)
    out = pathops.Path()
    for i, c in enumerate(cs):
        probe = c.points[0]
        depth = sum(1 for j, o in enumerate(cs) if i != j and o.contains(probe))
        if c.clockwise != (depth % 2 == 1):
            c.reverse()
        out.addPath(c)
    return out


def drop_degenerate(path):
    q = pathops.Path()
    pen = q.getPen()
    last = None
    for verb, pts in path.segments:
        if verb == "moveTo":
            pen.moveTo(pts[0])
            last = pts[0]
        elif verb == "lineTo":
            if pts[0] != last:
                pen.lineTo(pts[0])
                last = pts[0]
        elif verb == "curveTo":
            if pts[-1] == last and len(set(pts)) == 1:
                continue
            if pts[0] == last and pts[1] == pts[2]:
                pen.lineTo(pts[2]) if pts[2] != last else None
            else:
                pen.curveTo(*pts)
            last = pts[-1]
        elif verb == "closePath":
            pen.closePath()
    return q


def finish(p):
    p = pathops.simplify(p)
    p = drop_degenerate(rounded(p))
    p = pathops.simplify(p)
    p = drop_degenerate(rounded(p))
    return orient(p)


def fmt(v):
    r = round(v, 2)
    return str(int(r)) if r == int(r) else ("%.2f" % r).rstrip("0").rstrip(".")


def to_d(path, Hvb):
    parts = []
    for verb, pts in path.segments:
        P = [(fmt(x), fmt(Hvb - y)) for x, y in pts]
        if verb == "moveTo":
            parts.append("M%s %s" % P[0])
        elif verb == "lineTo":
            parts.append("L%s %s" % P[0])
        elif verb == "curveTo":
            parts.append("C" + " ".join("%s %s" % q for q in P))
        elif verb == "closePath":
            parts.append("Z")
    return "".join(parts)


def write_svg(rel, path, w, h, comment, ybase=None):
    d = to_d(path, h if ybase is None else ybase)
    os.makedirs(os.path.dirname(os.path.join(HERE, rel)), exist_ok=True)
    with open(os.path.join(HERE, rel), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">\n<!-- {comment} -->\n'
                f'<path fill="currentColor" d="{d}"/>\n</svg>\n')
    return d


def parse_d(d):
    """Path SVG assoluto M/L/C/Z → lista di contorni di segmenti (('L',p0,p1) | ('C',p0,c1,c2,p1))."""
    toks = re.findall(r"[MLCZ]|-?\d+(?:\.\d+)?", d)
    i, cur, start, out, cont = 0, None, None, [], []
    while i < len(toks):
        t = toks[i]
        if t == "M":
            cur = start = (float(toks[i + 1]), float(toks[i + 2]))
            cont = []
            i += 3
        elif t == "L":
            p = (float(toks[i + 1]), float(toks[i + 2]))
            cont.append(("L", cur, p))
            cur = p
            i += 3
        elif t == "C":
            v = [float(x) for x in toks[i + 1:i + 7]]
            p1, p2, p3 = (v[0], v[1]), (v[2], v[3]), (v[4], v[5])
            cont.append(("C", cur, p1, p2, p3))
            cur = p3
            i += 7
        elif t == "Z":
            if cur != start:
                cont.append(("L", cur, start))
            out.append(cont)
            i += 1
        else:
            i += 1
    return out


def shape_lint(d, unit_len):
    """Controlli di forma (anche sul giro 1, per il confronto):
    - micro: segmenti più corti di 0,5 u;
    - oblique: maniglie quasi verticali/orizzontali (entro 12°) ma non esatte, su nodi non d'angolo;
    - flessi interni: cambi di segno della curvatura DENTRO una cubica (il flesso non cade sul nodo N4/N11),
      o più di un massimo interno di |κ| (la curva «ondeggia»);
    - salti di |κ| alle giunzioni lisce maggiori di 0,03 /u (raggio di curvatura che cambia di colpo)."""
    conts = parse_d(d)
    micro, obl, bumps, jumps = [], [], [], []
    for cont in conts:
        n = len(cont)
        for i, s in enumerate(cont):
            p0, p1 = s[1], s[-1]
            if math.dist(p0, p1) < 0.5 * unit_len:
                micro.append((p0, p1))
            if s[0] == "C":
                c = s[1:]
                for (a, b) in ((c[0], c[1]), (c[3], c[2])):
                    v = sub(b, a)
                    if math.hypot(*v) < 1e-9:
                        continue
                    ang = math.degrees(math.atan2(abs(v[1]), abs(v[0])))
                    off = min(ang, 90 - ang)
                    if 0.01 < off < 12:
                        obl.append((a, round(ang, 1)))
                ks = [kappa(c, j / 60) for j in range(1, 60)]
                big = max(abs(k) for k in ks) or 1
                sgn = [1 if k > 0.02 * big else (-1 if k < -0.02 * big else 0) for k in ks]
                nz = [x for x in sgn if x]
                flips = sum(1 for a_, b_ in zip(nz, nz[1:]) if a_ != b_)
                ak = [abs(k) for k in ks]
                peaks = sum(1 for j in range(1, len(ak) - 1) if ak[j] > ak[j - 1] and ak[j] > ak[j + 1]
                            and ak[j] > 0.15 * big)
                k_end0, k_end1 = abs(kappa(c, 0)), abs(kappa(c, 1))
                ends_flat = min(k_end0, k_end1) < 0.05 * big
                if (flips and not ends_flat) or flips > 1 or peaks > 1:
                    bumps.append((c[0], c[3], flips, peaks))
            # giunzione con il segmento successivo
            nxt = cont[(i + 1) % n]
            if s[0] == "C" and nxt[0] == "C":
                t_in = unit(sub(s[4], s[3])) if s[4] != s[3] else None
                t_out = unit(sub(nxt[2], nxt[1])) if nxt[2] != nxt[1] else None
                if t_in and t_out and abs(t_in[0] * t_out[1] - t_in[1] * t_out[0]) < 0.035:
                    k1, k2 = abs(kappa(s[1:], 1)), abs(kappa(nxt[1:], 0))
                    dk = abs(k1 - k2) * unit_len            # in 1/u
                    if dk > 0.03:
                        jumps.append((s[4], round(dk, 3)))
    return dict(micro=micro, oblique=obl, bumps=bumps, jumps=jumps)


def lint(rel, path, d):
    nums = re.findall(r"-?\d+(?:\.\d+)?", d)
    cs = list(path.contours)
    dirs = all(c.clockwise == (sum(1 for o in cs if o is not c and o.contains(c.points[0])) % 2 == 1) for c in cs)
    txt = open(os.path.join(HERE, rel)).read()
    bad = [w for w in ("stroke", "mask", "clipPath", "<g", "transform", "opacity") if w in txt]
    return (f"{rel}: path={txt.count('<path')} contorni={len(cs)} nodi={len(re.findall(r'[MLC]', d))} "
            f"chiusi={'sì' if d.count('M') == d.count('Z') else 'NO'} direzioni={'ok' if dirs else 'NO'} "
            f"coordinate non intere={sum(1 for x in nums if '.' in x)} vietati={bad or 'nessuno'}")


# ======================================================================
# FOGLIO DI CONFRONTO (sheet.html → sheet.png)
# ======================================================================


def glyph_d(ch, box=240):
    """Glifo di DM Sans 900 (solo riferimento nel foglio: «$» e la S generica), centrato nel quadrato 24 u
    alla stessa altezza delle maiuscole della S (18 u)."""
    try:
        from fontTools.pens.boundsPen import BoundsPen
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
        tt = TTFont(os.path.join(FONTS, "DMSans.ttf"))
        tt = instancer.instantiateVariableFont(tt, {"wght": 900, "opsz": 40})
        gs = tt.getGlyphSet()
        g = gs[tt.getBestCmap()[ord(ch)]]
        s = M["H"] / tt["OS/2"].sCapHeight
        bp = BoundsPen(gs)
        g.draw(bp)
        x0, y0, x1, y1 = bp.bounds
        dx = box / 2 - (x0 + x1) / 2 * s
        dy = box / 2 + (y0 + y1) / 2 * s
        pen = SVGPathPen(gs, ntos=lambda v: "%.1f" % v)
        g.draw(TransformPen(pen, (s, 0, 0, -s, dx, dy)))
        return pen.getCommands()
    except Exception:
        return ""


def comb_layer(d, k=500):
    """Pettine di curvatura (rosso) e nodi/maniglie (blu) di un path SVG (coordinate SVG)."""
    out = []
    for cont in parse_d(d):
        for s in cont:
            p = s[-1]
            out.append(f'<rect x="{p[0]-1.2}" y="{p[1]-1.2}" width="2.4" height="2.4" fill="#fff" stroke="#2f6fde" stroke-width=".5"/>')
            if s[0] != "C":
                continue
            c = s[1:]
            for a, b in ((c[0], c[1]), (c[3], c[2])):
                out.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#2f6fde" stroke-width=".35"/>'
                           f'<circle cx="{b[0]}" cy="{b[1]}" r=".8" fill="#2f6fde"/>')
            tip = []
            for j in range(31):
                t = j / 30
                p = bez(c, t)
                q1, q0 = bez(c, min(1, t + 1e-4)), bez(c, max(0, t - 1e-4))
                tv = unit(sub(q1, q0))
                kk = kappa(c, t)
                q = (p[0] + tv[1] * kk * k, p[1] - tv[0] * kk * k)
                tip.append(q)
                if j % 2 == 0:
                    out.append(f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{q[0]:.1f}" y2="{q[1]:.1f}" stroke="#e0313b" stroke-width=".25" stroke-opacity=".7"/>')
            out.append('<polyline fill="none" stroke="#e0313b" stroke-width=".35" points="'
                       + " ".join(f"{x:.1f},{y:.1f}" for x, y in tip) + '"/>')
    return "".join(out)


def _svgtxt(path):
    t = open(path).read()
    return re.sub(r"<!--.*?-->\n?", "", t).strip()


def _d_of(path):
    return re.search(r' d="([^"]+)"', open(path).read()).group(1)


def write_sheet():
    import json
    rows = [("giro 1", GIRO1, "")] + [(v, os.path.join(HERE, v), v) for v in VARIANTS]
    dollar, gen_s = glyph_d("$"), glyph_d("S")
    SIZES = (16, 24, 32, 48, 96)

    def mark_at(folder, n):
        f = os.path.join(folder, f"mark-small-{n}.svg") if n in (16, 24, 32) else os.path.join(folder, "mark.svg")
        return _svgtxt(f).replace("<svg ", f'<svg width="{n}" height="{n}" ', 1)

    def glyph_at(dd, n):
        return f'<svg width="{n}" height="{n}" viewBox="0 0 240 240"><path fill="currentColor" d="{dd}"/></svg>'

    def size_table():
        h = ['<table class="cmp"><tr><th></th>' + "".join(f"<th>{n} px</th>" for n in SIZES) + "</tr>"]
        for lab, folder, _ in rows:
            h.append(f"<tr><td class='lab'>{lab}</td>" + "".join(f"<td>{mark_at(folder, n)}</td>" for n in SIZES) + "</tr>")
        h.append("<tr class='ref'><td class='lab'>«$» (DM Sans 900)</td>" + "".join(f"<td>{glyph_at(dollar, n)}</td>" for n in SIZES) + "</tr>")
        h.append("<tr class='ref'><td class='lab'>S generica (DM Sans 900)</td>" + "".join(f"<td>{glyph_at(gen_s, n)}</td>" for n in SIZES) + "</tr>")
        h.append("</table>")
        return "".join(h)

    def wm_table():
        hs = (16, 20, 24, 32, 48)
        h = ['<table class="cmp wm"><tr><th></th>' + "".join(f"<th>alt. {n} px</th>" for n in hs) + "</tr>"]
        for lab, folder, _ in rows:
            t = _svgtxt(os.path.join(folder, "wordmark.svg"))
            vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', t).group(1).split()]
            cells = []
            for n in hs:
                w = round(n * vb[2] / vb[3])
                cells.append("<td>" + t.replace("<svg ", f'<svg width="{w}" height="{n}" ', 1) + "</td>")
            h.append(f"<tr><td class='lab'>{lab}</td>{''.join(cells)}</tr>")
        h.append("</table>")
        return "".join(h)

    big = []
    for lab, folder, _ in rows:
        d = _d_of(os.path.join(folder, "mark.svg"))
        grid = "".join(f'<line x1="{i}" y1="0" x2="{i}" y2="240" stroke="#d5d9e0" stroke-width="{.5 if i % 50 == 0 else .2}"/>'
                       f'<line x1="0" y1="{i}" x2="240" y2="{i}" stroke="#d5d9e0" stroke-width="{.5 if i % 50 == 0 else .2}"/>'
                       for i in range(0, 241, 10))
        big.append(f'<figure><svg width="300" height="300" viewBox="0 0 240 240">{grid}'
                   f'<path d="{d}" fill="#1a1a1a" fill-opacity=".85"/>{comb_layer(d)}</svg>'
                   f"<figcaption>{lab}</figcaption></figure>")

    lock = []
    for v in VARIANTS:
        t = _svgtxt(os.path.join(HERE, v, "lockup.svg")).replace("<svg ", '<svg height="56" ', 1)
        ic = _svgtxt(os.path.join(HERE, v, "appicon-1024.svg"))
        lock.append(f"<div class='lk'><span class='lab'>{v}</span>{t}"
                    f"{ic.replace('<svg ', '<svg width=128 height=128 style=border-radius:28px ', 1)}"
                    f"{ic.replace('<svg ', '<svg width=48 height=48 style=border-radius:11px ', 1)}</div>")

    SM = {}
    for lab, folder, _ in rows:
        SM[lab] = {n: _svgtxt(os.path.join(folder, f"mark-small-{n}.svg")) for n in (16, 24, 32)}
    css = """
:root{--bg:#fff;--fg:#111;--mut:#5b6270;--line:#e2e5ea}
body{margin:0;padding:24px 28px;background:var(--bg);color:var(--fg);font:13px/1.45 -apple-system,Helvetica,Arial,sans-serif;width:1500px}
h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:26px 0 8px;padding-top:12px;border-top:1px solid var(--line)}
.note{color:var(--mut);max-width:1100px;margin:4px 0}
.bigs{display:flex;gap:14px}figure{margin:0}figcaption{font-weight:600;margin-top:2px}
.panels{display:flex;gap:16px}.panel{padding:12px 14px;border:1px solid var(--line);border-radius:6px}
.panel.dark{background:#000;color:#fff;border-color:#000}
table.cmp{border-collapse:collapse}table.cmp td,table.cmp th{padding:6px 10px;text-align:left;vertical-align:middle;font-size:11px;font-weight:500}
table.cmp tr.ref td{border-top:1px dashed #888}td.lab{font-size:11px;white-space:nowrap}
table.cmp svg{display:block}
.px{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start;padding:10px;border:1px solid var(--line);border-radius:6px}
.px.dark{background:#000;color:#fff}.px .cell{display:flex;flex-direction:column;gap:2px;font-size:11px}
canvas{image-rendering:pixelated}
.lk{display:flex;gap:22px;align-items:center;margin:8px 0}.lk .lab{width:90px;font-weight:600}
"""
    html = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Candidato A giro 2</title><style>{css}</style></head><body>
<h1>soli — candidato A · D5-05 «Crasi» · giro 2 (F3): taglio corto, sola piega, giunto</h1>
<p class="note"><b>Base di costruzione, non master definitivo</b> (brief §E). Tutto da <code>giro2/_build.py</code>. Solo nero.
1 u = 1/24 del lato del monogramma. Giro 1 = file della cartella superiore, non modificati.</p>

<h2>1 · Monogramma master 24 u: giro 1 e varianti (nodi blu, pettine di curvatura rosso, griglia 1 u)</h2>
<div class="bigs">{''.join(big)}</div>
<p class="note">Il pettine mostra la curvatura lungo ogni cubica: gobbe e salti alle giunzioni si vedono come denti o gradini del profilo rosso.</p>

<h2>2 · Confronto alle taglie d'uso (16/24/32 = small ridisegnate; 48/96 = master), con «$» e S generica</h2>
<div class="panels"><div class="panel">{size_table()}</div><div class="panel dark">{size_table()}</div></div>

<h2>3 · Small ×6 (raster reale del browser a 1×, griglia dei pixel) — % = pixel grigi sui pixel non di fondo</h2>
<div class="px" id="pxl" data-bg="#ffffff" data-fg="#000000"></div>
<div class="px dark" id="pxd" data-bg="#000000" data-fg="#ffffff" style="margin-top:10px"></div>

<h2>4 · Wordmark «Soli» a piccole altezze (altezza totale del file)</h2>
<div class="panels"><div class="panel">{wm_table()}</div><div class="panel dark">{wm_table()}</div></div>
<div style="margin-top:12px">{''.join(f'<div style="margin:6px 0">{_svgtxt(os.path.join(f, "wordmark.svg")).replace("<svg ", "<svg height=96 ", 1)}<span class="note"> {lab}</span></div>' for lab, f, _ in rows)}</div>

<h2>5 · Lockup orizzontale e app icon (1024 vista a 128 e 48, maschera arrotondata solo di anteprima)</h2>
{''.join(lock)}

<script>
const SM = {json.dumps(SM)};
for (const id of ['pxl','pxd']) {{
  const box = document.getElementById(id), bg = box.dataset.bg, fg = box.dataset.fg;
  for (const lab of Object.keys(SM)) for (const n of [16, 24, 32]) {{
    const img = new Image();
    const cell = document.createElement('div'); cell.className = 'cell'; box.appendChild(cell);
    img.onload = () => {{
      const c = document.createElement('canvas'); c.width = n; c.height = n;
      const x = c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, n, n); x.drawImage(img, 0, 0, n, n);
      const px = x.getImageData(0, 0, n, n).data; let grey = 0, ink = 0;
      for (let i = 0; i < px.length; i += 4) {{ const v = px[i]; const b = bg === '#000000' ? v : 255 - v;
        if (b > 20) {{ ink++; if (b < 235) grey++; }} }}
      const z = 6, b = document.createElement('canvas'); b.width = n * z; b.height = n * z;
      const y = b.getContext('2d'); y.imageSmoothingEnabled = false; y.drawImage(c, 0, 0, n * z, n * z);
      y.strokeStyle = 'rgba(128,128,128,.45)'; y.lineWidth = 1;
      for (let i = 0; i <= n; i++) {{ y.beginPath(); y.moveTo(i * z + .5, 0); y.lineTo(i * z + .5, n * z); y.stroke();
        y.beginPath(); y.moveTo(0, i * z + .5); y.lineTo(n * z, i * z + .5); y.stroke(); }}
      cell.appendChild(b); const l = document.createElement('span');
      l.textContent = lab + ' · ' + n + ' px · grigi ' + Math.round(100 * grey / ink) + ' %'; cell.appendChild(l);
    }};
    img.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(SM[lab][n].replace('currentColor', fg))));
  }}
}}
</script>
</body></html>"""
    with open(os.path.join(HERE, "sheet.html"), "w") as f:
        f.write(html)


# ======================================================================
# MAIN
# ======================================================================


def main():
    P = M
    W, Hs = P["W"], P["H"] + 2 * P["ov"]
    S_uncut, nodes, tens = S_outline(P)
    MX, MY = (240 - W) // 2, (240 - Hs) // 2 + P["ov"]        # 50, 30
    LOG.append("== MASTER (u×10, y-su) ==")
    LOG.append("nodi S: " + ", ".join(f"{k}=({v[0]},{v[1]})" for k, v in nodes.items()))
    LOG.append("tensioni (catene N1→N3a | N3b→N7 | N8→N14): " + " | ".join(
        " ".join(f"{r:.3f}" for r in t) for t in tens))
    # lockup: x del wordmark
    xo = W + GAP["So"]
    xl = xo + O["w"] + GAP["ol"]
    xi = xl + STEM + GAP["li"]
    wm_w = xi + STEM
    top = XH + DOT_GAP + DOT_D
    o_ = o_outline(O["w"], XH, O["Tv"], O["Th"], O["ov"], O["r_out"], O["r_in"], x0=xo)
    l_ = rect(xl, 0, xl + STEM, L_H)
    i_ = union(rect(xi, 0, xi + STEM, XH), circle(xi + STEM / 2, XH + DOT_GAP + DOT_D / 2, DOT_D / 2))
    o_cut = diff(o_, rect(xo - 10, M["cut"][0], xo + O_NOTCH, M["cut"][1]))
    info = {}
    for var in VARIANTS:
        cut, cl = cut_master(var, W + 20)
        S = diff(S_uncut, cut)
        w = walls(S_uncut, cl, K)
        LOG.append(f"\n== {var} ==")
        LOG.append(f"taglio (linea mediana, u): " + " → ".join(f"({x/10:.2f};{y/10:.2f})" for x, y in cl)
                   + f"; pareti minime: sopra {w['sopra']/10:.2f} u, sotto {w['sotto']/10:.2f} u")
        # mark
        mk = finish(transform(S, 1, MX, MY))
        d = write_svg(f"{var}/mark.svg", mk, 240, 240,
                      f"soli — monogramma, candidato A giro 2, variante {var}. BASE DI COSTRUZIONE F3, non master "
                      "definitivo (brief §E). 1 u = 10, lato 24 u.")
        LOG.append(lint(f"{var}/mark.svg", mk, d))
        sl = shape_lint(d, 10)
        LOG.append(f"  forma mark: micro-segmenti={len(sl['micro'])} maniglie quasi-assiali oblique={len(sl['oblique'])} "
                   f"cubiche con flesso interno o due massimi di κ={len(sl['bumps'])} salti di κ={len(sl['jumps'])} {sl['jumps'] or ''}")
        # wordmark
        wm = finish(union(S, o_cut, l_, i_))
        d = write_svg(f"{var}/wordmark.svg", wm, wm_w, top + P["ov"],
                      f"soli — wordmark «Soli», candidato A giro 2, variante {var}: il taglio esce dalla S, "
                      "attraversa lo spazio e finisce cieco nel fianco della o. BASE DI COSTRUZIONE F3. 1 u = 10.",
                      ybase=top)
        LOG.append(lint(f"{var}/wordmark.svg", wm, d))
        # small
        for size in (16, 24, 32):
            g = finish(mark_small(size, var))
            d = write_svg(f"{var}/mark-small-{size}.svg", g, size, size,
                          f"soli — monogramma small {size} px, variante {var}, ridisegnato sulla griglia dei pixel; "
                          "taglio solo su righe e colonne intere. BASE DI COSTRUZIONE F3.")
            LOG.append(lint(f"{var}/mark-small-{size}.svg", g, d))
        # app icon 1024: 1 u = 30 px
        s3 = 3
        ax, ay = (1024 - W * s3) // 2, (1024 - Hs * s3) // 2 + P["ov"] * s3
        S_icon = finish(transform(finish(S), s3, ax, ay))
        icon = finish(diff(rect(0, 0, 1024, 1024), S_icon))
        d = write_svg(f"{var}/appicon-1024.svg", icon, 1024, 1024,
                      f"soli — app icon 1024, variante {var}: quadrato a vivo, S in negativo, 1 u = 30 px. "
                      "Per le esportazioni ≤ 48 px partire da mark-small-32. BASE DI COSTRUZIONE F3.")
        LOG.append(lint(f"{var}/appicon-1024.svg", icon, d))
        far = 0.0
        for verb, pts in S_icon.segments:
            for p in pts:
                far = max(far, math.hypot(p[0] - 512, p[1] - 512))
        bx0, by0, bx1, by1 = S_icon.bounds
        LOG.append(f"  appicon: S x {bx0:.0f}-{bx1:.0f}, y {by0:.0f}-{by1:.0f}; punto (nodo o maniglia) più lontano "
                   f"dal centro {far:.0f} px ≤ 410: {'sì' if far <= 410 else 'NO'}; taglio a 48 px = "
                   f"{K * 3 * 48 / 1024:.2f} px")
        # lockup orizzontale: monogramma 1,5× (coordinate ×3) + wordmark (×2), spazio 4 u del wordmark
        mS = finish(S)
        m_base = P["H"] - (P["H"] * 3) // 2
        lock = finish(union(transform(mS, 3, 0, m_base), transform(wm, 2, W * 3 + 80, 0)))
        lx0, ly0, lx1, ly1 = lock.bounds
        lock = finish(transform(lock, 1, -lx0, -ly0))
        d = write_svg(f"{var}/lockup.svg", lock, int(lx1 - lx0), int(ly1 - ly0),
                      f"soli — lockup orizzontale, variante {var}: monogramma 1,5× + wordmark, spazio 4 u. "
                      "BASE DI COSTRUZIONE F3.")
        LOG.append(lint(f"{var}/lockup.svg", lock, d))
        info[var] = w
    # confronto della forma con il giro 1
    g1 = re.search(r' d="([^"]+)"', open(os.path.join(GIRO1, "mark.svg")).read()).group(1)
    sl = shape_lint(g1, 10)
    LOG.append(f"\n== giro 1, mark.svg (stessi controlli) ==\n  micro-segmenti={len(sl['micro'])} {sl['micro']} "
               f"maniglie quasi-assiali oblique={len(sl['oblique'])} {sl['oblique']} cubiche con flesso interno o due massimi di κ={len(sl['bumps'])} "
               f"salti di κ={len(sl['jumps'])}")
    with open(os.path.join(HERE, "lint.txt"), "w") as f:
        f.write("\n".join(LOG) + "\n")
    print("\n".join(LOG))
    write_sheet()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    main()
