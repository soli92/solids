#!/usr/bin/env python3
"""Candidato A2-piega, RIFINITURA F3 (brief v1.3 §E.1: rifinitura delegata ad agenti, master/RIFINITURA.md §2).

Parte dalla base `giro2/A2-piega` (giro2/_build.py) e corregge i punti di RIFINITURA.md §2 (motivi in note.md):
  1. flessi della spina: il flesso cade SUL nodo N4 / N11 (curvatura nulla da entrambi i lati), nessun cambio
     di segno dentro le cubiche. Con la tangente 3:4 non è possibile (note.md §1): pendenza 2:5;
  2. spalla sopra il taglio (N3b→N4): curvatura che sale e poi scende, nessun labbro;
  3. continuità di curvatura (G2 a meno dell'arrotondamento all'intero) in N2, N5, N6, N9, N10, N12, N13;
  4. piega a mitra ed estremo cieco perpendicolare, coordinate intere esatte (vettori 3-4-5);
  5. small 16/24/32 ridisegnate; 6. lockup; 7. wordmark piccolo e app icon piccola.

Coordinate di costruzione: y verso l'alto. S: x 0..140, y −3..183 (master: 1 u = 10 unità).
In uscita la y si ribalta; tutti i punti (nodi e maniglie) sono interi.

Uso: <venv>/bin/python -I _build.py            scrive tutti i file di rifinito/, lint.txt e sheet.html
     <venv>/bin/python -I _build.py --cerca    rifà la ricerca delle maniglie (stampa, non scrive)
"""
import math
import os
import re
import sys

import pathops

HERE = os.path.dirname(os.path.abspath(__file__))
GIRO2 = os.path.join(os.path.dirname(HERE), "giro2")
FONTS = os.environ.get(
    "LOGO_FONTS",
    "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/"
    "2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts",
)
DIFF, UNION = pathops.PathOp.DIFFERENCE, pathops.PathOp.UNION
LOG = []
UP, DN, LF, RT = (0, 1), (0, -1), (-1, 0), (1, 0)


# ======================================================================
# GEOMETRIA DI BASE
# ======================================================================
def add(a, b, s=1.0):
    return (a[0] + b[0] * s, a[1] + b[1] * s)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def unit(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def bez(c, t):
    a, b, d, e = c
    mt = 1 - t
    return tuple(mt**3 * a[i] + 3 * mt * mt * t * b[i] + 3 * mt * t * t * d[i] + t**3 * e[i] for i in (0, 1))


def dbez(c, t):
    a, b, d, e = c
    mt = 1 - t
    return tuple(3 * mt * mt * (b[i] - a[i]) + 6 * mt * t * (d[i] - b[i]) + 3 * t * t * (e[i] - d[i]) for i in (0, 1))


def kappa(c, t):
    """Curvatura con segno (positiva = svolta a sinistra nel sistema y-su)."""
    a, b, d, e = c
    mt = 1 - t
    v = dbez(c, t)
    w = [6 * mt * (d[i] - 2 * b[i] + a[i]) + 6 * t * (e[i] - 2 * d[i] + b[i]) for i in (0, 1)]
    n = math.hypot(*v)
    return (v[0] * w[1] - v[1] * w[0]) / max(n, 1e-9) ** 3


def k_flips(c, n=200, rel=0.02):
    """Cambi di segno della curvatura DENTRO la cubica. Tolleranza: |κ| < 2 % del massimo della cubica
    conta come zero (serve per il flesso sul nodo, dove κ → 0)."""
    ks = [kappa(c, j / n) for j in range(1, n)]
    big = max(abs(k) for k in ks) or 1
    nz = [1 if k > 0 else -1 for k in ks if abs(k) > rel * big]
    return sum(1 for a_, b_ in zip(nz, nz[1:]) if a_ != b_)


def k_peaks(c, n=200, rel=0.15):
    ak = [abs(kappa(c, j / n)) for j in range(n + 1)]
    big = max(ak) or 1
    return sum(1 for j in range(1, n) if ak[j] > ak[j - 1] and ak[j] > ak[j + 1] and ak[j] > rel * big)


def fairness(c, n=80):
    """Energia di variazione della curvatura ∫(dκ/ds)² ds (più bassa = curva più «tesa»)."""
    pts = [bez(c, j / n) for j in range(n + 1)]
    ks = [kappa(c, j / n) for j in range(n + 1)]
    e = 0.0
    for j in range(1, n + 1):
        ds = math.dist(pts[j], pts[j - 1])
        if ds > 1e-9:
            e += ((ks[j] - ks[j - 1]) / ds) ** 2 * ds
    return e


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


def transform(p, s=1, dx=0, dy=0, sy=None):
    sy = s if sy is None else sy
    q = pathops.Path()
    pen = q.getPen()
    for verb, pts in p.segments:
        P = [(x * s + dx, y * sy + dy) for x, y in pts]
        getattr(pen, verb)(*P)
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


# ======================================================================
# LA S RIFINITA
# ======================================================================
# Nodi fissi (come giro 2): estremi e terminali. Ragioni delle misure in giro2/costruzione.md §3.1.
# Cambiano solo: N5 (40;137, era 130), N12 (100;46, era 48), N4 e N11 (sui nuovi bordi della spina a 2:5).
#
# SPINA. Il flesso sta sul nodo (N4, N11) se la maniglia «lontana» (quella dell'estremo) giace sulla tangente
# del flesso: allora κ = 0 in N4 da entrambi i lati e la curvatura non cambia segno dentro le due cubiche.
# Con nodi estremi a maniglia verticale la maniglia lontana è l'intersezione X fra la tangente del flesso e la
# verticale dell'estremo, e deve stare DAVANTI all'estremo. Per il bordo alto della spina (da N3b a N5) la
# retta 3:4 incrocia x = 140 a y = 62,5, cioè SOTTO N3b (65): nessuna maniglia verticale verso l'alto la
# raggiunge. In generale serve pendenza < (yN5 − yN3b)/100 = 0,65-0,72; con maniglie non degeneri (≥ 1 u)
# serve ≤ 0,45. Scelta: 2:5 (21,8°), bordi della spina paralleli, spessore perpendicolare 4,0 u.
SPINE_DIR = (5, 2)          # vettore intero della pendenza 2:5 (passo sul reticolo intero)
GEO = dict(
    yX=83,                  # bordo alto della spina: incrocia x = 140 a y = 83 (maniglia di N3b: 1,8 u)
    sU=9,                   # N4 = X + 9·(−5, 2) = (95 ; 101)
    gap=43,                 # distanza verticale fra i bordi: 43 → 39,9 perpendicolare (= Tv 4 u)
    sL=13,                  # N11 = Y + 13·(5, −2) = (65 ; 70), Y = (0 ; 96)
    yLi=135,                # estremo interno sinistro N5 (giro 2: 130); X' = (40 ; 123), maniglia 1,2 u
    yRi=46,                 # estremo interno destro N12 (giro 2: 48); Y' = (100 ; 56), maniglia 1,0 u
)
# Maniglie intere (lunghezze, unità di disegno). Archi esterni: tensioni 0,58 del giro 2 (non segnalati).
# Il resto da `cerca()`: minimo di (salti di curvatura)² + energia di variazione della curvatura + curvatura
# massima delle controforme (fondi tondi, non a cuneo), con il vincolo «massimo di κ della spalla non sul
# nodo N3b». Poi controllato a occhio sul pettine (sheet §1) fra cinque candidati (note.md §1).
HANDLES = dict(
    hN1=31, hN2a=39, hN2b=41, hN3a=31, hN8u=31, hN9r=39, hN9l=41, hN10u=30,          # archi esterni (fissi)
    hN5u=9, hN6l=21, hN6r=20, hN7u=9,                                               # controforma alta
    hN12d=11, hN13r=18, hN13l=20, hN14d=9,                                          # controforma bassa
    jU=7, iU=8, jL=5, iL=5,                                                         # spina: passi di (5, 2)
)
BOWL_KEYS = ("hN1", "hN2a", "hN2b", "hN3a", "hN8u", "hN9r", "hN9l", "hN10u")


def S_curves(G=GEO, H=HANDLES):
    a, b = G.get("dir", SPINE_DIR)
    up = (-a, b)                                   # percorrenza N3b → N4 → N5
    dn = (a, -b)                                   # percorrenza N10 → N11 → N12
    X = (140, G["yX"])
    Xp = (40, G["yX"] + 100 * b / a)               # (40 ; yX + 40) per 2:5
    yY = round(G["yX"] + 140 * b / a - G["gap"])
    Y = (0, yY)
    Yp = (100, yY - 100 * b / a)                   # (100 ; yY − 40) per 2:5
    N = dict(N1=(2, 50), N2=(70, -3), N3a=(140, 50), N3b=(140, 65), N4=add(X, up, G["sU"]), N5=(40, G["yLi"]),
             N6=(70, 149), N7=(96, 130), N8=(138, 130), N9=(70, 183), N10=(0, 131), N11=add(Y, dn, G["sL"]),
             N12=(100, G["yRi"]), N13=(70, 31), N14=(44, 50))
    h = H
    C = {}
    C["N1-N2"] = (N["N1"], add(N["N1"], DN, h["hN1"]), add(N["N2"], LF, h["hN2a"]), N["N2"])
    C["N2-N3a"] = (N["N2"], add(N["N2"], RT, h["hN2b"]), add(N["N3a"], DN, h["hN3a"]), N["N3a"])
    C["N3b-N4"] = (N["N3b"], X, add(N["N4"], up, -h["jU"]), N["N4"])
    C["N4-N5"] = (N["N4"], add(N["N4"], up, h["iU"]), Xp, N["N5"])
    C["N5-N6"] = (N["N5"], add(N["N5"], UP, h["hN5u"]), add(N["N6"], LF, h["hN6l"]), N["N6"])
    C["N6-N7"] = (N["N6"], add(N["N6"], RT, h["hN6r"]), add(N["N7"], UP, h["hN7u"]), N["N7"])
    C["N8-N9"] = (N["N8"], add(N["N8"], UP, h["hN8u"]), add(N["N9"], RT, h["hN9r"]), N["N9"])
    C["N9-N10"] = (N["N9"], add(N["N9"], LF, h["hN9l"]), add(N["N10"], UP, h["hN10u"]), N["N10"])
    C["N10-N11"] = (N["N10"], Y, add(N["N11"], dn, -h["jL"]), N["N11"])
    C["N11-N12"] = (N["N11"], add(N["N11"], dn, h["iL"]), Yp, N["N12"])
    C["N12-N13"] = (N["N12"], add(N["N12"], DN, h["hN12d"]), add(N["N13"], RT, h["hN13r"]), N["N13"])
    C["N13-N14"] = (N["N13"], add(N["N13"], LF, h["hN13l"]), add(N["N14"], DN, h["hN14d"]), N["N14"])
    for k, c in C.items():
        C[k] = tuple((int(round(p[0])), int(round(p[1]))) for p in c)
    # se la pendenza non porta X' e Y' su punti interi, si arrotonda dal lato che non crea un flesso interno
    for k, i in (("N4-N5", 2), ("N11-N12", 2)):
        c = list(C[k])
        exact = Xp if k == "N4-N5" else Yp
        if exact[1] != int(exact[1]):
            for y in (math.floor(exact[1]), math.ceil(exact[1])):
                c[i] = (c[i][0], y)
                if not k_flips(tuple(c)):
                    break
            C[k] = tuple(c)
    return N, C


ORDER = ["N1-N2", "N2-N3a", "N3b-N4", "N4-N5", "N5-N6", "N6-N7", "N8-N9", "N9-N10", "N10-N11", "N11-N12",
         "N12-N13", "N13-N14"]
# giunzioni lisce (G1 per costruzione) su cui si misura il salto di curvatura; N3a|N3b è la giunzione
# «virtuale» sopra il taglio (la spalla continua l'arco di sotto)
JOINS = [("N1-N2", "N2-N3a"), ("N4-N5", "N5-N6"), ("N5-N6", "N6-N7"), ("N8-N9", "N9-N10"),
         ("N9-N10", "N10-N11"), ("N11-N12", "N12-N13"), ("N12-N13", "N13-N14"), ("N3b-N4", "N4-N5"),
         ("N10-N11", "N11-N12"), ("N2-N3a", "N3b-N4")]


def k_jumps(C, unit_len=10):
    return {a.split("-")[1]: abs(kappa(C[a], 1) - kappa(C[b], 0)) * unit_len for a, b in JOINS}


def S_path(C):
    ops = [("M", C["N1-N2"][0])]
    for k in ORDER:
        c = C[k]
        if k in ("N3b-N4", "N8-N9"):
            ops.append(("L", c[0]))
        ops.append(("C", c[1], c[2], c[3]))
    ops.append(("Z",))
    return build(ops)


def S_cost(G, H):
    _, C = S_curves(G, H)
    J = k_jumps(C)
    c = sum(v * v for v in J.values()) * 100 + 3000 * J["N3a"] ** 2
    ks = [abs(kappa(C["N3b-N4"], j / 40)) for j in range(41)]
    if ks[0] >= max(ks) * 0.98:                       # labbro: massimo di κ della spalla sul nodo N3b
        c += 300 * (ks[0] - kappa(C["N2-N3a"], 1)) * 10
    for k in ("N4-N5", "N5-N6", "N11-N12", "N12-N13"):          # fondi delle controforme tondi
        c += 30 * (max(abs(kappa(C[k], j / 40)) for j in range(41)) * 10) ** 2
    for cu in C.values():
        c += 4000 * fairness(cu) + 50 * k_flips(cu) + 20 * max(0, k_peaks(cu) - 1)
        for p, q in ((cu[0], cu[1]), (cu[3], cu[2])):
            if math.dist(p, q) < 2:
                c += 100
    return c


def cerca(G=None, H=None, rounds=60):
    """Ricerca locale a passi interi sulle maniglie non fisse e su yX, sU, sL, yLi (riproducibilità)."""
    G, H = dict(G or GEO), dict(H or HANDLES)
    free = [k for k in H if k not in BOWL_KEYS]
    best = S_cost(G, H)
    for _ in range(rounds):
        better = False
        for which, keys in (("G", ("yX", "sU", "sL", "yLi", "yRi")), ("H", free)):
            for k in keys:
                for st in (1, -1, 3, -3):
                    G2, H2 = dict(G), dict(H)
                    (G2 if which == "G" else H2)[k] += st
                    if H2.get(k, 1) < 1:
                        continue
                    c2 = S_cost(G2, H2)
                    if c2 < best - 1e-9:
                        G, H, best, better = G2, H2, c2, True
        if not better:
            break
    return G, H, best


# ======================================================================
# IL TAGLIO (master): piega a mitra ed estremo cieco perpendicolare, a coordinate intere esatte
# ======================================================================
# Tratto diagonale a 3:4 (vettore (−4, 3), lunghezza 5): con k = 15 = 3·5 la normale vale (9, 12), quindi
# il bordo esterno, la piega e l'estremo cieco stanno tutti su punti interi senza arrotondare.
CUT = dict(y0=50, y1=65, Plo=(122, 50), t=3)   # piega interna in Plo; tratto interno lungo t·5 = 15


def cut_poly(x_end=160, spec=CUT, k=15, d=(-4, 3)):
    """Poligono del taglio (y-su). Plo = spigolo interno della piega, Phi = spigolo esterno (mitra).
    Larghezza costante k anche sul tratto diagonale: Phi = Plo + (dx, k) con (3·dx + 4·k)/5 = k."""
    y0, y1 = spec["y0"], spec["y1"]
    assert y1 - y0 == k
    dx = (5 * k - 4 * k) // 3 if d == (-4, 3) else None          # = k/3
    Plo = spec["Plo"]
    Phi = (Plo[0] + dx, y1)
    nrm = (3 * k // 5, 4 * k // 5)                                 # (9, 12) per k = 15
    Elo = (Plo[0] + d[0] * spec["t"], Plo[1] + d[1] * spec["t"])
    Ehi = (Elo[0] + nrm[0], Elo[1] + nrm[1])
    pts = [(x_end, y0), Plo, Elo, Ehi, Phi, (x_end, y1)]
    return poly(pts), dict(Plo=Plo, Phi=Phi, Elo=Elo, Ehi=Ehi)


def walls(S_uncut, cut_pts, n=60):
    """Pareti ai lati del tratto diagonale e dell'estremo cieco: distanza minima dal bordo del taglio al
    contorno della S non tagliata. Sopra = dal bordo esterno (Phi→Ehi), sotto = dal bordo interno (Plo→Elo)."""
    pts = []
    for verb, P in S_uncut.segments:
        if verb == "moveTo":
            cur = P[0]
        elif verb == "lineTo":
            for j in range(1, 41):
                pts.append(add(cur, sub(P[0], cur), j / 40))
            cur = P[0]
        elif verb == "curveTo":
            c = (cur,) + tuple(P)
            for j in range(1, 121):
                pts.append(bez(c, j / 120))
            cur = P[2]

    def dmin(a, b, side):
        best = 1e9
        for j in range(n + 1):
            p = add(a, sub(b, a), j / n)
            for q in pts:
                v = sub(q, p)
                if side == "up" and v[1] <= 0:
                    continue
                if side == "dn" and v[1] >= 0 and v[0] >= 0:
                    continue
                best = min(best, math.hypot(*v))
        return best

    cp = cut_pts
    return dict(sopra=min(dmin(cp["Phi"], cp["Ehi"], "up"), dmin(cp["Elo"], cp["Ehi"], "up")),
                sotto=min(dmin(cp["Plo"], cp["Elo"], "dn"), dmin(cp["Elo"], cp["Ehi"], "dn")))




# ======================================================================
# o, l, i — costruiti sull'unità u (nessun tracciato di font; DM Sans serve solo come riferimento nel foglio)
# ======================================================================
XH = 130                                      # altezza x = 13 u = terminale alto della S
O = dict(w=134, Tv=40, Th=34, ov=3, r_out=0.58, r_in=0.56)
STEM, L_H, DOT_D, DOT_GAP = 40, 186, 44, 12
# Luci (rifinite, note.md §8): S|o, o|l, l|i. Giro 2: 14 / 22 / 26.
GAP = {"So": 14, "ol": 25, "li": 33}
O_NOTCH = 22                                  # profondità della tacca nella o (parete verso la controforma 1,8 u)


def ctrl(p0, t0, p1, t1, r0, r1):
    t0, t1 = unit(t0), unit(t1)
    ch = sub(p1, p0)
    l0 = abs(ch[0] * t0[0] + ch[1] * t0[1]) * r0
    l1 = abs(ch[0] * t1[0] + ch[1] * t1[1]) * r1
    return (p0, add(p0, t0, l0), add(p1, t1, -l1), p1)


def o_outline(x0=0, o=O):
    w, Tv, Th, ov = o["w"], o["Tv"], o["Th"], o["ov"]
    cx, cy = x0 + w / 2, XH / 2
    R = lambda c: tuple((round(p[0]), round(p[1])) for p in c[1:])  # noqa: E731
    a, b, c, e = (cx, -ov), (x0 + w, cy), (cx, XH + ov), (x0, cy)
    r = o["r_out"]
    outer = [("M", a), ("C",) + R(ctrl(a, RT, b, UP, r, r)), ("C",) + R(ctrl(b, UP, c, LF, r, r)),
             ("C",) + R(ctrl(c, LF, e, DN, r, r)), ("C",) + R(ctrl(e, DN, a, RT, r, r)), ("Z",)]
    a2, b2, c2, e2 = (cx, -ov + Th), (x0 + w - Tv, cy), (cx, XH + ov - Th), (x0 + Tv, cy)
    r = o["r_in"]
    inner = [("M", a2), ("C",) + R(ctrl(a2, LF, e2, UP, r, r)), ("C",) + R(ctrl(e2, UP, c2, RT, r, r)),
             ("C",) + R(ctrl(c2, RT, b2, DN, r, r)), ("C",) + R(ctrl(b2, DN, a2, LF, r, r)), ("Z",)]
    return build(outer + inner)


def circle(cx, cy, r, k=0.5523):
    h = round(r * k)
    a, b, c, e = (cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)
    return build([("M", a), ("C", (cx + h, cy - r), (cx + r, cy - h), b), ("C", (cx + r, cy + h), (cx + h, cy + r), c),
                  ("C", (cx - h, cy + r), (cx - r, cy + h), e), ("C", (cx - r, cy - h), (cx - h, cy - r), a), ("Z",)])


def wordmark_parts(S_cut, gap=GAP, notch=(50, 65), notch_depth=O_NOTCH):
    xo = 140 + gap["So"]
    xl = xo + O["w"] + gap["ol"]
    xi = xl + STEM + gap["li"]
    o_ = diff(o_outline(xo), rect(xo - 10, notch[0], xo + notch_depth, notch[1]))
    l_ = rect(xl, 0, xl + STEM, L_H)
    i_ = union(rect(xi, 0, xi + STEM, XH), circle(xi + STEM // 2, XH + DOT_GAP + DOT_D // 2, DOT_D // 2))
    return dict(S=S_cut, o=o_, l=l_, i=i_, x=dict(o=xo, l=xl, i=xi, end=xi + STEM))


# ======================================================================
# PULIZIA, USCITA SVG
# ======================================================================
def rounded(path):
    q = pathops.Path()
    pen = q.getPen()
    for verb, pts in path.segments:
        getattr(pen, verb)(*[(round(x), round(y)) for x, y in pts])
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
            if len(set(pts) | {last}) == 1:
                continue
            pen.curveTo(*pts)
            last = pts[-1]
        elif verb == "closePath":
            pen.closePath()
    return q


def merge_collinear(path):
    """Toglie i nodi intermedi su lati dritti collineari (restano dalle unioni di rettangoli)."""
    out = pathops.Path()
    pen = out.getPen()
    for c in path.contours:
        segs = list(c.segments)
        pts = []
        for verb, P in segs:
            if verb in ("moveTo", "lineTo"):
                pts.append(("L", P[0]))
            elif verb == "curveTo":
                pts.append(("C", P))
        # contorno come lista di (tipo, punto finale, controlli)
        nodes = []
        for typ, P in pts:
            nodes.append((typ, P if typ == "L" else P[2], None if typ == "L" else P))
        if len(nodes) > 1 and nodes[-1][1] == nodes[0][1]:      # l'ultimo segmento torna sul primo nodo
            nodes[0] = nodes.pop()
        changed = True
        while changed and len(nodes) > 3:
            changed = False
            n = len(nodes)
            for i in range(n):
                a, b, c_ = nodes[i - 1], nodes[i], nodes[(i + 1) % n]
                if b[0] == "L" and c_[0] == "L":
                    p0, p1, p2 = a[1], b[1], c_[1]
                    cr = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
                    if cr == 0 and (p1[0] - p0[0]) * (p2[0] - p1[0]) + (p1[1] - p0[1]) * (p2[1] - p1[1]) > 0:
                        del nodes[i]
                        changed = True
                        break
        pen.moveTo(nodes[0][1])
        for typ, p, P in nodes[1:]:
            pen.lineTo(p) if typ == "L" else pen.curveTo(*P)
        if nodes[0][0] == "C":
            pen.curveTo(*nodes[0][2])
        pen.closePath()
    return out


def finish(p):
    p = pathops.simplify(p)
    p = drop_degenerate(rounded(p))
    p = pathops.simplify(p)
    p = drop_degenerate(rounded(p))
    p = merge_collinear(p)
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


def write_svg(name, path, w, h, comment, ybase=None):
    d = to_d(path, h if ybase is None else ybase)
    with open(os.path.join(HERE, name), "w") as f:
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


# ======================================================================
# LINT (RIFINITURA.md §4 + compito: estremi, flessi, segmenti corti)
# ======================================================================
def lint(name, path, unit_len):
    txt = open(os.path.join(HERE, name)).read()
    d = re.search(r' d="([^"]+)"', txt).group(1)
    nums = re.findall(r"-?\d+(?:\.\d+)?", d)
    cs = list(path.contours)
    dirs = all(c.clockwise == (sum(1 for o in cs if o is not c and o.contains(c.points[0])) % 2 == 1) for c in cs)
    svg_tag = re.search(r"<svg[^>]*>", txt).group(0)
    bad = [w for w in ("stroke", "mask", "clipPath", "<g", "transform", "opacity", "<text", "<use") if w in txt]
    bad += [w for w in ("width=", "height=") if w in svg_tag]
    conts = parse_d(d)
    short, ext, flips, nseg = [], [], [], 0
    for cont in conts:
        for s in cont:
            nseg += 1
            p0, p3 = s[1], s[-1]
            if math.dist(p0, p3) < 0.5 * unit_len - 1e-9:
                short.append((p0, p3))
            if s[0] != "C":
                continue
            c = s[1:]
            for ax in (0, 1):
                vals = [bez(c, j / 100)[ax] for j in range(101)]
                lo, hi = min(c[0][ax], c[3][ax]), max(c[0][ax], c[3][ax])
                if min(vals) < lo - 0.25 or max(vals) > hi + 0.25:
                    ext.append((p0, p3, "xy"[ax]))
            if k_flips(c):
                flips.append((p0, p3))
    ok = (txt.count("<path") == 1 and 'fill="currentColor"' in txt and not bad and d.count("M") == d.count("Z")
          and dirs and not any("." in x for x in nums) and not short and not ext and not flips)
    line = (f"{name}: {'OK' if ok else 'ERRORE'} · path={txt.count('<path')} contorni={len(cs)} segmenti={nseg} "
            f"chiusi={'sì' if d.count('M') == d.count('Z') else 'NO'} direzioni={'ok' if dirs else 'NO'} "
            f"coordinate non intere={sum(1 for x in nums if '.' in x)} vietati={bad or 'nessuno'} "
            f"segmenti<0,5u={len(short)} estremi fuori dai nodi={len(ext)} cubiche con cambio di segno di κ={len(flips)}")
    if short or ext or flips:
        line += f"\n    dettagli: corti={short[:4]} estremi={ext[:4]} flessi={flips[:4]}"
    LOG.append(line)
    return ok


# ======================================================================
# MASTER: S tagliata, mark, wordmark
# ======================================================================
def master_S():
    N, C = S_curves()
    S_uncut = S_path(C)
    cut, cpts = cut_poly()
    return N, C, S_uncut, diff(S_uncut, cut), cpts


def make_mark(S_cut):
    return finish(transform(S_cut, 1, 50, 30))


# ======================================================================
# SMALL 16 / 24 / 32 — ridisegnate sulla griglia dei pixel (y-su, 1 = 1 px)
# ======================================================================
# 16 px: disegnata a pixel ('#' = pieno). Contorno a soli lati orizzontali e verticali: zero pixel grigi.
# Correzioni sul giro 2 (note.md §5): righe estreme larghe 8 px (non 6: le «punte» in alto e in basso al
# centro erano l'asta del «$»), taglio 3 × 2 px con parete di 2 px verso la controforma, spina a gradini.
BITMAP16 = [
    "....########....",
    "...##########...",
    "..############..",
    "..####....####..",
    "..####..........",
    "..#####.........",
    "...#######......",
    "....########....",
    "......########..",
    ".........#####..",
    ".........##.....",
    "..###....##.....",
    "..####...#####..",
    "..############..",
    "...##########...",
    "....########....",
]
# 24 e 32 px: la S del master in scala, nodi e maniglie al pixel; spina ricontrollata (nessun flesso
# dentro le cubiche dopo l'arrotondamento); taglio fatto di rettangoli su righe e colonne intere: tacca
# orizzontale alta 2 px che esce a destra + un gradino da 1 px verso l'alto a sinistra (la piega).
SMALL = {
    24: dict(off=(3, 1), sx=18 / 140, sy=22 / 186, cuts=[(16, 6, 20, 8), (15, 7, 17, 9)]),
    32: dict(off=(5, 2), sx=22 / 140, sy=28 / 186, cuts=[(19, 8, 24, 10), (18, 9, 20, 11)]),
}


def bitmap_path(rows, size):
    rs = [rect(x, size - 1 - y, x + 1, size - y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == "#"]
    return union(*rs)


def _cross(u, v):
    return u[0] * v[1] - u[1] * v[0]


def fix_spine_small(C, Cf):
    """Dopo l'arrotondamento al pixel: per le coppie di cubiche della spina cerca maniglie intere vicine a
    quelle in scala (Cf, non arrotondate) con N4/N11 liscio (maniglie collineari) e nessun cambio di segno
    di κ dentro le cubiche."""
    rng = range(-2, 3)
    for a_, b_ in (("N3b-N4", "N4-N5"), ("N10-N11", "N11-N12")):
        A, Bc = list(C[a_]), list(C[b_])
        fa, fb = Cf[a_], Cf[b_]
        node = A[3]
        best = None
        for dqa in [(i, j) for i in rng for j in rng]:
            q2 = (A[2][0] + dqa[0], A[2][1] + dqa[1])
            u = sub(node, q2)
            if u == (0, 0):
                continue
            for dqb in [(i, j) for i in rng for j in rng]:
                q1 = (Bc[1][0] + dqb[0], Bc[1][1] + dqb[1])
                v = sub(q1, node)
                if v == (0, 0) or _cross(u, v) != 0 or u[0] * v[0] + u[1] * v[1] <= 0:
                    continue
                for e1 in rng:
                    p1 = (A[1][0], A[1][1] + e1)                 # maniglia verticale dell'estremo
                    ca = (A[0], p1, q2, node)
                    if k_flips(ca, n=120):
                        continue
                    for e2 in rng:
                        p2 = (Bc[2][0], Bc[2][1] + e2)
                        cb = (node, q1, p2, Bc[3])
                        if k_flips(cb, n=120):
                            continue
                        dev = sum(math.dist(p, q) ** 2 for p, q in zip(ca + cb, fa + fb))
                        if best is None or dev < best[0]:
                            best = (dev, ca, cb)
        if best:
            C[a_], C[b_] = best[1], best[2]
    return C


def small_S(size):
    sp = SMALL[size]
    _, Cm = S_curves()
    sc = lambda p: (p[0] * sp["sx"], (p[1] + 3) * sp["sy"])  # noqa: E731
    Cf = {k: tuple(sc(p) for p in c) for k, c in Cm.items()}
    C = {k: tuple((round(p[0]), round(p[1])) for p in c) for k, c in Cf.items()}
    C = fix_spine_small(C, Cf)
    S = S_path(C)
    cut = union(*[rect(*r) for r in sp["cuts"]])
    return transform(diff(S, cut), 1, *sp["off"]), C


def mark_small(size):
    if size == 16:
        return bitmap_path(BITMAP16, 16)
    return small_S(size)[0]


# ======================================================================
# WORDMARK PICCOLO (altezze ≤ 24 px): master a parte, 1 u = 30 unità (coordinate intere anche per k/3)
# ======================================================================
SMALL_WM = dict(
    k=20,                         # taglio 2 u (master 1,5 u): a 20 px di altezza = 2,1 px (≥ 1,5 richiesto)
    cut=(45, 65),                 # bordo alto sempre a metà dell'altezza x (estremo della o); 2 u verso il basso
    Plo=(122, 45), t=3,           # piega: stessa colonna del master; tratto interno 1,5 u, esterno 0,83 u
    gap={"So": 18, "ol": 29, "li": 37},   # luci del master + 0,4 u: a 16-24 px la sfocatura del raster le chiude
    notch=20,                     # tacca nella o: 2 u (parete verso la controforma 2 u)
)


def wordmark_small():
    s = 3
    _, C = S_curves()
    S3 = S_path({k: tuple((p[0] * s, p[1] * s) for p in c) for k, c in C.items()})
    k = SMALL_WM["k"] * s
    y0, y1 = SMALL_WM["cut"][0] * s, SMALL_WM["cut"][1] * s
    Plo = (SMALL_WM["Plo"][0] * s, y0)
    spec = dict(y0=y0, y1=y1, Plo=Plo, t=SMALL_WM["t"] * s)
    cut, cpts = cut_poly(x_end=170 * s, spec=spec, k=k)
    S_cut = diff(S3, cut)
    w = walls(S3, cpts)
    g = {kk: v * s for kk, v in SMALL_WM["gap"].items()}
    xo = 140 * s + g["So"]
    xl = xo + O["w"] * s + g["ol"]
    xi = xl + STEM * s + g["li"]
    o_ = diff(transform(o_outline(0), s, xo), rect(xo - 30, y0, xo + SMALL_WM["notch"] * s, y1))
    l_ = rect(xl, 0, xl + STEM * s, L_H * s)
    i_ = union(rect(xi, 0, xi + STEM * s, XH * s),
               circle(xi + STEM * s // 2, (XH + DOT_GAP + DOT_D // 2) * s, DOT_D * s // 2))
    return finish(union(S_cut, o_, l_, i_)), xi + STEM * s, {kk: v / s / 10 for kk, v in w.items()}


# ======================================================================
# FOGLIO DI CONFRONTO (sheet.html → sheet.png): giro 2 (A2-piega) contro rifinito
# ======================================================================
def glyph_d(ch, box=240):
    """Glifo di DM Sans 900 (SOLO riferimento nel foglio: «$» e S generica)."""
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
        s = 180 / tt["OS/2"].sCapHeight
        bp = BoundsPen(gs)
        g.draw(bp)
        x0, y0, x1, y1 = bp.bounds
        pen = SVGPathPen(gs, ntos=lambda v: "%.1f" % v)
        g.draw(TransformPen(pen, (s, 0, 0, -s, box / 2 - (x0 + x1) / 2 * s, box / 2 + (y0 + y1) / 2 * s)))
        return pen.getCommands()
    except Exception:
        return ""


def comb_svg(C, ox=50, oy=30, Hb=240, k=150):
    T = lambda p: (p[0] + ox, Hb - (p[1] + oy))  # noqa: E731
    out = []
    for c in C.values():
        tip = []
        for j in range(41):
            t = j / 40
            p = bez(c, t)
            v = unit(dbez(c, t))
            kk = kappa(c, t)
            P, Q = T(p), T((p[0] + v[1] * kk * k, p[1] - v[0] * kk * k))
            tip.append(Q)
            if j % 2 == 0:
                out.append(f'<line x1="{P[0]:.1f}" y1="{P[1]:.1f}" x2="{Q[0]:.1f}" y2="{Q[1]:.1f}" stroke="#e0313b" stroke-width=".25"/>')
        out.append('<polyline fill="none" stroke="#e0313b" stroke-width=".4" points="'
                   + " ".join(f"{x:.1f},{y:.1f}" for x, y in tip) + '"/>')
        for a, b in ((c[0], c[1]), (c[3], c[2])):
            A, B_ = T(a), T(b)
            out.append(f'<line x1="{A[0]}" y1="{A[1]}" x2="{B_[0]}" y2="{B_[1]}" stroke="#2f6fde" stroke-width=".4"/>'
                       f'<circle cx="{B_[0]}" cy="{B_[1]}" r=".9" fill="#2f6fde"/>')
        A = T(c[0])
        out.append(f'<rect x="{A[0]-1.3}" y="{A[1]-1.3}" width="2.6" height="2.6" fill="#fff" stroke="#2f6fde" stroke-width=".5"/>')
    return "".join(out)


def comb_from_d(d, k=150):
    """Pettine di un path SVG già in coordinate SVG (per la S del giro 2)."""
    out = []
    for cont in parse_d(d):
        for s in cont:
            if s[0] != "C":
                continue
            c = s[1:]
            tip = []
            for j in range(41):
                t = j / 40
                p = bez(c, t)
                v = unit(dbez(c, t))
                kk = -kappa(c, t)                     # y verso il basso: il segno si inverte
                Q = (p[0] - v[1] * kk * k, p[1] + v[0] * kk * k)
                tip.append(Q)
                if j % 2 == 0:
                    out.append(f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{Q[0]:.1f}" y2="{Q[1]:.1f}" stroke="#e0313b" stroke-width=".25"/>')
            out.append('<polyline fill="none" stroke="#e0313b" stroke-width=".4" points="'
                       + " ".join(f"{x:.1f},{y:.1f}" for x, y in tip) + '"/>')
    return "".join(out)


def _svgtxt(path):
    return re.sub(r"<!--.*?-->\n?", "", open(path).read()).strip()


def _d_of(path):
    return re.search(r' d="([^"]+)"', open(path).read()).group(1)


def _vb(path):
    return [float(x) for x in re.search(r'viewBox="([^"]+)"', open(path).read()).group(1).split()]


def _sized(path, h=None, w=None, style=""):
    t = _svgtxt(path)
    vb = _vb(path)
    if h is not None and w is None:
        w = h * vb[2] / vb[3]
    if w is not None and h is None:
        h = w * vb[3] / vb[2]
    return t.replace("<svg ", f'<svg width="{w:.1f}" height="{h:.1f}" style="{style}" ', 1)


def write_sheet(C):
    import json
    G2 = os.path.join(GIRO2, "A2-piega")
    R = HERE
    rows = [("giro 2", G2), ("rifinito", R)]
    dollar, gen_s = glyph_d("$"), glyph_d("S")
    SIZES = (16, 20, 24, 32, 48, 96, 200)

    def mark_at(folder, n):
        f = os.path.join(folder, f"mark-small-{n}.svg") if n in (16, 24, 32) else os.path.join(folder, "mark.svg")
        return _sized(f, n, n)

    def glyph_at(dd, n):
        return f'<svg width="{n}" height="{n}" viewBox="0 0 240 240"><path fill="currentColor" d="{dd}"/></svg>'

    def size_table():
        h = ['<table class="cmp"><tr><th></th>' + "".join(f"<th>{n} px</th>" for n in SIZES) + "</tr>"]
        for lab, folder in rows:
            h.append(f"<tr><td class='lab'>{lab}</td>" + "".join(f"<td>{mark_at(folder, n)}</td>" for n in SIZES) + "</tr>")
        for lab, dd in (("«$» DM Sans 900", dollar), ("S generica DM Sans 900", gen_s)):
            h.append(f"<tr class='ref'><td class='lab'>{lab}</td>" + "".join(f"<td>{glyph_at(dd, n)}</td>" for n in SIZES) + "</tr>")
        return "".join(h) + "</table>"

    def wm_table():
        hs = (16, 20, 24, 32, 48)
        h = ['<table class="cmp wm"><tr><th></th>' + "".join(f"<th>alt. {n} px</th>" for n in hs) + "</tr>"]
        for lab, files in (("giro 2", lambda n: os.path.join(G2, "wordmark.svg")),
                           ("rifinito (small ≤ 24, poi master)",
                            lambda n: os.path.join(R, "wordmark-small.svg" if n <= 24 else "wordmark.svg")),
                           ("rifinito, solo master", lambda n: os.path.join(R, "wordmark.svg"))):
            h.append(f"<tr><td class='lab'>{lab}</td>" + "".join(f"<td>{_sized(files(n), n)}</td>" for n in hs) + "</tr>")
        return "".join(h) + "</table>"

    grid = "".join(f'<line x1="{i}" y1="0" x2="{i}" y2="240" stroke="#d5d9e0" stroke-width="{.5 if i % 50 == 0 else .2}"/>'
                   f'<line x1="0" y1="{i}" x2="240" y2="{i}" stroke="#d5d9e0" stroke-width="{.5 if i % 50 == 0 else .2}"/>'
                   for i in range(0, 241, 10))
    g2d, rd = _d_of(os.path.join(G2, "mark.svg")), _d_of(os.path.join(R, "mark.svg"))
    big = (f'<figure><svg width="440" height="440" viewBox="0 0 240 240">{grid}<path d="{g2d}" fill="#1a1a1a" fill-opacity=".8"/>'
           f'{comb_from_d(g2d)}</svg><figcaption>giro 2 (A2-piega)</figcaption></figure>'
           f'<figure><svg width="440" height="440" viewBox="0 0 240 240">{grid}<path d="{rd}" fill="#1a1a1a" fill-opacity=".8"/>'
           f'{comb_svg(C)}</svg><figcaption>rifinito — nodi e maniglie blu, pettine rosso (stessa scala)</figcaption></figure>'
           f'<figure><svg width="440" height="440" viewBox="0 0 240 240"><path d="{rd}" fill="currentColor"/></svg>'
           f'<figcaption>rifinito, pieno</figcaption></figure>')

    SM = {lab: {n: _svgtxt(os.path.join(folder, f"mark-small-{n}.svg")) for n in (16, 24, 32)} for lab, folder in rows}
    SM["app icon 48 (rifinito)"] = {48: _svgtxt(os.path.join(R, "appicon-48.svg"))}

    ic = _svgtxt(os.path.join(R, "appicon-1024.svg"))
    over = ('<svg width="300" height="300" viewBox="0 0 1024 1024" style="position:absolute;left:0;top:0">'
            '<rect x="199.5" y="199.5" width="625" height="625" fill="none" stroke="#e0313b" stroke-width="4" stroke-dasharray="16 10"/>'
            '<circle cx="512" cy="512" r="410" fill="none" stroke="#2f6fde" stroke-width="4" stroke-dasharray="16 10"/></svg>')
    icons = (f'<div style="position:relative;width:300px;height:300px">{ic.replace("<svg ", "<svg width=300 height=300 ", 1)}{over}</div>'
             f'<div class="cap">1024 a 300 px · zona sicura 61 % (rosso) · cerchio 40 % del lato come raggio (blu)</div>')
    small_icons = "".join(
        f'<div class="ic"><div>{_sized(p, n, n, "border-radius:" + str(round(n * 0.22)) + "px")}</div><span>{lab} {n}</span></div>'
        for lab, p, n in (("1024 →", os.path.join(R, "appicon-1024.svg"), 48), ("48 al pixel", os.path.join(R, "appicon-48.svg"), 48),
                          ("1024 →", os.path.join(R, "appicon-1024.svg"), 32), ("48 →", os.path.join(R, "appicon-48.svg"), 32),
                          ("giro 2 1024 →", os.path.join(G2, "appicon-1024.svg"), 48)))

    wm_big = "".join(f'<div class="wmrow"><span class="lab">{lab}</span>{_sized(p, 110)}{_sized(p, 110, None, "transform:rotate(180deg)")}'
                     f'{_sized(p, 110, None, "transform:rotate(180deg);filter:blur(7px)")}{_sized(p, 110, None, "filter:blur(10px)")}</div>'
                     for lab, p in (("giro 2", os.path.join(G2, "wordmark.svg")), ("rifinito", os.path.join(R, "wordmark.svg")),
                                    ("rifinito small (a 110 px solo per confronto)", os.path.join(R, "wordmark-small.svg"))))
    locks = (f'<div class="lk"><span class="lab">giro 2</span>{_sized(os.path.join(G2, "lockup.svg"), 64)}</div>'
             f'<div class="lk"><span class="lab">rifinito</span>{_sized(os.path.join(R, "lockup.svg"), 64)}'
             f'{_sized(os.path.join(R, "lockup.svg"), 32)}{_sized(os.path.join(R, "lockup-verticale.svg"), 150)}'
             f'{_sized(os.path.join(R, "lockup-verticale.svg"), 64)}</div>')
    css = """
:root{--bg:#fff;--fg:#111;--mut:#5b6270;--line:#e2e5ea}
body{margin:0;padding:24px 28px;background:var(--bg);color:var(--fg);font:13px/1.45 -apple-system,Helvetica,Arial,sans-serif;width:1500px}
h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:24px 0 8px;padding-top:12px;border-top:1px solid var(--line)}
.note{color:var(--mut);max-width:1200px;margin:4px 0}
.bigs{display:flex;gap:14px}figure{margin:0}figcaption{font-weight:600;margin-top:2px}
.panels{display:flex;gap:16px;flex-wrap:nowrap}.panel{padding:10px 12px;border:1px solid var(--line);border-radius:6px;color:#000}
.panel.dark{background:#000;color:#fff;border-color:#000}
table.cmp{border-collapse:collapse}table.cmp td,table.cmp th{padding:5px 9px;text-align:left;vertical-align:middle;font-size:11px;font-weight:500}
table.cmp tr.ref td{border-top:1px dashed #888}td.lab{font-size:11px;white-space:nowrap}table.cmp svg{display:block}
.px{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start;padding:10px;border:1px solid var(--line);border-radius:6px}
.px.dark{background:#000;color:#fff}.px .cell{display:flex;flex-direction:column;gap:2px;font-size:11px}
canvas{image-rendering:pixelated}
.lk,.wmrow{display:flex;gap:26px;align-items:center;margin:10px 0}.lab{width:120px;font-weight:600;font-size:12px}
.ic{display:flex;flex-direction:column;align-items:center;gap:4px;font-size:11px}.icons{display:flex;gap:26px;align-items:flex-end}
.cap{font-size:11px;color:var(--mut)}
"""
    html = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>A2-piega rifinito</title><style>{css}</style></head><body>
<h1>Soli — candidato A2-piega · rifinitura F3 · giro 2 contro rifinito</h1>
<p class="note">Tutto da <code>rifinito/_build.py</code>. Solo nero. 1 u = 1/24 del lato del monogramma. Il confronto usa i file di
<code>giro2/A2-piega/</code> così come sono. Lint in <code>rifinito/lint.txt</code>; motivazioni in <code>rifinito/note.md</code>.</p>

<h2>1 · Monogramma 24 u: pettine di curvatura (griglia 1 u)</h2>
<div class="bigs">{big}</div>
<p class="note">Rifinito: flessi della spina sui nodi N4 e N11 (pettine nullo da entrambi i lati, nessun dente dentro le cubiche); spalla sopra il taglio con il massimo di curvatura dentro la cubica, non sul nodo; fondi delle controforme continui (N5, N12).</p>

<h2>2 · Monogramma alle taglie d'uso — 16/24/32 = small; 20/48/96/200 = master</h2>
<div class="panels"><div class="panel">{size_table()}</div><div class="panel dark">{size_table()}</div></div>

<h2>3 · Small al pixel (raster del browser a 1×, ×7, griglia) — % = pixel grigi sui pixel non di fondo</h2>
<div class="px" id="pxl" data-bg="#ffffff" data-fg="#000000"></div>
<div class="px dark" id="pxd" data-bg="#000000" data-fg="#ffffff" style="margin-top:10px"></div>

<h2>4 · Wordmark «Soli» a piccole altezze (altezza totale del file)</h2>
<div class="panels"><div class="panel">{wm_table()}</div><div class="panel dark">{wm_table()}</div></div>

<h2>5 · Luci del wordmark: dritto, capovolto, capovolto e sfocato, sfocato</h2>
{wm_big}
<p class="note">Luci rifinite S|o 1,4 · o|l 2,5 · l|i 3,3 u (giro 2: 1,4 · 2,2 · 2,6). Nel giro 2, sfocato, «li» fa una macchia più scura di «ol».</p>

<h2>6 · Lockup — tessera (monogramma in negativo) + wordmark; orizzontale a 64 e 32 px, verticale a 150 e 64 px</h2>
{locks}

<h2>7 · App icon</h2>
<div class="icons">{icons}{small_icons}</div>

<script>
const SM = {json.dumps(SM)};
for (const id of ['pxl','pxd']) {{
  const box = document.getElementById(id), bg = box.dataset.bg, fg = box.dataset.fg;
  for (const lab of Object.keys(SM)) for (const n of Object.keys(SM[lab]).map(Number)) {{
    const img = new Image();
    const cell = document.createElement('div'); cell.className = 'cell'; box.appendChild(cell);
    img.onload = () => {{
      const c = document.createElement('canvas'); c.width = n; c.height = n;
      const x = c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, n, n); x.drawImage(img, 0, 0, n, n);
      const px = x.getImageData(0, 0, n, n).data; let grey = 0, ink = 0;
      for (let i = 0; i < px.length; i += 4) {{ const v = px[i]; const b = bg === '#000000' ? v : 255 - v;
        if (b > 20) {{ ink++; if (b < 235) grey++; }} }}
      const z = 7, b = document.createElement('canvas'); b.width = n * z; b.height = n * z;
      const y = b.getContext('2d'); y.imageSmoothingEnabled = false; y.drawImage(c, 0, 0, n * z, n * z);
      y.strokeStyle = 'rgba(128,128,128,.45)'; y.lineWidth = 1;
      for (let i = 0; i <= n; i++) {{ y.beginPath(); y.moveTo(i * z + .5, 0); y.lineTo(i * z + .5, n * z); y.stroke();
        y.beginPath(); y.moveTo(0, i * z + .5); y.lineTo(n * z, i * z + .5); y.stroke(); }}
      const one = document.createElement('canvas'); one.width = n; one.height = n; one.getContext('2d').drawImage(c, 0, 0);
      const row = document.createElement('div'); row.style.cssText = 'display:flex;gap:6px;align-items:flex-start';
      row.appendChild(b); row.appendChild(one); cell.appendChild(row);
      const l = document.createElement('span');
      l.textContent = lab + ' · ' + n + ' px · grigi ' + Math.round(100 * grey / ink) + ' %'; cell.appendChild(l);
    }};
    img.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(SM[lab][n].replace(/currentColor/g, fg))));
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
    N, C, S_uncut, S_cut, cpts = master_S()
    J = k_jumps(C)
    w = walls(S_uncut, cpts)
    LOG.append("== MASTER S (u×10, y-su) ==")
    LOG.append("nodi: " + ", ".join(f"{k}=({v[0]},{v[1]})" for k, v in N.items()))
    LOG.append("spina: pendenza 2:5 sul flesso; maniglie lontane: X=(140;%d) X'=(40;%d) Y=(0;%d) Y'=(100;%d)" % (
        C["N3b-N4"][1][1], C["N4-N5"][2][1], C["N10-N11"][1][1], C["N11-N12"][2][1]))
    LOG.append("salti di curvatura alle giunzioni lisce (1/u): " + ", ".join(f"{k} {v:.3f}" for k, v in J.items())
               + f" · massimo {max(J.values()):.3f} (giro 2: 0,27 in N12)")
    LOG.append("cubiche con cambio di segno di κ: %d · con più di un massimo di |κ|: %d" % (
        sum(1 for c in C.values() if k_flips(c)), sum(1 for c in C.values() if k_peaks(c) > 1)))
    ks = [abs(kappa(C["N3b-N4"], j / 40)) for j in range(41)]
    LOG.append("spalla N3b→N4: |κ| in N3b %.3f /u, massimo %.3f /u a t=%.2f (massimo non sul nodo: nessun labbro)" % (
        ks[0] * 10, max(ks) * 10, ks.index(max(ks)) / 40))
    LOG.append("taglio: Plo=%s Phi=%s Elo=%s Ehi=%s (piega a mitra, estremo cieco perpendicolare, k=1,5 u); "
               "pareti minime: sopra %.2f u, sotto %.2f u" % (cpts["Plo"], cpts["Phi"], cpts["Elo"], cpts["Ehi"],
                                                              w["sopra"] / 10, w["sotto"] / 10))
    LOG.append("\n== FILE ==")

    mk = make_mark(S_cut)
    write_svg("mark.svg", mk, 240, 240, "Soli — monogramma, candidato A2-piega RIFINITO (F3, brief v1.3). 1 u = 10, lato 24 u.")
    lint("mark.svg", mk, 10)

    wp = wordmark_parts(S_cut)
    wm = finish(union(wp["S"], wp["o"], wp["l"], wp["i"]))
    WM_W, WM_TOP = wp["x"]["end"] + 2, L_H              # +2: il punto della i sporge di 2 unità
    write_svg("wordmark.svg", wm, WM_W, WM_TOP + 3,
              "Soli — wordmark, candidato A2-piega RIFINITO: taglio dalla S alla o. Per altezze > 24 px. 1 u = 10.",
              ybase=WM_TOP)
    lint("wordmark.svg", wm, 10)

    wms, wms_w, wsw = wordmark_small()
    write_svg("wordmark-small.svg", wms, wms_w + 6, (WM_TOP + 3) * 3,
              "Soli — wordmark PICCOLO (altezze ≤ 24 px): taglio 2 u, luci più larghe. 1 u = 30.", ybase=WM_TOP * 3)
    lint("wordmark-small.svg", wms, 30)
    LOG.append(f"  wordmark-small: taglio 2 u → {20 * 20 / 189:.2f} px a 20 px di altezza, {20 * 16 / 189:.2f} px a 16 px; "
               f"pareti del taglio nella S: sopra {wsw['sopra']:.2f} u, sotto {wsw['sotto']:.2f} u")
    LOG.append(f"  wordmark: taglio 1,5 u → {15 * 20 / 189:.2f} px a 20 px, {15 * 24 / 189:.2f} px a 24 px, {15 * 32 / 189:.2f} px a 32 px")

    for n in (16, 24, 32):
        g = finish(mark_small(n))
        write_svg(f"mark-small-{n}.svg", g, n, n,
                  f"Soli — monogramma small {n} px, A2-piega RIFINITO, disegnato sulla griglia dei pixel.")
        lint(f"mark-small-{n}.svg", g, n / 24)

    # app icon 1024: quadrato a vivo, S in negativo, 1 u = 30 px
    s3 = 3
    S_icon = finish(transform(finish(S_cut), s3, 302, 242))
    icon = finish(diff(rect(0, 0, 1024, 1024), S_icon))
    write_svg("appicon-1024.svg", icon, 1024, 1024,
              "Soli — app icon 1024, A2-piega RIFINITO: quadrato a vivo, S in negativo, 1 u = 30 px. Sotto 64 px usare appicon-48.")
    lint("appicon-1024.svg", icon, 30)
    far = max(math.hypot(p[0] - 512, p[1] - 512) for _, pts in S_icon.segments for p in pts)
    bx0, by0, bx1, by1 = S_icon.bounds
    LOG.append(f"  appicon-1024: S x {bx0:.0f}-{bx1:.0f}, y {by0:.0f}-{by1:.0f} (zona sicura 61 % = 625 px: "
               f"{'dentro' if bx1 - bx0 <= 625 and by1 - by0 <= 625 else 'FUORI'}); punto più lontano dal centro "
               f"{far:.0f} px ≤ 410 (cerchio 40 %): {'sì' if far <= 410 else 'NO'}; taglio a 48 px = {15 * 3 * 48 / 1024:.2f} px")

    # app icon piccola: 48 × 48, la small 32 in negativo al pixel (offset 8)
    s32 = finish(mark_small(32))
    icon48 = finish(diff(rect(0, 0, 48, 48), transform(s32, 1, 8, 8)))
    write_svg("appicon-48.svg", icon48, 48, 48,
              "Soli — app icon piccola (≤ 48 px): mark-small-32 in negativo, al pixel, centrata. 1 u = 2 px.")
    lint("appicon-48.svg", icon48, 2)
    b = transform(s32, 1, 8, 8).bounds
    far48 = max(math.hypot(x - 24, y - 24) for x in (b[0], b[2]) for y in (b[1], b[3]))
    LOG.append(f"  appicon-48: S x {b[0]:.0f}-{b[2]:.0f}, y {b[1]:.0f}-{b[3]:.0f} (zona sicura 61 % = 29,3 px: "
               f"{'dentro' if b[2] - b[0] <= 29.3 and b[3] - b[1] <= 29.3 else 'FUORI'}); angolo del riquadro più lontano "
               f"{far48:.1f} px ≤ 19,2: {'sì' if far48 <= 19.2 else 'NO'}; taglio 2 px")

    # lockup: tessera (monogramma in negativo nel quadrato, come l'app icon) + wordmark
    tile = finish(diff(rect(0, 0, 240, 240), transform(S_cut, 1, 50, 30)))
    T_GAP = 64                                                     # 6,4 u: poco più di metà della o
    lock = finish(union(transform(tile, 1, 0, -30), transform(wm, 1, 240 + T_GAP, 0)))
    lx0, ly0, lx1, ly1 = lock.bounds
    lock = finish(transform(lock, 1, -lx0, -ly0))
    write_svg("lockup.svg", lock, int(lx1 - lx0), int(ly1 - ly0),
              "Soli — lockup orizzontale: tessera (monogramma in negativo) + wordmark, spazio 6,4 u.")
    lint("lockup.svg", lock, 10)
    V_GAP = 56
    lockv = finish(union(transform(tile, 1, (WM_W - 240) // 2, L_H + 3 + V_GAP), wm))
    vx0, vy0, vx1, vy1 = lockv.bounds
    lockv = finish(transform(lockv, 1, -vx0, -vy0))
    write_svg("lockup-verticale.svg", lockv, int(vx1 - vx0), int(vy1 - vy0),
              "Soli — lockup verticale: tessera sopra, wordmark sotto, spazio 5,6 u.")
    lint("lockup-verticale.svg", lockv, 10)

    # confronto: stessi controlli di forma sul mark del giro 2 (A2-piega)
    g2 = _d_of(os.path.join(GIRO2, "A2-piega", "mark.svg"))
    cub = [s[1:] for cont in parse_d(g2) for s in cont if s[0] == "C"]
    LOG.append(f"\n== giro 2, A2-piega/mark.svg (stessi controlli) ==\n  cubiche con cambio di segno di κ: "
               f"{sum(1 for c in cub if k_flips(c))} su {len(cub)}")
    with open(os.path.join(HERE, "lint.txt"), "w") as f:
        f.write("\n".join(LOG) + "\n")
    print("\n".join(LOG))
    if "--no-sheet" not in sys.argv:
        write_sheet(C)


if __name__ == "__main__":
    if "--cerca" in sys.argv:
        G, H, c = cerca()
        print("GEO =", G, "\nHANDLES =", H, "\ncosto", round(c, 2))
    else:
        main()
