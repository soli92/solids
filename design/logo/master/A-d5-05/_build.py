#!/usr/bin/env python3
"""Candidato A — D5-05 «Crasi»: costruzione della BASE del master (F3).

Questo script NON produce il master definitivo. Produce la base di costruzione: tracciati con nodi espliciti
su una griglia in unità *u*, che l'autore rifinisce a mano nodo per nodo (brief §E). Nessun ricalco di raster.

Il carattere di partenza (DM Sans 900, OFL) serve solo come riferimento visivo: il suo contorno della S
compare in trasparenza nel foglio (`sheet.html`) per mostrare cosa è cambiato. Tutte le forme degli SVG
nascono dai parametri e dai nodi definiti qui sotto; nessun nodo viene letto dal font.

Coordinate di costruzione: y verso l'alto, linea di base a 0. Master: 1 u = 10 unità di disegno.
Varianti small: 1 unità = 1 pixel. In uscita la y si ribalta con una traslazione intera e tutti i punti
(nodi e maniglie) si arrotondano all'intero.

Convenzione di direzione: nel sistema y-su della costruzione (lo stesso dei font) i contorni esterni sono
antiorari e quelli interni orari. Nel file SVG, con la y verso il basso, lo stesso verso appare invertito.

Uso: python -I _build.py   (scrive gli SVG, sheet.html e lint.txt nella cartella dello script)
"""
import json
import math
import os
import re

import pathops

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get(
    "LOGO_FONTS",
    "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/"
    "2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts",
)
D = pathops.PathOp.DIFFERENCE
U = pathops.PathOp.UNION
U_ = 10  # unità di disegno per u (master)

# ======================================================================
# PARAMETRI DELLA S — master (lato del monogramma = 24 u = 240)
# Ogni valore ha la sua ragione in costruzione.md §3.
# ======================================================================
MASTER = dict(
    W=140,          # larghezza: 14 u
    H=180,          # altezza delle maiuscole: 18 u
    ov=3,           # overshoot dei tondi: 0,3 u (1,7 % di H)
    Tv=40,          # fianchi (parti verticali): 4 u
    Th=34,          # archi sopra/sotto (parti orizzontali): 3,4 u = 85 % di Tv
    C=(70, 90),     # centro della spina (centro della S)
    sd=(4, -3),     # pendenza della spina al centro e del taglio: 3:4 (triangolo 3-4-5, ≈ 36,9°)
    sp=25,          # semispessore della spina (perpendicolare): spina = 5 u = 2 u + k + 2 u
    yR=52,          # estremo esterno destro (fianco basso) = quota della piega e dell'orizzontale
    yL=131,         # estremo esterno sinistro (fianco alto)
    yLi=140,        # estremo interno sinistro (controforma alta)
    yRi=40,         # estremo interno destro (controforma bassa)
    ytl=60,         # terminale basso: 6 u
    yth=130,        # terminale alto = altezza x (13 u): la S chiude sulla linea di oli
    tl=(2, 44),     # x del terminale basso (esterno, interno)
    th=(96, 138),   # x del terminale alto (interno, esterno)
    xb=70,          # x degli estremi alto/basso (= x del centro)
    r_out=0.58, r_in=0.56, r_sp=0.52, r_spi=0.5,   # tensioni delle maniglie
    # il taglio: linea mediana in due cubiche (S0 → C → F), larghezza costante k, poi orizzontale
    k=10,                           # 1 u
    S0=(34, 117),                   # inizio cieco, dentro la spina: C − 9·(4,−3)
    F=(122, 51),                    # piega: C + 13·(4,−3), centro del fianco destro, quota ≈ yR
    cut_mode="retta",               # "retta" (scelta) | "curva" (provata e scartata, vedi costruzione.md)
    t0=(4, -3), tF=(2, -3), rc=(0.45, 0.45, 0.45, 0.45),   # usati solo da cut_mode="curva"
)

XH = 130                    # altezza x: 13 u
O = dict(w=134, Tv=40, Th=34, ov=3, r_out=0.58, r_in=0.56)   # o: 13,4 u
STEM = 40                   # aste di l e i: 4 u
L_H = 186                   # l: H + 0,6 u (ascendente leggermente sopra la S, come nei caratteri umanistici)
DOT_D = 44                  # diametro del punto della i: 4,4 u
DOT_GAP = 12                # spazio fra asta e punto della i: 1,2 u
OPT_DX = 0                  # spostamento ottico orizzontale del monogramma (unità di disegno): 0, vedi correzioni-ottiche.md
GAP = {"So": 14, "ol": 22, "li": 26}   # kerning ottico manuale (bordo-bordo): 1,4 u · 2,2 u · 2,6 u

# ======================================================================
# GEOMETRIA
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


def curve(p0, t0, p1, t1, r0, r1):
    """Cubica da p0 (tangente uscente t0) a p1 (tangente entrante t1). Maniglia = r × proiezione della
    corda sulla tangente (con tangenti orizzontali o verticali: r × dx oppure r × dy)."""
    t0, t1 = unit(t0), unit(t1)
    ch = sub(p1, p0)
    l0 = abs(ch[0] * t0[0] + ch[1] * t0[1]) * r0
    l1 = abs(ch[0] * t1[0] + ch[1] * t1[1]) * r1
    return ("C", add(p0, t0, l0), add(p1, t1, -l1), p1)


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
        acc = pathops.op(acc, p, U)
    return acc


def diff(a, *bs):
    for b in bs:
        a = pathops.op(a, b, D)
    return a


def intersect_lines(p, t, q, u):
    """Intersezione delle rette p + a·t e q + b·u."""
    den = t[0] * u[1] - t[1] * u[0]
    a = ((q[0] - p[0]) * u[1] - (q[1] - p[1]) * u[0]) / den
    return add(p, t, a)


def offset_line(P0, P1, r):
    n = lnorm(sub(P1, P0))
    return [add(P0, n, r), add(P1, n, r)]


def offset_cubic(P0, P1, P2, P3, r):
    """Offset approssimato di una cubica (Tiller-Hanson: si sposta il poligono di controllo)."""
    legs = [(P0, P1), (P1, P2), (P2, P3)]
    off = []
    for a, b in legs:
        n = lnorm(sub(b, a))
        off.append((add(a, n, r), add(b, n, r)))
    Q0 = off[0][0]
    Q3 = off[2][1]
    Q1 = intersect_lines(off[0][0], sub(P1, P0), off[1][0], sub(P2, P1))
    Q2 = intersect_lines(off[1][0], sub(P2, P1), off[2][0], sub(P3, P2))
    return [Q0, Q1, Q2, Q3]


# ======================================================================
# LA S
# ======================================================================


def S_nodes(P):
    W, H, ov, Tv, Th = P["W"], P["H"], P["ov"], P["Tv"], P["Th"]
    n = lnorm(P["sd"])
    return dict(
        N1=(P["tl"][0], P["ytl"]),            # terminale basso, esterno
        N2=(P["xb"], -ov),                    # estremo basso (esterno)
        N3=(W, P["yR"]),                      # estremo destro (esterno, fianco basso)
        N4=add(P["C"], n, P["sp"]),           # bordo alto della spina, al centro (flesso)
        N5=(Tv, P["yLi"]),                    # estremo interno sinistro (controforma alta)
        N6=(P["xb"], H + ov - Th),            # estremo interno alto
        N7=(P["th"][0], P["yth"]),            # terminale alto, interno
        N8=(P["th"][1], P["yth"]),            # terminale alto, esterno
        N9=(P["xb"], H + ov),                 # estremo alto (esterno)
        N10=(0, P["yL"]),                     # estremo sinistro (esterno, fianco alto)
        N11=add(P["C"], n, -P["sp"]),         # bordo basso della spina, al centro (flesso)
        N12=(W - Tv, P["yRi"]),               # estremo interno destro (controforma bassa)
        N13=(P["xb"], -ov + Th),              # estremo interno basso
        N14=(P["tl"][1], P["ytl"]),           # terminale basso, interno
    )


def S_outline(P, rnd=True):
    """Contorno della S: un solo contorno esterno (antiorario in y-su), 14 nodi: 10 sugli estremi,
    2 sui flessi della spina, 2 coppie di spigoli dei terminali (che coincidono con N1/N14 e N7/N8)."""
    N = S_nodes(P)
    if rnd:
        N = {k: (round(v[0]), round(v[1])) for k, v in N.items()}
    ro, ri, rs, rsi = P["r_out"], P["r_in"], P["r_sp"], P["r_spi"]
    up, dn, lf, rt = (0, 1), (0, -1), (-1, 0), (1, 0)
    sd = P["sd"]
    back = (-sd[0], -sd[1])
    ops = [
        ("M", N["N1"]),
        curve(N["N1"], dn, N["N2"], rt, ro, ro),
        curve(N["N2"], rt, N["N3"], up, ro, ro),
        curve(N["N3"], up, N["N4"], back, rs, rs),
        curve(N["N4"], back, N["N5"], up, rsi, rsi),
        curve(N["N5"], up, N["N6"], rt, ri, ri),
        curve(N["N6"], rt, N["N7"], dn, ri, ri),
        ("L", N["N8"]),
        curve(N["N8"], up, N["N9"], lf, ro, ro),
        curve(N["N9"], lf, N["N10"], dn, ro, ro),
        curve(N["N10"], dn, N["N11"], sd, rs, rs),
        curve(N["N11"], sd, N["N12"], dn, rsi, rsi),
        curve(N["N12"], dn, N["N13"], lf, ri, ri),
        curve(N["N13"], lf, N["N14"], up, ri, ri),
        ("Z",),
    ]
    if rnd:
        ops = [(o[0],) + tuple((round(q[0]), round(q[1])) for q in o[1:]) for o in ops]
    return build(ops), N


def cut_centerline(P):
    """Linea mediana del taglio. "retta": un segmento S0 → F (passa per C). "curva": S0 → C → F, due
    cubiche con continuità di tangente (variante scartata, tenuta per confronto)."""
    if P.get("cut_mode", "retta") == "retta":
        return [(P["S0"], P["F"])]
    r = P["rc"]
    c1 = curve(P["S0"], P["t0"], P["C"], P["sd"], r[0], r[1])
    c2 = curve(P["C"], P["sd"], P["F"], P["tF"], r[2], r[3])
    return [(P["S0"], c1[1], c1[2], c1[3]), (P["C"], c2[1], c2[2], c2[3])]


def cut_shape(P, x_end):
    """Il taglio: un nastro di larghezza costante k lungo la linea mediana (offset ±k/2), inizio cieco
    squadrato, UNA piega a spigolo vivo in F, poi orizzontale fino a x_end."""
    if "cut_px" in P:
        pts = [(x_end if x is None else x, y) for x, y in P["cut_px"]]
        return poly(pts), [pts]
    h = P["k"] / 2
    cl = cut_centerline(P)
    F = P["F"]
    tF = unit(P.get("tF", (1, 0)))
    sides = {}
    if len(cl[0]) == 2:
        tF = unit(sub(cl[0][1], cl[0][0]))
    for sgn in (+1, -1):
        cubs = [offset_cubic(*c, sgn * h) if len(c) == 4 else offset_line(*c, sgn * h) for c in cl]
        yline = F[1] + sgn * h                     # bordo del tratto orizzontale (+: sopra)
        last = cubs[-1]
        M = intersect_lines(last[-1], tF, (0, yline), (1, 0))
        shift = sub(M, last[-1])
        ahead = shift[0] * tF[0] + shift[1] * tF[1]
        tail = []
        if ahead >= 0:            # lato esterno della piega: prolunga con un segmento
            tail = [("L", M)]
        else:                     # lato interno: accorcia l'ultima cubica fino allo spigolo
            if len(last) == 4:
                last[2] = add(last[2], shift)
            last[-1] = M
        sides[sgn] = (cubs, tail, (x_end, yline))
    up_cubs, up_tail, up_end = sides[+1]
    lo_cubs, lo_tail, lo_end = sides[-1]
    seg = lambda c: ("C", c[1], c[2], c[3]) if len(c) == 4 else ("L", c[-1])  # noqa: E731
    ops = [("M", lo_cubs[0][0])]
    for c in lo_cubs:
        ops.append(seg(c))
    ops += lo_tail + [("L", lo_end), ("L", up_end)]
    # ritorno lungo il bordo superiore, al contrario
    if up_tail:
        ops.append(("L", up_cubs[-1][-1]))
    else:
        ops.append(("L", up_cubs[-1][-1]))
    for c in reversed(up_cubs):
        ops.append(("C", c[2], c[1], c[0]) if len(c) == 4 else ("L", c[0]))
    ops.append(("Z",))
    return build(ops), cl


# ======================================================================
# o, l, i
# ======================================================================


def o_outline(w, xh, Tv, Th, ov, r_out, r_in, x0=0):
    cx, cy = x0 + w / 2, xh / 2
    up, dn, lf, rt = (0, 1), (0, -1), (-1, 0), (1, 0)
    a, b, c, e = (cx, -ov), (x0 + w, cy), (cx, xh + ov), (x0, cy)
    outer = [("M", a), curve(a, rt, b, up, r_out, r_out), curve(b, up, c, lf, r_out, r_out),
             curve(c, lf, e, dn, r_out, r_out), curve(e, dn, a, rt, r_out, r_out), ("Z",)]
    a2, b2 = (cx, -ov + Th), (x0 + w - Tv, cy)
    c2, e2 = (cx, xh + ov - Th), (x0 + Tv, cy)
    inner = [("M", a2), curve(a2, lf, e2, up, r_in, r_in), curve(e2, up, c2, rt, r_in, r_in),
             curve(c2, rt, b2, dn, r_in, r_in), curve(b2, dn, a2, lf, r_in, r_in), ("Z",)]
    return build(outer + inner)


def circle(cx, cy, r, k=0.5523):
    up, dn, lf, rt = (0, 1), (0, -1), (-1, 0), (1, 0)
    a, b, c, e = (cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)
    return build([("M", a), curve(a, rt, b, up, k, k), curve(b, up, c, lf, k, k),
                  curve(c, lf, e, dn, k, k), curve(e, dn, a, rt, k, k), ("Z",)])


# ======================================================================
# COMPOSIZIONI
# ======================================================================


def mark_S(P=MASTER):
    """Monogramma: la S con lo stesso taglio del wordmark (inizio cieco, piega, uscita a destra)."""
    s, nodes = S_outline(P)
    c, cl = cut_shape(P, P["W"] + 20)
    return diff(s, c), nodes, cl


def wordmark(variant="so"):
    """'so': il taglio attraversa S e o (correzione G2 n. 5) — proposta principale.
    'soli': il taglio attraversa S, o, l, i (come lo schizzo F2) — variante di confronto."""
    P = MASTER
    s, _ = S_outline(P)
    xo = P["W"] + GAP["So"]
    o = o_outline(O["w"], XH, O["Tv"], O["Th"], O["ov"], O["r_out"], O["r_in"], x0=xo)
    xl = xo + O["w"] + GAP["ol"]
    l_ = rect(xl, 0, xl + STEM, L_H)
    xi = xl + STEM + GAP["li"]
    i_ = union(rect(xi, 0, xi + STEM, XH), circle(xi + STEM / 2, XH + DOT_GAP + DOT_D / 2, DOT_D / 2))
    x_end = xo + O["w"] + GAP["ol"] // 2 if variant == "so" else xi + STEM + 20
    c, _ = cut_shape(P, x_end)
    return diff(union(s, o, l_, i_), c), dict(xo=xo, xl=xl, xi=xi, x_end=x_end, width=xi + STEM)


# ---------------- varianti small, ridisegnate sulla griglia dei pixel ----------------
# Stessa topologia del master (14 nodi + un taglio con una piega), pendenza 3:4 a 24 e 32 px e 1:2 a 16 px
# (a 16 px la 3:4 consuma troppa altezza: controforme sotto 2 px), parametri propri:
# - fianchi e archi ispessiti rispetto alla riduzione lineare (Tv, Th in px interi);
# - taglio alto 2 px in verticale (1,6 px in perpendicolare a 3:4, 1,79 px a 1:2) invece di 1 u ridotto (0,7-1,3 px);
# - estremo cieco spostato verso il centro (il taglio si accorcia: a queste taglie la parete verso la
#   controforma alta sparirebbe);
# - pareti della spina di almeno 1,5 px ai lati del taglio;
# - piega sulla colonna intera più vicina al centro del fianco destro, orizzontale su due righe intere;
# - estremo cieco verticale (si appoggia a una colonna di pixel) e bordi diagonali a pendenza esatta 3:4
#   con vertici interi (per questo la distanza piega-estremo è un multiplo del passo della pendenza).
# Le quote della S sono riprese dal master in proporzione e arrotondate all'intero; quelle che non tornano
# sono corrette a mano nei dizionari `fix`. Unità = 1 px, y-su, coordinate della S (prima di "off").
SMALL_SPEC = {
    16: dict(off=(2, 0), H=16, W=12, Tv=3, Th=3, wall=1.5, run=2, rise=1, xS=4, fix=dict()),
    24: dict(off=(3, 1), H=22, W=18, Tv=4, Th=4, wall=2.0, run=4, rise=3, xS=8, fix=dict()),
    32: dict(off=(4, 2), H=28, W=24, Tv=5, Th=5, wall=2.5, run=4, rise=3, xS=9, fix=dict()),
}


def small_params(size):
    sp_ = SMALL_SPEC[size]
    H, W, Tv, Th, wall = sp_["H"], sp_["W"], sp_["Tv"], sp_["Th"], sp_["wall"]
    fy, fx = H / MASTER["H"], W / MASTER["W"]
    M = MASTER
    P = dict(M)
    P.update(W=W, H=H, ov=0, Tv=Tv, Th=Th, k=2,
             yR=round(M["yR"] * fy), yL=round(M["yL"] * fy), yLi=round(M["yLi"] * fy),
             yRi=round(M["yRi"] * fy), ytl=round(M["ytl"] * fy), yth=round(M["yth"] * fy),
             tl=(0, Tv), th=(W - Tv, W), xb=round(M["xb"] * fx),
             C=(M["C"][0] * fx, M["C"][1] * fy), off=sp_["off"])
    run, rise = sp_["run"], sp_["rise"]
    P["sd"] = (run, -rise)
    cosa = run / math.hypot(run, rise)
    kv = 2                                       # taglio: 2 px in verticale
    kp = kv * cosa                               # in perpendicolare: 1,6 px (3:4) o 1,79 px (1:2)
    P["sp"] = (kp + 2 * wall) / 2
    P.update(sp_["fix"])
    # piega e taglio a vertici interi
    xF = math.floor(M["F"][0] / M["W"] * W + 0.5)
    yF = math.floor(P["C"][1] - (xF - P["C"][0]) * rise / run + 0.5)
    xS = sp_["xS"]
    assert (xF - xS) % run == 0, "estremo cieco fuori dalla griglia della pendenza"
    m = (xF - xS) // run * rise
    P["cut_px"] = [(xS, yF - 1 + m), (xF, yF - 1), (None, yF - 1), (None, yF + 1), (xF, yF + 1),
                   (xS, yF + 1 + m)]
    P["F"] = (xF, yF)
    P["yR"] = yF
    # la controforma bassa deve restare almeno `wall` sotto il bordo basso del taglio
    lo_at = yF - 1 + (xF - (W - Tv)) * rise / run
    P["yRi"] = min(P["yRi"], math.floor(lo_at - wall))
    return P


SMALL = {s_: small_params(s_) for s_ in SMALL_SPEC}


def mark_small(size):
    P = SMALL[size]
    s, nodes = S_outline(P)
    c, cl = cut_shape(P, P["W"] + 4)
    return transform(diff(s, c), 1, *P["off"]), nodes, cl


# ======================================================================
# PULIZIA, USCITA SVG, LINT
# ======================================================================


def rounded(path, step=1):
    q = pathops.Path()
    pen = q.getPen()
    for verb, pts in path.segments:
        P = [(round(x / step) * step, round(y / step) * step) for x, y in pts]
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


def orient(path):
    """Esterni antiorari, interni orari (y-su): profondità di annidamento per contenimento."""
    cs = list(path.contours)
    out = pathops.Path()
    for i, c in enumerate(cs):
        probe = c.points[0]
        depth = sum(1 for j, o in enumerate(cs) if i != j and o.contains(probe))
        want_cw = depth % 2 == 1
        if c.clockwise != want_cw:
            c.reverse()
        out.addPath(c)
    return out


def drop_degenerate(path):
    """Toglie i segmenti di lunghezza nulla lasciati dall'arrotondamento."""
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
            if not (pts[0] == last and pts[1] == pts[2] == last):
                if pts[-1] != last or len(set(pts)) > 1:
                    pen.curveTo(*pts)
                    last = pts[-1]
        elif verb == "closePath":
            pen.closePath()
    return q


def finish(p):
    """Unione delle sovrapposizioni → arrotondamento all'intero → di nuovo semplificazione e direzioni."""
    p = pathops.simplify(p)
    p = drop_degenerate(rounded(p))
    p = pathops.simplify(p)
    return orient(drop_degenerate(rounded(p)))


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
        elif verb == "qCurveTo":
            parts.append("Q" + " ".join("%s %s" % q for q in P))
        elif verb == "closePath":
            parts.append("Z")
    return "".join(parts)


def write_svg(name, path, w, h, comment, ybase=None):
    """ybase: y (in su) che va a y_svg = 0. Default: h."""
    d = to_d(path, h if ybase is None else ybase)
    txt = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">\n'
           f'<!-- {comment} -->\n'
           f'<path fill="currentColor" d="{d}"/>\n</svg>\n')
    with open(os.path.join(HERE, name), "w") as f:
        f.write(txt)
    return d


def lint(name, path, d):
    nums = re.findall(r"-?\d+(?:\.\d+)?", d)
    nonint = [x for x in nums if "." in x]
    cs = list(path.contours)
    nodes = len(re.findall(r"[MLC]", d))
    dirs = []
    for c in cs:
        probe = c.points[0]
        depth = sum(1 for o in cs if o is not c and o.contains(probe))
        ok = c.clockwise == (depth % 2 == 1)
        dirs.append(ok)
    return (f"{name}: path=1 contorni={len(cs)} nodi={nodes} chiusi={'sì' if d.count('M') == d.count('Z') else 'NO'} "
            f"direzioni={'ok' if all(dirs) else 'NO'} coordinate non intere={len(nonint)} "
            f"stroke/mask/clipPath={'no' if 'stroke' not in d else 'SÌ'}")


# ======================================================================
# MAIN
# ======================================================================
# ======================================================================
# FOGLIO DI VERIFICA (sheet.html → sheet.png)
# ======================================================================


def dm_sans_S_d(MX, MY):
    """Contorno della S di DM Sans 900 (solo riferimento visivo, in trasparenza nel foglio).
    Scala: altezza delle maiuscole 700 → H = 180; centrata sul centro della S del master."""
    try:
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
        tt = TTFont(os.path.join(FONTS, "DMSans.ttf"))
        tt = instancer.instantiateVariableFont(tt, {"wght": 900, "opsz": 40})
        gs = tt.getGlyphSet()
        g = tt.getBestCmap()[ord("S")]
        s = MASTER["H"] / tt["OS/2"].sCapHeight
        cx_font = (25 + 544.9) / 2
        dx = MX + MASTER["C"][0] - cx_font * s
        pen = SVGPathPen(gs, ntos=lambda v: "%.1f" % v)
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, dx, 240 - MY)))
        return pen.getCommands()
    except Exception:
        return ""


def _inline(name, cls="", style=""):
    txt = open(os.path.join(HERE, name)).read()
    txt = re.sub(r"<!--.*?-->\n?", "", txt)
    return txt.replace("<svg ", f'<svg class="{cls}" style="{style}" ', 1)


def sheet(MX, MY):
    P = MASTER
    N = S_nodes(P)
    T = lambda p: (p[0] + MX, 240 - (p[1] + MY))  # noqa: E731  S (y-su) → mark.svg
    mark_d = re.search(r' d="([^"]+)"', open(os.path.join(HERE, "mark.svg")).read()).group(1)
    g = []
    # griglia in u
    for i in range(0, 241, 10):
        w = 0.6 if i % 60 == 0 else 0.25
        g.append(f'<line x1="{i}" y1="0" x2="{i}" y2="240" stroke="#c9ced6" stroke-width="{w}"/>')
        g.append(f'<line x1="0" y1="{i}" x2="240" y2="{i}" stroke="#c9ced6" stroke-width="{w}"/>')
    for i in range(0, 25, 2):
        g.append(f'<text x="{i*10+0.8}" y="238" class="gl">{i}</text>')
        g.append(f'<text x="0.8" y="{240 - i*10 - 0.8}" class="gl">{i}</text>')
    # linee di riferimento (y-su della S)
    refs = [(0, "linea di base"), (P["H"], "H 18 u"), (-P["ov"], ""), (P["H"] + P["ov"], "+0,3"),
            (XH, "x 13 u"), (P["F"][1], "piega 5,1 u"),
            (P["ytl"], "term. 6 u")]
    for y, lab in refs:
        Y = 240 - (y + MY)
        g.append(f'<line x1="0" y1="{Y}" x2="240" y2="{Y}" stroke="#2f6fde" stroke-width="0.4" stroke-dasharray="2 1.5"/>')
        if lab:
            g.append(f'<text x="{MX + P["W"] + 3}" y="{Y - 0.8}" class="lb">{lab}</text>')
    ghost = dm_sans_S_d(MX, MY)
    g.append(f'<path d="{mark_d}" fill="#111" fill-opacity="0.88"/>')
    if ghost:
        g.append(f'<path d="{ghost}" fill="none" stroke="#e0313b" stroke-width="0.7" stroke-dasharray="2.2 1.4"/>')
    # linea mediana del taglio e punti S0, C, F
    a, c, f = T(P["S0"]), T(P["C"]), T(P["F"])
    g.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{f[0]}" y2="{f[1]}" stroke="#ffb000" stroke-width="0.6" stroke-dasharray="1.5 1"/>')
    g.append(f'<line x1="{f[0]}" y1="{f[1]}" x2="{MX + P["W"] + 2}" y2="{f[1]}" stroke="#ffb000" stroke-width="0.6" stroke-dasharray="1.5 1"/>')
    for p, lab in ((a, "S0"), (c, "C"), (f, "F")):
        g.append(f'<circle cx="{p[0]}" cy="{p[1]}" r="1.4" fill="#ffb000"/>'
                 f'<text x="{p[0] + 2}" y="{p[1] - 2}" class="nd" fill="#ffb000">{lab}</text>')
    # nodi della S
    for k, v in N.items():
        x, y = T((round(v[0]), round(v[1])))
        g.append(f'<rect x="{x-1.1}" y="{y-1.1}" width="2.2" height="2.2" fill="#fff" stroke="#2f6fde" stroke-width="0.5"/>'
                 f'<text x="{x + 1.6}" y="{y + 3.6}" class="nd">{k}</text>')
    # quote
    def dim(x1, y1, x2, y2, lab, dx=0, dy=0):
        X1, Y1 = T((x1, y1))
        X2, Y2 = T((x2, y2))
        g.append(f'<line x1="{X1}" y1="{Y1}" x2="{X2}" y2="{Y2}" stroke="#0a8f5a" stroke-width="0.6" '
                 f'marker-start="url(#ar)" marker-end="url(#ar)"/>'
                 f'<text x="{(X1+X2)/2 + dx}" y="{(Y1+Y2)/2 + dy}" class="dm">{lab}</text>')
    dim(0, P["yL"] - 8, P["Tv"], P["yL"] - 8, "Tv 4 u", -6, -1.5)
    dim(P["xb"] + 6, P["H"] + P["ov"], P["xb"] + 6, P["H"] + P["ov"] - P["Th"], "Th 3,4 u", 1.5, 1)
    dim(P["xb"] - 6, -P["ov"], P["xb"] - 6, -P["ov"] + P["Th"], "Th", -6, 1)
    dim(0, -9, P["W"], -9, "W 14 u", 14, -1.2)
    n = lnorm(P["sd"])
    p1, p2 = add(P["C"], n, P["sp"]), add(P["C"], n, -P["sp"])
    dim(p1[0], p1[1], p2[0], p2[1], "spina 5 u = 2 + 1 + 2", 4, 6)
    dim(P["W"] - P["Tv"], P["F"][1] + 14, P["W"], P["F"][1] + 14, "Tv", -2, -1.5)
    grid_svg = ('<svg viewBox="0 0 240 240" class="grid">'
                '<defs><marker id="ar" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="4" markerHeight="4" orient="auto-start-reverse">'
                '<path d="M0 0 L6 3 L0 6 z" fill="#0a8f5a"/></marker></defs>' + "".join(g) + '</svg>')

    # wordmark: griglia e spaziature
    w_txt = open(os.path.join(HERE, "wordmark.svg")).read()
    w_d = re.search(r' d="([^"]+)"', w_txt).group(1)
    wvb = re.search(r'viewBox="0 0 (\d+) (\d+)"', w_txt)
    WW, WH = int(wvb.group(1)), int(wvb.group(2))
    top = XH + DOT_GAP + DOT_D
    gw = []
    for i in range(0, WW + 1, 10):
        gw.append(f'<line x1="{i}" y1="-12" x2="{i}" y2="{WH}" stroke="#c9ced6" stroke-width="{0.6 if i % 50 == 0 else 0.25}"/>')
    for i in range(0, WH + 1, 10):
        Y = top - (i - 0)
        gw.append(f'<line x1="0" y1="{top - i}" x2="{WW}" y2="{top - i}" stroke="#c9ced6" stroke-width="0.25"/>')
    for y, lab in ((0, "base"), (XH, "x 13 u"), (P["H"], "H 18 u"), (L_H, "l 18,6 u"), (P["F"][1], "taglio 4,6-5,6 u")):
        gw.append(f'<line x1="0" y1="{top - y}" x2="{WW}" y2="{top - y}" stroke="#2f6fde" stroke-width="0.5" stroke-dasharray="2 1.5"/>'
                  f'<text x="{WW + 2}" y="{top - y + 2}" class="lb">{lab}</text>')
    gw.append(f'<path d="{w_d}" fill="#111" fill-opacity="0.88"/>')
    xo = P["W"] + GAP["So"]
    xl = xo + O["w"] + GAP["ol"]
    xi = xl + STEM + GAP["li"]
    for x0, x1, lab in ((P["W"], xo, "1,4 u"), (xo + O["w"], xl, "2,2 u"), (xl + STEM, xi, "2,6 u")):
        gw.append(f'<line x1="{x0}" y1="{top + 8}" x2="{x1}" y2="{top + 8}" stroke="#0a8f5a" stroke-width="0.8" marker-start="url(#ar)" marker-end="url(#ar)"/>'
                  f'<text x="{x0 - 2}" y="{top + 17}" class="dm">{lab}</text>')
    wgrid = (f'<svg viewBox="-2 -14 {WW + 70} {WH + 36}" class="wgrid">'
             '<defs><marker id="ar2" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="4" markerHeight="4" orient="auto-start-reverse">'
             '<path d="M0 0 L6 3 L0 6 z" fill="#0a8f5a"/></marker></defs>' + "".join(gw).replace("url(#ar)", "url(#ar2)") + '</svg>')

    svgs = {k: _inline(k) for k in ("wordmark.svg", "wordmark-variante-oli.svg", "mark.svg", "mark-small-16.svg",
                                    "mark-small-24.svg", "mark-small-32.svg", "appicon-1024.svg", "lockup.svg",
                                    "lockup-verticale.svg")}
    small_js = {n: open(os.path.join(HERE, f"mark-small-{n}.svg")).read() for n in (16, 24, 32)}
    mark_js = open(os.path.join(HERE, "mark.svg")).read()

    def theme_block(cls):
        S = lambda k, st: _inline(k, "", st)  # noqa: E731
        return f'''
<div class="panel {cls}">
  <h3>{'nero su bianco' if cls == 'light' else 'bianco su nero'}</h3>
  <div class="row"><span class="cap">wordmark 48 px</span>{S("wordmark.svg", "height:48px")}
     <span class="cap">20 px</span>{S("wordmark.svg", "height:20px")}</div>
  <div class="row"><span class="cap">variante taglio su S, o, l, i — 48 / 20 px</span>{S("wordmark-variante-oli.svg", "height:48px")}
     {S("wordmark-variante-oli.svg", "height:20px")}</div>
  <div class="row"><span class="cap">monogramma (master) 96 / 32 / 16 px</span>{S("mark.svg", "width:96px")}{S("mark.svg", "width:32px")}{S("mark.svg", "width:16px")}
     <span class="cap">small 32 / 24 / 16 px al 100 %</span>{S("mark-small-32.svg", "width:32px")}{S("mark-small-24.svg", "width:24px")}{S("mark-small-16.svg", "width:16px")}</div>
  <div class="row px" data-bg="{'#ffffff' if cls == 'light' else '#000000'}" data-fg="{'#000000' if cls == 'light' else '#ffffff'}"><span class="cap">small ×8 (raster reale del browser, griglia dei pixel)</span></div>
  <div class="row"><span class="cap">avatar, maschera circolare 160 / 80 / 40</span>
     <span class="av" style="width:160px;height:160px">{S("mark.svg", "width:160px")}</span>
     <span class="av" style="width:80px;height:80px">{S("mark.svg", "width:80px")}</span>
     <span class="av" style="width:40px;height:40px">{S("mark.svg", "width:40px")}</span>
     <span class="cap">quadrata 80 / 40</span>
     <span class="avq" style="width:80px;height:80px">{S("mark.svg", "width:80px")}</span>
     <span class="avq" style="width:40px;height:40px">{S("mark.svg", "width:40px")}</span></div>
  <div class="row"><span class="cap">lockup orizzontale (h 64 / 28 px)</span>{S("lockup.svg", "height:64px")}{S("lockup.svg", "height:28px")}
     <span class="cap">verticale (h 140)</span>{S("lockup-verticale.svg", "height:140px")}</div>
</div>'''

    icon_over = ('<svg viewBox="0 0 1024 1024" style="position:absolute;left:0;top:0;width:256px;height:256px">'
                 '<rect x="199.5" y="199.5" width="625" height="625" fill="none" stroke="#ffb000" stroke-width="6" stroke-dasharray="20 12"/>'
                 '<circle cx="512" cy="512" r="409.6" fill="none" stroke="#e0313b" stroke-width="6" stroke-dasharray="20 12"/></svg>')
    html = f'''<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Crasi master base</title>
<style>
:root{{--ink:#111;--paper:#fff;--muted:#5b6270}}
body{{margin:0;padding:24px 28px;background:var(--paper);color:var(--ink);font:13px/1.45 -apple-system,Helvetica,Arial,sans-serif;width:1500px}}
h1{{font-size:20px;margin:0 0 2px}} h2{{font-size:15px;margin:22px 0 8px;border-top:1px solid #ddd;padding-top:12px}} h3{{font-size:12px;margin:0 0 8px;color:inherit;opacity:.7;font-weight:600}}
.note{{color:var(--muted);max-width:1180px;margin:2px 0}}
.flex{{display:flex;gap:28px;align-items:flex-start}}
.grid{{width:620px;height:620px;background:#fff;border:1px solid #ccc}}
.wgrid{{width:820px;background:#fff;border:1px solid #ccc}}
.gl{{font-size:3.2px;fill:#8a919c}} .lb{{font-size:4.6px;fill:#2f6fde}} .nd{{font-size:3.6px;fill:#2f6fde;font-weight:600}} .dm{{font-size:4.6px;fill:#0a8f5a;font-weight:600}}
.wgrid .lb{{font-size:7px}} .wgrid .dm{{font-size:7.5px}}
table{{border-collapse:collapse;font-size:12px}} td,th{{border-bottom:1px solid #e3e3e3;padding:3px 8px;text-align:left;vertical-align:top}}
.panel{{padding:16px 18px;border-radius:6px;flex:1}}
.panel.light{{background:#fff;color:#000;border:1px solid #ddd}} .panel.dark{{background:#000;color:#fff}}
.row{{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:10px 0}}
.cap{{font-size:11px;opacity:.65}}
.av{{display:inline-flex;border-radius:50%;overflow:hidden;align-items:center;justify-content:center;outline:1px dashed rgba(128,128,128,.6)}}
.avq{{display:inline-flex;border-radius:12%;overflow:hidden;outline:1px dashed rgba(128,128,128,.6)}}
.light .av,.light .avq{{background:#fff}} .dark .av,.dark .avq{{background:#000}}
canvas{{image-rendering:pixelated}}
.icons{{display:flex;gap:18px;align-items:flex-end}}
.ic{{position:relative;width:256px;height:256px}}
.ic svg{{width:256px;height:256px;color:#000}}
.rr{{overflow:hidden;border-radius:22.4%}} .rc{{overflow:hidden;border-radius:50%}}
</style></head><body>
<h1>soli — candidato A · D5-05 «Crasi» · base di costruzione F3</h1>
<p class="note"><b>Base di costruzione, non master definitivo.</b> Il master finale lo rifinisce a mano l'autore, nodo per nodo
(brief §E). Tutti i tracciati nascono da <code>_build.py</code> (parametri e nodi espliciti, nessun ricalco). Solo nero; il colore è F5.
Unità <b>u = 1/24 del lato del monogramma</b> (= 10 unità di disegno nel master).</p>

<h2>1 · Griglia di costruzione del monogramma (24 × 24 u)</h2>
<div class="flex">{grid_svg}
<div><table>
<tr><th>misura</th><th>u</th><th>nota</th></tr>
<tr><td>lato del monogramma</td><td>24</td><td>viewBox 240</td></tr>
<tr><td>S: larghezza × altezza</td><td>14 × 18 (+0,3 overshoot)</td><td>margini 5 / 5 · 2,7 / 2,7</td></tr>
<tr><td>fianchi (Tv)</td><td>4</td><td></td></tr>
<tr><td>archi sopra/sotto (Th)</td><td>3,4</td><td>85 % di Tv</td></tr>
<tr><td>spina (perpendicolare)</td><td>5 = 2 + 1 + 2</td><td>pendenza al centro 3:4</td></tr>
<tr><td>taglio k</td><td>1</td><td>retto, 3:4, da S0 a F (11 u), poi orizzontale</td></tr>
<tr><td>pareti ai lati del taglio</td><td>≥ 1,25 (2 al centro)</td><td>misurate da <code>_build.py</code></td></tr>
<tr><td>S0 inizio cieco</td><td>(3,4 ; 11,7)</td><td>3 u dal bordo sinistro: non attraversa la S</td></tr>
<tr><td>F piega</td><td>(12,2 ; 5,1)</td><td>centro del fianco destro</td></tr>
<tr><td>terminale alto</td><td>13 = altezza x</td><td>la S chiude sulla linea di «oli»</td></tr>
<tr><td>terminale basso</td><td>6</td><td></td></tr>
</table>
<p class="note" style="max-width:520px;margin-top:10px">Nero pieno: base del monogramma. <span style="color:#e0313b">Tratteggio rosso</span>: S di DM Sans 900
(carattere di partenza) alla stessa altezza, per vedere cosa è cambiato. <span style="color:#2f6fde">Quadratini blu</span>: i 14 nodi della S prima del
taglio (N1-N14). <span style="color:#b07a00">Giallo</span>: linea mediana del taglio (S0 → C → F → uscita). <span style="color:#0a8f5a">Verde</span>: quote.</p></div>
</div>

<h2>2 · Wordmark: griglia e kerning ottico (u)</h2>
{wgrid}
<p class="note">Spazi bordo-bordo: S|o 1,4 u (il taglio deve restare leggibile come una linea sola anche nello spazio), o|l 2,2 u (tondo-dritto),
l|i 2,6 u (dritto-dritto). Il taglio attraversa S e o e finisce nello spazio o|l.</p>

<h2>3 · Taglie d'uso, nero su bianco e bianco su nero</h2>
<div class="flex">{theme_block("light")}{theme_block("dark")}</div>

<h2>4 · App icon 1024 (vista a 256), zona sicura 61 % e cerchio 40 %, maschere</h2>
<div class="icons">
<div class="ic">{svgs["appicon-1024.svg"]}{icon_over}</div>
<div><div class="rr" style="width:128px;height:128px">{_inline("appicon-1024.svg", "", "width:128px;height:128px")}</div><span class="cap">128 arrotondata</span></div>
<div><div class="rr" style="width:64px;height:64px">{_inline("appicon-1024.svg", "", "width:64px;height:64px")}</div><span class="cap">64</span></div>
<div><div class="rr" style="width:48px;height:48px">{_inline("appicon-1024.svg", "", "width:48px;height:48px")}</div><span class="cap">48</span></div>
<div><div class="rc" style="width:128px;height:128px">{_inline("appicon-1024.svg", "", "width:128px;height:128px")}</div><span class="cap">128 cerchio</span></div>
<div><div class="rc" style="width:64px;height:64px">{_inline("appicon-1024.svg", "", "width:64px;height:64px")}</div><span class="cap">64 cerchio</span></div>
<div><div class="rc" style="width:48px;height:48px">{_inline("appicon-1024.svg", "", "width:48px;height:48px")}</div><span class="cap">48 cerchio</span></div>
</div>
<p class="note"><span style="color:#b07a00">Quadrato tratteggiato</span>: zona sicura 61 % (625 px). <span style="color:#e0313b">Cerchio</span>: raggio 40 % (410 px).
Verifica numerica in <code>lint.txt</code>.</p>

<script>
const SM = {json.dumps(small_js)};
document.querySelectorAll('.row.px').forEach(row => {{
  const bg = row.dataset.bg, fg = row.dataset.fg;
  for (const n of [16, 24, 32]) {{
    const t = SM[n].replace('currentColor', fg);
    const img = new Image();
    img.onload = () => {{
      const c = document.createElement('canvas'); c.width = n; c.height = n;
      const x = c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, n, n); x.drawImage(img, 0, 0, n, n);
      const z = 8, b = document.createElement('canvas'); b.width = n * z; b.height = n * z;
      const y = b.getContext('2d'); y.imageSmoothingEnabled = false; y.drawImage(c, 0, 0, n * z, n * z);
      y.strokeStyle = 'rgba(128,128,128,.45)'; y.lineWidth = 1;
      for (let i = 0; i <= n; i++) {{ y.beginPath(); y.moveTo(i * z + .5, 0); y.lineTo(i * z + .5, n * z); y.stroke();
        y.beginPath(); y.moveTo(0, i * z + .5); y.lineTo(n * z, i * z + .5); y.stroke(); }}
      const w = document.createElement('span'); w.style.display = 'inline-flex'; w.style.flexDirection = 'column'; w.style.gap = '3px';
      w.appendChild(b); const l = document.createElement('span'); l.className = 'cap'; l.textContent = n + ' px ×8'; w.appendChild(l);
      row.appendChild(w);
    }};
    img.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(t)));
  }}
}});
</script>
</body></html>
'''
    with open(os.path.join(HERE, "sheet.html"), "w") as fh:
        fh.write(html)


LOG = []


def main():
    P = MASTER
    W, Hs = P["W"], P["H"] + 2 * P["ov"]

    # --- monogramma: quadrato 24 u = 240. S 14 × 18,6 u, centrata (centratura ottica: vedi correzioni-ottiche.md §4)
    m, nodes, cl = mark_S()
    MX, MY = (240 - W) // 2 + OPT_DX, (240 - Hs) // 2 + P["ov"]   # 50, 30
    mk = finish(transform(m, 1, MX, MY))
    d = write_svg("mark.svg", mk, 240, 240,
                  "soli — monogramma, candidato A D5-05 «Crasi». BASE DI COSTRUZIONE F3, non master definitivo: "
                  "va rifinita a mano (brief §E). Griglia: 1 u = 10, lato = 24 u.")
    LOG.append(lint("mark.svg", mk, d))

    # --- wordmark: viewBox da -0,3 u (overshoot basso) alla cima del punto della i
    top = XH + DOT_GAP + DOT_D           # 186
    Hvb = top + P["ov"]                  # 189
    words = {}
    for var, fname, what in (("so", "wordmark.svg", "taglio su S e o (proposta principale)"),
                             ("soli", "wordmark-variante-oli.svg", "taglio su S, o, l, i (variante di confronto)")):
        w, info = wordmark(var)
        w = finish(w)
        d = write_svg(fname, w, info["width"], Hvb,
                      f"soli — wordmark, {what}, candidato A D5-05. BASE DI COSTRUZIONE F3, non master "
                      "definitivo (brief §E). 1 u = 10.", ybase=top)
        LOG.append(lint(fname, w, d))
        words[var] = (w, info)

    # --- varianti small
    for size in (16, 24, 32):
        g, nds, cl_s = mark_small(size)
        g = finish(g)
        d = write_svg(f"mark-small-{size}.svg", g, size, size,
                      f"soli — monogramma small {size} px, ridisegnato sulla griglia dei pixel (non ridotto). "
                      "BASE DI COSTRUZIONE F3.")
        LOG.append(lint(f"mark-small-{size}.svg", g, d))

    # --- app icon 1024: quadrato a vivo con la S in negativo. Scala 3 → 1 u = 30 px
    s3 = 3
    ax = (1024 - W * s3) // 2 + OPT_DX * s3
    ay = (1024 - Hs * s3) // 2 + P["ov"] * s3
    S_icon = finish(transform(finish(m), s3, ax, ay))
    icon = finish(diff(rect(0, 0, 1024, 1024), S_icon))
    d = write_svg("appicon-1024.svg", icon, 1024, 1024,
                  "soli — app icon 1024, quadrato a vivo (la maschera la applica la piattaforma), S in negativo. "
                  "1 u = 30 px. BASE DI COSTRUZIONE F3.")
    LOG.append(lint("appicon-1024.svg", icon, d))
    bx0, by0, bx1, by1 = S_icon.bounds
    # distanza massima dal centro: campionamento fine delle curve
    maxr = 0.0
    from fontTools.pens.basePen import BasePen

    class _Far(BasePen):
        def __init__(self):
            super().__init__(None)
            self.m = 0.0

        def _pt(self, p):
            self.m = max(self.m, math.hypot(p[0] - 512, p[1] - 512))

        def _moveTo(self, p):
            self._pt(p)
            self.cur = p

        def _lineTo(self, p):
            self._pt(p)
            self.cur = p

        def _curveToOne(self, a, b, c):
            p0 = self.cur
            for i in range(1, 41):
                t = i / 40
                x = (1-t)**3*p0[0] + 3*(1-t)**2*t*a[0] + 3*(1-t)*t*t*b[0] + t**3*c[0]
                y = (1-t)**3*p0[1] + 3*(1-t)**2*t*a[1] + 3*(1-t)*t*t*b[1] + t**3*c[1]
                self._pt((x, y))
            self.cur = c

    fp = _Far()
    S_icon.draw(fp)
    maxr = fp.m
    LOG.append(f"appicon: S = {bx1-bx0:.0f} × {by1-by0:.0f} px (x {bx0:.0f}-{bx1:.0f}, y {by0:.0f}-{by1:.0f}); "
               f"quadrato sicuro 61 % = 625 px (bordo a 200 px): margini S {bx0:.0f}/{1024-bx1:.0f}/{by0:.0f}/{1024-by1:.0f} px; "
               f"punto più lontano dal centro = {maxr:.0f} px ≤ cerchio 40 % = 410 px: {'sì' if maxr <= 409.6 else 'NO'}")

    # --- lockup orizzontale: monogramma 1,5× + wordmark; coordinate ×2 (wordmark) e ×3 (monogramma)
    w, info = words["so"]
    gap_u = 4
    mS = finish(m)
    m_base = P["H"] - (P["H"] * 3) // 2            # centri verticali allineati (metà di H)
    mk_t = transform(mS, 3, 0, m_base)
    wx = W * 3 + gap_u * U_ * 2
    lock = finish(union(mk_t, transform(w, 2, wx, 0)))
    lx0, ly0, lx1, ly1 = lock.bounds
    lock = finish(transform(lock, 1, -lx0, -ly0))
    d = write_svg("lockup.svg", lock, int(lx1 - lx0), int(ly1 - ly0),
                  "soli — lockup orizzontale: monogramma (1,5× il wordmark) + wordmark, spazio 4 u del wordmark. "
                  "BASE DI COSTRUZIONE F3.")
    LOG.append(lint("lockup.svg", lock, d))

    # --- lockup verticale: monogramma 1,5× sopra, wordmark sotto, spazio 3 u
    ww = info["width"] * 2
    tot_w = max(ww, W * 3)
    wd_v = transform(w, 2, (tot_w - ww) // 2, 0)
    mk_v = transform(mS, 3, (tot_w - W * 3) // 2, top * 2 + gap_u * U_ * 2 + P["ov"] * 3)  # spazio 4 u
    lockv = finish(union(mk_v, wd_v))
    vx0, vy0, vx1, vy1 = lockv.bounds
    lockv = finish(transform(lockv, 1, 0, -vy0))
    d = write_svg("lockup-verticale.svg", lockv, int(tot_w), int(vy1 - vy0),
                  "soli — lockup verticale: monogramma (1,5×) sopra, wordmark sotto, spazio 4 u. BASE DI COSTRUZIONE F3.")
    LOG.append(lint("lockup-verticale.svg", lockv, d))

    # --- misure di controllo del taglio
    LOG.append("nodi S master (y-su, u×10): " + ", ".join(
        f"{k}=({v[0]:.0f},{v[1]:.0f})" for k, v in nodes.items()))
    LOG.append("linea mediana del taglio master: " + " | ".join(
        " ".join(f"({x:.1f},{y:.1f})" for x, y in c) for c in cl))
    sheet(MX, MY)
    with open(os.path.join(HERE, "lint.txt"), "w") as f:
        f.write("\n".join(LOG) + "\n")
    print("\n".join(LOG))


if __name__ == "__main__":
    main()
