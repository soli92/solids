"""Base di costruzione del master B (D1-04 Ṡ), SECONDO GIRO — F3.

NON è il master definitivo: è la base da cui l'autore rifinisce a mano il master (brief §E).
Risponde alla pre-revisione G3 (design/logo/tests/g3-prerevisione.md, finding B1-B8).

Uso (dalla cartella di questo file):
    <venv>/bin/python -I _build.py      # scrive tutti gli SVG, lint.txt e sheet.html
Poi lo screenshot del foglio (vedi prompt.md) produce sheet.png.

Il primo giro (cartella superiore) NON viene modificato: qui si leggono solo i suoi SVG, per il confronto nel foglio.

Metodo (come al giro 1)
- Nessun tracciato preso da un font e nessun ricalco: ogni lettera è definita qui da nodi espliciti, con misure in u.
- Coordinate di lavoro in unità di disegno, y verso l'alto, base y = 0; l'SVG capovolge l'asse.
- Ogni SVG esce con un solo <path fill="currentColor">: unione/sottrazione con skia-pathops, contorni orientati.

Tre varianti della S (tutte con lo stesso punto, l'unico accento):
- V1 «Asse»   terminali tagliati in verticale SULL'ASSE del punto, nel punto più alto/basso della curva
- V2 «45»     terminali tagliati a 45° lungo la normale alla curva (un solo angolo, nitido sulla griglia di pixel)
- V3 «Spina»  spina spessa quanto il diametro del punto, terminali piatti a 3/4 della larghezza (PROPOSTA)
"""
import math
import os
import sys

import pathops

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GIRO1 = os.path.dirname(HERE)

# ======================================================================================
# 1. Unità e misure (u = 40 unità di disegno, come al giro 1)
# ======================================================================================
U = 40
H = 14 * U          # maiuscole 560 (invariato)
OV = 10             # overshoot dei tondi 0.25 u (invariato)
V = 110             # aste dritte 2.75 u (giro 1: 3 u) -> V/H 0.196: meno «blocco da banca»
HB = 98             # braccio della L: 89% di V
VR = 116            # verticali curvi 2.9 u (+5% su V)
HR = 100            # orizzontali curvi 2.5 u (86% di VR)
XH = 420            # altezza x 10.5 u (0.75 di H; Archivo 700: 0.77)
VRL, HRL = 112, 94  # tondi minuscoli (la o): un filo più leggeri dei maiuscoli
D = 140             # punto 3.5 u (giro 1: 4 u): 1.27 V
D_OV = 3            # overshoot del punto per lato (diametro disegnato 146)
G = 60              # luce fra la lettera e il punto 1.5 u (giro 1: 2 u)
ASC = XH + G + D    # ascendente della l = sommità nominale del punto della i = 620 (15.5 u)
DOT_CY_LC = XH + G + D // 2   # centro del punto sulla i minuscola = 550
DOT_CY_CAP = H + G + D // 2   # centro del punto sopra la maiuscola (İ e monogramma) = 690


# ======================================================================================
# 2. Primitive
# ======================================================================================
class Contour:
    def __init__(self, start):
        self.start = start
        self.segs = []

    def L(self, p):
        self.segs.append(("L", p))
        return self

    def C(self, c1, c2, p):
        self.segs.append(("C", c1, c2, p))
        return self

    def reversed(self):
        pts = [self.start] + [sg[-1] for sg in self.segs]
        out = Contour(pts[-1])
        for i in range(len(self.segs) - 1, -1, -1):
            sg, prev = self.segs[i], pts[i]
            if sg[0] == "L":
                out.L(prev)
            else:
                out.C(sg[2], sg[1], prev)
        return out

    def map(self, f):
        out = Contour(f(*self.start))
        for sg in self.segs:
            if sg[0] == "L":
                out.L(f(*sg[1]))
            else:
                out.C(f(*sg[1]), f(*sg[2]), f(*sg[3]))
        return out

    def to_path(self, path=None):
        if path is None:
            path = pathops.Path()
        path.moveTo(*self.start)
        for s in self.segs:
            if s[0] == "L":
                path.lineTo(*s[1])
            else:
                path.cubicTo(*s[1], *s[2], *s[3])
        path.close()
        return path


def P(*contours):
    p = pathops.Path()
    for c in contours:
        c.to_path(p)
    return p


def ellipse(cx, cy, rx, ry, k, hole=False):
    kx, ky = round(k * rx), round(k * ry)
    c = Contour((cx + rx, cy))
    c.C((cx + rx, cy + ky), (cx + kx, cy + ry), (cx, cy + ry))
    c.C((cx - kx, cy + ry), (cx - rx, cy + ky), (cx - rx, cy))
    c.C((cx - rx, cy - ky), (cx - kx, cy - ry), (cx, cy - ry))
    c.C((cx + kx, cy - ry), (cx + rx, cy - ky), (cx + rx, cy))
    return c.reversed() if hole else c


def rect(x0, y0, x1, y1):
    return Contour((x0, y0)).L((x1, y0)).L((x1, y1)).L((x0, y1))


def dot(cx, cy, d=D, ov=D_OV):
    r = d // 2 + ov
    return ellipse(cx, cy, r, r, 0.5523)


def pixel_dot(x0, y0, side, hl):
    """Punto delle small: cerchio a nodi interi, 4 nodi sugli estremi (niente ottagono).
    lato pari -> centro su un nodo intero della griglia; hl = maniglia intera."""
    r = side // 2
    cx, cy = x0 + r, y0 + r
    c = Contour((cx + r, cy))
    c.C((cx + r, cy + hl), (cx + hl, cy + r), (cx, cy + r))
    c.C((cx - hl, cy + r), (cx - r, cy + hl), (cx - r, cy))
    c.C((cx - r, cy - hl), (cx - hl, cy - r), (cx, cy - r))
    c.C((cx + hl, cy - r), (cx + r, cy - hl), (cx + r, cy))
    return c


def _assemble(half, cut_from_A, w, h, ox, oy):
    """half: segmenti della prima metà, da A fino a rot(B). La seconda metà è la prima ruotata di 180°."""
    def rot(pt):
        return (w - pt[0], h - pt[1])
    segs = list(half) + [("L", rot(cut_from_A))] + [("C",) + tuple(rot(q) for q in sg[1:]) for sg in half]
    c = Contour((cut_from_A[0] + ox, cut_from_A[1] + oy))
    for sg in segs:
        if sg[0] == "L":
            c.L((sg[1][0] + ox, sg[1][1] + oy))
        else:
            c.C(*[(q[0] + ox, q[1] + oy) for q in sg[1:]])
    return c


# ======================================================================================
# 3. Le S del secondo giro
# ======================================================================================
def S_flat(p, ox=0, oy=0):
    """S a terminali «piatti» (V1 Asse e V3 Spina): il terminale è tagliato in verticale nel punto in cui il tratto
    è orizzontale, cioè sull'estremo alto (e basso) della curva. Angolo fra taglio e contorno: 90° esatti.
    8 nodi: A, L_o, R_i', B', taglio, A', R_o', L_i, B (tutti estremi o spigoli del taglio).
      A = (w/2 + e, h)        terminale alto, esterno (estremo alto della S)
      B = (w/2 + e, h - hr)   terminale alto, interno
      L_o = (0, yb)           estremo sinistro esterno della pancia alta
      L_i = (vr, ybi)         estremo sinistro interno della pancia alta
    e = 0 (V1): il taglio cade sull'asse della S, che è l'asse del punto."""
    w, h, e = p["w"], p["h"], p["e"]

    def rot(pt):
        return (w - pt[0], h - pt[1])
    A = (w // 2 + e, h); B = (w // 2 + e, h - p["hr"])
    L_o = (0, p["yb"]); L_i = (p["vr"], p["ybi"])
    half = [
        ("C", (A[0] - p["kA"], h), (0, L_o[1] + p["kL"]), L_o),                       # sommità -> fianco sx
        ("C", (0, L_o[1] - p["ksp"]), rot((L_i[0], L_i[1] - p["kspi"])), rot(L_i)),   # spina: una sola curva
        ("C", rot((L_i[0], L_i[1] + p["kli"])), rot((B[0] - p["kB"], B[1])), rot(B)),  # pancia bassa, interno
    ]
    return _assemble(half, A, w, h, ox, oy)


def arc_ctrl(cx, cy, rx, ry, a0, a1):
    """Cubica che approssima l'arco d'ellisse da a0 ad a1 (radianti, con segno): (P1, P2, P3)."""
    k = 4 / 3 * math.tan((a1 - a0) / 4)
    p0 = (cx + rx * math.cos(a0), cy + ry * math.sin(a0))
    p3 = (cx + rx * math.cos(a1), cy + ry * math.sin(a1))
    p1 = (p0[0] - k * rx * math.sin(a0), p0[1] + k * ry * math.cos(a0))
    p2 = (p3[0] + k * rx * math.sin(a1), p3[1] - k * ry * math.cos(a1))
    return p1, p2, p3


def S_cut45(p, ox=0, oy=0, rnd=round):
    """S a terminali tagliati lungo la normale (V2): il terminale finisce a 45° sulla pancia, il taglio è
    perpendicolare al tratto, quindi a 90° sul contorno (niente becco). Pancia alta: ellissi concentriche,
    centro (ct, yc). 12 nodi come al giro 1, ma il taglio è obliquo."""
    w, h, ct, yc = p["w"], p["h"], p["ct"], p["yc"]
    rxo, ryo = ct, h - yc
    rxi, ryi = ct - p["vr"], h - p["hr"] - yc
    th = math.radians(p["theta"])
    A = (ct + rxo * math.cos(th), yc + ryo * math.sin(th))
    # B: sull'ellisse interna, lungo la normale all'esterna in A
    n = (math.cos(th) / rxo, math.sin(th) / ryo)
    nl = math.hypot(*n); n = (n[0] / nl, n[1] / nl)
    lo, hi = 0.0, 400.0
    for _ in range(60):
        t = (lo + hi) / 2
        x, y = A[0] - t * n[0], A[1] - t * n[1]
        if ((x - ct) / rxi) ** 2 + ((y - yc) / ryi) ** 2 > 1:
            lo = t
        else:
            hi = t
    B = (A[0] - lo * n[0], A[1] - lo * n[1])
    thb = math.atan2((B[1] - yc) / ryi, (B[0] - ct) / rxi)
    half_pi = math.pi / 2
    sq = p.get("sq", 1.0)  # >1 squadra un poco i quarti (maniglie più lunghe)

    def R(pt):
        return (rnd(pt[0]), rnd(pt[1]))

    def rot(pt):
        return (w - pt[0], h - pt[1])
    a1, a2, To = arc_ctrl(ct, yc, rxo, ryo, th, half_pi)
    L_o = (0, yc); L_i = (p["vr"], yc)
    kq = 0.5523 * sq
    Ti = (ct, h - p["hr"])
    b1, b2, Bi = arc_ctrl(ct, yc, rxi, ryi, half_pi, thb)
    half = [
        ("C", R(a1), R(a2), R(To)),
        ("C", R((ct - kq * rxo, h)), R((0, yc + kq * ryo)), R(L_o)),
        ("C", R((0, yc - p["ksp"])), R(rot((L_i[0], L_i[1] - p["kspi"]))), R(rot(L_i))),
        ("C", R(rot((L_i[0], yc + kq * ryi))), R(rot((ct - kq * rxi, Ti[1]))), R(rot(Ti))),
        ("C", R(rot(b1)), R(rot(b2)), R(rot(Bi))),
    ]
    return _assemble(half, R(A), w, h, ox, oy), dict(A=A, B=B)


# Parametri delle S master (scatola w × h, h comprende l'overshoot sopra e sotto)
SH = H + 2 * OV   # 580
S_V1 = dict(w=480, h=SH, e=0, hr=HR, vr=VR, yb=410, ybi=420,
            kA=170, kL=96, ksp=170, kspi=70, kli=34, kB=70)
S_V3 = dict(w=460, h=SH, e=104, hr=HR - 4, vr=VR - 6, yb=404, ybi=436,
            kA=230, kL=96, ksp=170, kspi=60, kli=30, kB=150)   # spina 147 = diametro disegnato del punto (146)
S_V2 = dict(w=460, h=SH, ct=230, yc=404, vr=VR, hr=HR, theta=40, ksp=172, kspi=70, sq=1.04)


def S_master(var, ox=0, oy=0):
    if var == "V1":
        return S_flat(S_V1, ox, oy), S_V1["w"]
    if var == "V3":
        return S_flat(S_V3, ox, oy), S_V3["w"]
    c, _ = S_cut45(S_V2, ox, oy)
    return c, S_V2["w"]


# ======================================================================================
# 4. Altre lettere
# ======================================================================================
def glyph_o(x0):
    rx, ry = 222, XH // 2 + OV
    cx, cy = x0 + rx, XH // 2
    return [ellipse(cx, cy, rx, ry, 0.58), ellipse(cx, cy, rx - VRL, ry - HRL, 0.565, hole=True)], 2 * rx


def glyph_l(x0):
    return [rect(x0, 0, x0 + V, ASC)], V


def glyph_i(x0):
    return [rect(x0, 0, x0 + V, XH), dot(x0 + V // 2, DOT_CY_LC)], V


def glyph_O(x0):
    rx, ry = 272, H // 2 + OV
    cx, cy = x0 + rx, H // 2
    return [ellipse(cx, cy, rx, ry, 0.585), ellipse(cx, cy, rx - VR, ry - HR, 0.565, hole=True)], 2 * rx


def glyph_L(x0):
    LW = 320
    return [Contour((x0, 0)).L((x0 + LW, 0)).L((x0 + LW, HB)).L((x0 + V, HB)).L((x0 + V, H)).L((x0, H))], LW


def glyph_I(x0):
    return [rect(x0, 0, x0 + V, H), dot(x0 + V // 2, DOT_CY_CAP)], V


SP_LC = {"So": 52, "ol": 66, "li": 84}          # Soli: luci fra le scatole
SP_UC = {"SO": 92, "OL": 120, "LI": 92}         # SOLİ rivisto: tracking più aperto del giro 1 (72/104/60)


def wordmark(var, caps=False):
    out = []
    S, w = S_master(var, 0, -OV)
    out.append(S)
    x = w
    if caps:
        seq = [(SP_UC["SO"], glyph_O), (SP_UC["OL"], glyph_L), (SP_UC["LI"], glyph_I)]
    else:
        seq = [(SP_LC["So"], glyph_o), (SP_LC["ol"], glyph_l), (SP_LC["li"], glyph_i)]
    for gap, fn in seq:
        x += gap
        cs, gw = fn(x)
        out += cs
        x += gw
    return out, x


# ======================================================================================
# 5. Monogramma (estratto del wordmark: S + punto della i, stessa u, stesso diametro, stessa luce G)
# ======================================================================================
MARK = 24 * U


def flatten(contours, steps=24):
    polys = []
    for c in contours:
        pts = [c.start]; cur = c.start
        for sg in c.segs:
            if sg[0] == "L":
                pts.append(sg[1])
            else:
                p0, a, b, p3 = cur, sg[1], sg[2], sg[3]
                for k in range(1, steps + 1):
                    t = k / steps; mt = 1 - t
                    pts.append((mt**3 * p0[0] + 3 * mt * mt * t * a[0] + 3 * mt * t * t * b[0] + t**3 * p3[0],
                                mt**3 * p0[1] + 3 * mt * mt * t * a[1] + 3 * mt * t * t * b[1] + t**3 * p3[1]))
            cur = sg[-1]
        polys.append(pts)
    return polys


def centroid(contours):
    A = cx = cy = 0.0
    for pts in flatten(contours):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            cr = x0 * y1 - x1 * y0
            A += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr
    A /= 2
    return cx / (6 * A), cy / (6 * A)


def bbox(contours):
    xs = [p[0] for poly in flatten(contours) for p in poly]
    ys = [p[1] for poly in flatten(contours) for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def mark_raw(var):
    S, w = S_master(var, 0, -OV)
    return [S, dot(w // 2, DOT_CY_CAP)], w


def mark_placement(var):
    """Come al giro 1: verticale a metà fra centro della scatola e baricentro d'area."""
    cs, w = mark_raw(var)
    x0, y0, x1, y1 = bbox(cs)
    gx, gy = centroid(cs)
    target = ((y0 + y1) / 2 + gy) / 2
    return MARK // 2 - w // 2, int(round(MARK / 2 - target)), dict(bbox_cy=(y0 + y1) / 2, centroid_cy=gy)


def mark_contours(var):
    cs, _ = mark_raw(var)
    dx, dy, _ = mark_placement(var)
    return [c.map(lambda x, y: (x + dx, y + dy)) for c in cs]


def spine_thickness(contour, w, h):
    """Spessore della spina misurato sulla perpendicolare per il centro di rotazione (2 × distanza minima
    dal centro al bordo della spina; per simmetria i due punti più vicini sono allineati col centro)."""
    cx, cy = w / 2, h / 2
    best = 1e9
    for poly in flatten([contour], 200):
        for x, y in poly:
            best = min(best, math.hypot(x - cx, y - cy))
    return 2 * best


# ======================================================================================
# 6. Small: ridisegnate su griglia di pixel, coordinate intere (y verso l'alto, origine in basso a sinistra)
# ======================================================================================
# V1 «Asse»: S 10 × 10 px su x 3-13 (asse x = 8, intero), punto 4 px x 6-10 (asse x = 8), luce 1 px.
SMALL_V1 = {
    16: dict(s=dict(w=10, h=10, e=0, hr=2, vr=3, yb=7, ybi=7, kA=3, kL=2, ksp=3, kspi=1, kli=1, kB=1),
             sx=3, sy=1, dot=(6, 12, 4, 1)),
    24: dict(s=dict(w=14, h=15, e=0, hr=3, vr=4, yb=10, ybi=11, kA=4, kL=3, ksp=5, kspi=2, kli=1, kB=2),
             sx=5, sy=2, dot=(10, 18, 4, 1)),
    32: dict(s=dict(w=18, h=20, e=0, hr=4, vr=5, yb=14, ybi=15, kA=5, kL=3, ksp=6, kspi=2, kli=1, kB=2),
             sx=7, sy=2, dot=(13, 24, 6, 2)),
}
# V3 «Spina» (proposta): spina in px ≈ punto in px dove la griglia lo permette (24: 4.0 / 4; 32: 5.9 / 6);
# a 16 px la spina si ferma a 2.7 px (braccia 2, punto 4): oltre, la spina si autointerseca o chiude i contropunzoni.
SMALL_V3 = {
    16: dict(s=dict(w=10, h=10, e=2, hr=2, vr=3, yb=7, ybi=7, kA=4, kL=2, ksp=4, kspi=1, kli=1, kB=2),
             sx=3, sy=1, dot=(6, 12, 4, 1)),          # S x 3-13, y 1-11; punto x 6-10, y 12-16; asse x = 8
    24: dict(s=dict(w=14, h=15, e=3, hr=3, vr=3, yb=10, ybi=11, kA=6, kL=3, ksp=4, kspi=1, kli=1, kB=4),
             sx=5, sy=2, dot=(10, 19, 4, 1)),         # S x 5-19, y 2-17; luce 2; punto y 19-23; asse x = 12
    32: dict(s=dict(w=18, h=20, e=4, hr=3, vr=4, yb=14, ybi=15, kA=8, kL=3, ksp=6, kspi=1, kli=1, kB=5),
             sx=7, sy=2, dot=(13, 24, 6, 2)),         # S x 7-25, y 2-22; luce 2; punto y 24-30; asse x = 16
}
# V2 a 16 px: l'arco a 40° non si arrotonda bene su 10 px, quindi la metà del contorno è scritta a mano,
# con il taglio a 45° esatti (A (9,9) -> B (7,7): un pixel per riga, l'unico obliquo nitido).
SMALL_V2_16 = dict(w=10, h=10, A=(9, 9), half=[
    ("C", (8, 10), (7, 10), (5, 10)),     # A -> sommità esterna, maniglia in A lungo la tangente (-1, 1)
    ("C", (2, 10), (0, 9), (0, 7)),       # -> fianco sinistro esterno
    ("C", (0, 4), (7, 4), (7, 3)),        # spina -> fianco destro interno della pancia bassa
    ("C", (7, 2), (6, 2), (5, 2)),        # -> fondo interno
    ("C", (4, 2), (4, 2), (3, 3)),        # -> terminale basso interno (rot di B = (7, 7))
], sx=3, sy=1, dot=(6, 12, 4, 1))


def small_contours(var, px):
    if var == "V1":
        cfg = SMALL_V1[px]; S = S_flat(cfg["s"], cfg["sx"], cfg["sy"])
    elif var == "V3":
        cfg = SMALL_V3[px]; S = S_flat(cfg["s"], cfg["sx"], cfg["sy"])
    else:
        cfg = SMALL_V2_16; S = _assemble(cfg["half"], cfg["A"], cfg["w"], cfg["h"], cfg["sx"], cfg["sy"])
    return [S, pixel_dot(*cfg["dot"])]


# ======================================================================================
# 7. App icon e lockup (solo per la variante proposta, V1)
# ======================================================================================
ICON, ICON_SCALE, SAFE, CIRCLE = 1024, 0.66, 0.61, 0.40
PROPOSTA = "V3"


def icon_mark_contours(var=PROPOSTA):
    k = ICON_SCALE
    off = ICON / 2 - k * MARK / 2
    return [c.map(lambda x, y: (int(round(off + k * x)), int(round(off + k * y)))) for c in mark_contours(var)]


LOCK_F, LOCK_GAP = 1.5, 6 * U


def lockup_h(var=PROPOSTA):
    wm, W = wordmark(var)
    mk, w = mark_raw(var)
    dy = H / 2 - LOCK_F * H / 2      # corpo della S del segno e corpo della S del wordmark sulla stessa mediana
    mk2 = [c.map(lambda x, y: (int(round(LOCK_F * x)), int(round(LOCK_F * y + dy)))) for c in mk]
    shift = int(round(LOCK_F * w)) + LOCK_GAP
    return mk2 + [c.map(lambda x, y: (x + shift, y)) for c in wm]


# ======================================================================================
# 8. Uscita SVG e controlli
# ======================================================================================
def fmt(v):
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return ("%.3f" % v).rstrip("0").rstrip(".")


def signed_area(path):
    pts = [p for _, ps in path.segments for p in ps if p is not None]
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) / 2


def orient(path):
    cs = list(path.contours)
    out = pathops.Path()
    for i, c in enumerate(cs):
        x, y = next(iter(c.segments))[1][0]
        depth = sum(1 for j, o in enumerate(cs) if j != i and o.contains((x, y)))
        if (signed_area(c) > 0) != (depth % 2 == 0):
            c.reverse()
        out.addPath(c)
    return out


def cubic_segments(path):
    from fontTools.pens.basePen import BasePen

    class Rec(BasePen):
        def __init__(self):
            super().__init__(None); self.out = []

        def _moveTo(self, p): self.out.append(("M", [p]))
        def _lineTo(self, p): self.out.append(("L", [p]))
        def _curveToOne(self, a, b, c): self.out.append(("C", [a, b, c]))
        def _closePath(self): self.out.append(("Z", []))
    r = Rec(); path.draw(r)
    return r.out


def cubic_interior_extrema(p0, a, b, p3):
    ts = []
    for i in (0, 1):
        q0, q1, q2, q3 = p0[i], a[i], b[i], p3[i]
        A = -q0 + 3 * q1 - 3 * q2 + q3; B = 2 * (q0 - 2 * q1 + q2); C = q1 - q0
        roots = []
        if abs(A) < 1e-9:
            if abs(B) > 1e-9:
                roots = [-C / B]
        else:
            disc = B * B - 4 * A * C
            if disc >= 0:
                r = disc ** 0.5; roots = [(-B + r) / (2 * A), (-B - r) / (2 * A)]
        ts += [t for t in roots if 0.02 < t < 0.98]
    return ts


def corner_angles(segs):
    """Angolo interno (gradi) a ogni nodo non liscio: il minimo dice se ci sono becchi."""
    out = []
    contours, cur = [], None
    for verb, pts in segs:
        if verb == "M":
            cur = [pts[0], []]; contours.append(cur)
        elif verb in ("L", "C"):
            cur[1].append((verb, pts))
    for start, ss in contours:
        nodes = [start] + [s[1][-1] for s in ss]
        if nodes[-1] != start:
            ss = ss + [("L", [start])]; nodes.append(start)
        n = len(ss)
        for i in range(n):
            s_in, s_out = ss[i - 1], ss[i]
            node = nodes[i]
            prev_node = nodes[i - 1]
            pin = s_in[1][1] if s_in[0] == "C" and s_in[1][1] != node else (s_in[1][0] if s_in[0] == "C" and s_in[1][0] != node else prev_node)
            pout = s_out[1][0] if s_out[0] == "C" and s_out[1][0] != node else (s_out[1][1] if s_out[0] == "C" else s_out[1][-1])
            v1 = (pin[0] - node[0], pin[1] - node[1]); v2 = (pout[0] - node[0], pout[1] - node[1])
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            if l1 < 1e-9 or l2 < 1e-9:
                continue
            ang = math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))))
            if ang < 175:
                out.append((round(ang, 1), (round(node[0], 1), round(node[1], 1))))
    return out


def lint(name, segs, need_int):
    nodes = nonint = extrema = ncont = 0
    cur = None
    for verb, pts in segs:
        if verb == "M":
            ncont += 1
        if verb in ("M", "L", "C"):
            nodes += 1
        for p in pts:
            if any(abs(v - round(v)) > 1e-6 for v in p):
                nonint += 1
        if verb == "C" and cur is not None:
            extrema += len(cubic_interior_extrema(cur, *pts))
        if pts:
            cur = pts[-1]
    angs = corner_angles(segs)
    amin = min(angs)[0] if angs else None
    rep = (f"{name}: contorni {ncont}, nodi {nodes}, coordinate non intere {nonint}, "
           f"estremi senza nodo {extrema}, angolo minimo agli spigoli {amin}°")
    if need_int and nonint:
        rep += "  <-- ATTENZIONE: la small deve avere solo coordinate intere"
    return rep


LINT = []


def write_svg(name, contours, box, comment, need_int=False, subtract=None):
    path = pathops.simplify(P(*contours))
    if subtract:
        path = pathops.op(path, P(*subtract), pathops.PathOp.DIFFERENCE)
    path = orient(path)
    segs = cubic_segments(path)
    LINT.append(lint(name, segs, need_int))
    x0, y0, x1, y1 = box
    d = []
    for verb, pts in segs:
        q = [(fmt(x - x0), fmt(y1 - y)) for x, y in pts]
        if verb == "M":
            d.append("M%s %s" % q[0])
        elif verb == "L":
            d.append("L%s %s" % q[0])
        elif verb == "C":
            d.append("C%s %s %s %s %s %s" % (q[0] + q[1] + q[2]))
        else:
            d.append("Z")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(x1 - x0)} {fmt(y1 - y0)}">\n'
           f'<!-- {comment} -->\n<path fill="currentColor" d="{"".join(d)}"/>\n</svg>\n')
    with open(os.path.join(HERE, name), "w") as f:
        f.write(svg)


NOTE = "Base di costruzione F3, candidato B giro 2: NON e' il master definitivo, va rifinita a mano dall'autore."
NOMI = {"V1": "v1-asse", "V2": "v2-45", "V3": "v3-spina"}


def int_box(cs):
    x0, y0, x1, y1 = bbox(cs)
    return (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))


def build():
    for var, nm in NOMI.items():
        wm, W = wordmark(var)
        write_svg(f"{nm}-wordmark.svg", wm, int_box(wm), f"Wordmark Soli, S {var}. u = {U}. {NOTE}")
        write_svg(f"{nm}-mark.svg", mark_contours(var), (0, 0, MARK, MARK), f"Monogramma S puntata {var}, 24 u. {NOTE}")
        write_svg(f"{nm}-mark-small-16.svg", small_contours(var, 16), (0, 0, 16, 16),
                  f"Monogramma small 16 px {var}, coordinate intere. {NOTE}", need_int=True)
    nm = NOMI[PROPOSTA]
    wm, W = wordmark(PROPOSTA, caps=True)
    write_svg(f"{nm}-wordmark-SOLI.svg", wm, int_box(wm), f"Prova SOLI maiuscolo rivisto, S {PROPOSTA}. {NOTE}")
    for px in (24, 32):
        write_svg(f"{nm}-mark-small-{px}.svg", small_contours(PROPOSTA, px), (0, 0, px, px),
                  f"Monogramma small {px} px, coordinate intere. {NOTE}", need_int=True)
    write_svg(f"{nm}-appicon-1024.svg", [rect(0, 0, ICON, ICON)], (0, 0, ICON, ICON),
              f"App icon 1024: fondo pieno, segno in negativo a {ICON_SCALE}x. {NOTE}", subtract=icon_mark_contours())
    lk = lockup_h()
    write_svg(f"{nm}-lockup.svg", lk, int_box(lk), f"Lockup orizzontale: segno {LOCK_F}x, luce 6 u. {NOTE}")


def icon_checks():
    mk = icon_mark_contours()
    x0, y0, x1, y1 = bbox(mk)
    lo, hi = ICON * (1 - SAFE) / 2, ICON * (1 + SAFE) / 2
    rmax = max(math.hypot(x - ICON / 2, y - ICON / 2) for poly in flatten(mk) for x, y in poly)
    # coordinate SVG (y verso il basso), quelle che si leggono nel file
    svg_box = (round(x0), round(ICON - y1), round(x1), round(ICON - y0))
    return dict(svg_box=svg_box, safe=(round(lo, 1), round(hi, 1)),
                margini_zona_sicura=(round(x0 - lo), round(ICON - y1 - lo), round(hi - x1), round(hi - (ICON - y0))),
                centro_box_svg_y=round(ICON - (y0 + y1) / 2, 1),
                rmax=round(rmax, 1), rlim=CIRCLE * ICON, in_circle=rmax <= CIRCLE * ICON)


def report():
    lines = list(LINT)
    for var in NOMI:
        S, w = S_master(var)
        p = {"V1": S_V1, "V2": S_V2, "V3": S_V3}[var]
        dx, dy, info = mark_placement(var)
        lines.append(f"{var}: spina {spine_thickness(S, w, p['h']):.0f} unità ({spine_thickness(S, w, p['h']) / U:.2f} u); "
                     f"monogramma traslato di ({dx}, {dy})")
    _, info = S_cut45(S_V2)
    lines.append(f"V2: terminale A {tuple(round(v) for v in info['A'])}, B {tuple(round(v) for v in info['B'])}")
    lines.append(f"app icon ({PROPOSTA}): {icon_checks()}")
    return lines


if __name__ == "__main__":
    build()
    lines = report()
    with open(os.path.join(HERE, "lint.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    if "--no-sheet" not in sys.argv:
        sys.path.insert(0, HERE)
        import _sheet  # noqa: E402
        _sheet.main(lines)
