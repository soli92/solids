"""Master B V3 «Spina» — RIFINITURA (F3, brief v1.3 §E.1: rifinitura delegata ad agenti).

Parte da giro2/_build.py (S_flat, V3) e la ridisegna secondo master/RIFINITURA.md §2 «B V3» e
tests/g3-prerevisione.md §5 e §7 (finding B). Le scelte e i motivi sono in note.md.

Uso (dalla cartella di questo file):
    <venv>/bin/python -I _build.py          # scrive gli SVG, lint.txt e sheet.html
    chrome-headless-shell --headless --disable-gpu --hide-scrollbars --window-size=1600,4700 --screenshot=sheet.png file://.../sheet.html

Metodo
- Nessun tracciato preso da un font: ogni lettera è definita qui da nodi espliciti (Archivo è solo un riferimento
  di proporzione, letto a occhio; questo script non apre file di font). fontTools serve solo a leggere i segmenti.
- Coordinate di lavoro in unità di disegno, y verso l'alto, base y = 0; l'SVG capovolge l'asse.
- Un solo <path fill="currentColor"> per file: unione/sottrazione con skia-pathops, contorni orientati.
- Le maniglie oblique sono multipli interi di un vettore di direzione intero: tangenti esatte con coordinate intere.
"""
import html
import math
import os
import re
import sys

import pathops

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GIRO2 = os.path.join(os.path.dirname(HERE), "giro2")

# ======================================================================================
# 1. Unità e misure (u = 40 unità, come ai giri 1 e 2)
# ======================================================================================
U = 40
H = 14 * U            # maiuscole 560
OV = 10               # overshoot dei tondi 0.25 u
V = 110               # aste dritte 2.75 u (V/H 0.196)
XH = 420              # altezza x 10.5 u
VRL, HRL = 112, 94    # tondi minuscoli (la o)
G = 60                # luce lettera -> punto 1.5 u
D_OV = 3              # overshoot del punto per lato

# Punto: scelta fra 3.25 / 3.5 / 3.75 u (note.md §4). Le prove sono nel foglio, §3.
DOT_CHOICES = {"3.25": 130, "3.5": 140, "3.75": 150}
DOT = "3.25"


def dims(dot_key=None):
    D = DOT_CHOICES[dot_key or DOT]
    ASC = XH + G + D
    return dict(D=D, DD=D + 2 * D_OV, ASC=ASC, DOT_CY_LC=XH + G + D // 2, DOT_CY_CAP=H + G + D // 2)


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


def ellipse(cx, cy, rx, ry, k, hole=False, ky=None):
    kx, kyy = round(k * rx), round((ky if ky is not None else k) * ry)
    c = Contour((cx + rx, cy))
    c.C((cx + rx, cy + kyy), (cx + kx, cy + ry), (cx, cy + ry))
    c.C((cx - kx, cy + ry), (cx - rx, cy + kyy), (cx - rx, cy))
    c.C((cx - rx, cy - kyy), (cx - kx, cy - ry), (cx, cy - ry))
    c.C((cx + kx, cy - ry), (cx + rx, cy - kyy), (cx + rx, cy))
    return c.reversed() if hole else c


def rect(x0, y0, x1, y1):
    return Contour((x0, y0)).L((x1, y0)).L((x1, y1)).L((x0, y1))


def dot(cx, cy, dd):
    r = dd // 2
    return ellipse(cx, cy, r, r, 0.5523)


def pixel_dot(x0, y0, side, hl):
    """Punto delle small: cerchio a nodi interi, 4 nodi sugli estremi; lato pari -> centro su un nodo intero."""
    r = side // 2
    cx, cy = x0 + r, y0 + r
    c = Contour((cx + r, cy))
    c.C((cx + r, cy + hl), (cx + hl, cy + r), (cx, cy + r))
    c.C((cx - hl, cy + r), (cx - r, cy + hl), (cx - r, cy))
    c.C((cx - r, cy - hl), (cx - hl, cy - r), (cx, cy - r))
    c.C((cx + hl, cy - r), (cx + r, cy - hl), (cx + r, cy))
    return c


def add(p, v, m=1):
    return (p[0] + m * v[0], p[1] + m * v[1])


# ======================================================================================
# 3. La S rifinita
# ======================================================================================
def int_dir(v, lim=12):
    """Vettore intero piccolo (|componenti| <= lim) con la direzione più vicina a v."""
    best = None
    ang = math.atan2(v[1], v[0])
    for a in range(-lim, lim + 1):
        for b in range(-lim, lim + 1):
            if (a, b) == (0, 0) or math.gcd(abs(a), abs(b)) != 1:
                continue
            e = abs(math.atan2(b, a) - ang)
            if best is None or e < best[0] - 1e-12:
                best = (e, (a, b))
    return best[1]


def split_spine(Lo, k1, R, k2, lim=12, nudge=(0, 0), flat=0.0):
    """La spina come una sola cubica Lo -> R (maniglie verticali k1 e k2, come al giro 2), spezzata nel FLESSO:
    due cubiche senza cambio di segno della curvatura. Il nodo di flesso e le maniglie si arrotondano a interi,
    con le maniglie del flesso lungo un vettore intero (tangente esatta). Ritorna (Io, dsp, kI1, kI2, (h1, h2))."""
    P0, P1, P2, P3 = Lo, (Lo[0], Lo[1] - k1), (R[0], R[1] + k2), R
    prev = None
    t = 0.5
    for k in range(1, 2000):
        tt = k / 2000
        c = curvature(P0, P1, P2, P3, tt)
        if prev is not None and (c > 0) != (prev > 0):
            t = tt
            break
        prev = c
    lerp = lambda a, b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a1, a2, a3 = lerp(P0, P1), lerp(P1, P2), lerp(P2, P3)
    b1, b2 = lerp(a1, a2), lerp(a2, a3)
    m = lerp(b1, b2)
    Io = (int(round(m[0])), int(round(m[1])))
    ang = math.atan2(b2[1] - b1[1], b2[0] - b1[0]) + math.radians(flat)
    dsp = int_dir((math.cos(ang), math.sin(ang)), lim)
    n = math.hypot(*dsp)
    kI1 = max(1, int(round(math.hypot(m[0] - b1[0], m[1] - b1[1]) / n)))
    kI2 = max(1, int(round(math.hypot(b2[0] - m[0], b2[1] - m[1]) / n)))
    # nel flesso esatto la maniglia lontana è allineata alla tangente (curvatura 0): l'arrotondamento la farebbe
    # cadere dal lato sbagliato. `nudge` accorcia di poche unità le due maniglie verticali (Lo, R): le maniglie lontane passano dal lato convesso.
    return Io, dsp, kI1, kI2, (int(round(a1[1])) + nudge[0], int(round(a3[1])) - nudge[1])


def S_ref(p, ox=0, oy=0):
    """S «Spina» rifinita, simmetrica per rotazione di 180° attorno a (w/2, h/2). Un solo contorno, 14 nodi.

    Mezza S (poi ruotata), nel verso del contorno:
      A  (xa, h - da)        terminale alto, esterno: la sommità SCENDE di da verso il taglio (non è un braccio piatto)
      T  (xt, h)             estremo alto esterno (maniglie orizzontali)
      Lo (0, yb)             estremo sinistro esterno della pancia alta (maniglie verticali)
      Io                     flesso del bordo basso-sinistro della spina (nodo: niente cambio di curvatura in una cubica)
      R  = rot(Li)           estremo destro interno della pancia bassa
      rot(Ti), rot(B)        fondo interno e terminale basso interno
    Interno della pancia alta (ruotato nella seconda metà): Li (vr, ybi) -> Ti (xti, h - hr) -> B (xa, h - da - tb).
    Taglio del terminale: verticale (A sopra B, stessa x). Angoli: 90° + pendenza fuori, 90° - pendenza dentro.
    Spina: o data a mano (Io, dsp, kI1, kI2, kL2, kR: small) o costruita da una sola cubica e spezzata nel flesso
    (ksp, kspi: master)."""
    w, h = p["w"], p["h"]

    def rot(pt):
        return (w - pt[0], h - pt[1])
    xa = p["xa"]
    A = (xa, h - p["da"]); B = (xa, h - p["da"] - p["tb"])
    T = (p["xt"], h); Ti = (p["xti"], h - p["hr"])
    Lo = (0, p["yb"]); Li = (p["vr"], p["ybi"])
    R = rot(Li)
    if "Io" in p:
        Io, dsp, kI1, kI2 = p["Io"], p["dsp"], p["kI1"], p["kI2"]
        h1, h2 = Lo[1] - p["kL2"], R[1] + p["kR"]
    else:
        Io, dsp, kI1, kI2, (h1, h2) = split_spine(Lo, p["ksp"], R, p["kspi"], nudge=(p.get("nL", 0), p.get("nR", 0)),
                                                  flat=p.get("flat", 0.0))
    da_, db_ = p["dA"], p["dB"]         # direzioni (intere) della tangente ai terminali, verso sinistra-alto
    half = [
        ("C", add(A, da_, p["kA"]), (T[0] + p["kT1"], h), T),                     # terminale -> sommità
        ("C", (T[0] - p["kT2"], h), (0, Lo[1] + p["kL1"]), Lo),                  # sommità -> fianco sinistro
        ("C", (0, h1), add(Io, dsp, -kI1), Io),                                   # fianco -> flesso della spina
        ("C", add(Io, dsp, kI2), (R[0], h2), R),                                  # flesso -> interno pancia bassa
        ("C", rot((Li[0], Li[1] + p["ki1"])), rot((Ti[0] - p["ki2"], Ti[1])), rot(Ti)),
        ("C", rot((Ti[0] + p["ki3"], Ti[1])), rot(add(B, db_, p["kB"])), rot(B)),
    ]
    segs = list(half) + [("L", rot(A))] + [("C",) + tuple(rot(q) for q in sg[1:]) for sg in half]
    c = Contour((A[0] + ox, A[1] + oy))
    for sg in segs:
        if sg[0] == "L":
            c.L((sg[1][0] + ox, sg[1][1] + oy))
        else:
            c.C(*[(q[0] + ox, q[1] + oy) for q in sg[1:]])
    return c


SH = H + 2 * OV      # 580


def solve_ksp(p, target):
    """Cerca ksp (intero) perché lo spessore della spina sia il diametro disegnato del punto."""
    best = None
    for k in range(40, 320, 2):
        q = dict(p); q["ksp"] = k
        th = spine_thickness(S_ref(q), q["w"], q["h"])
        if best is None or abs(th - target) < best[0]:
            best = (abs(th - target), k)
    return best[1]


_KSP = {}

S_BASE = dict(w=468, h=SH,
              xa=352, da=34, tb=100, dA=(-2, 1), dB=(-2, 1),     # terminale: taglio verticale a 8.8 u, sommità che scende
              xt=220, xti=244, hr=108,                           # sommità esterna e interna
              yb=384, vr=122, ybi=432,                           # fianco sinistro: esterno più basso dell'interno (asse obliquo)
              kA=16, kT1=58, kT2=136, kL1=98,                    # maniglie esterne (pettine: T continuo, Lo 1:2)
              kspi=56, flat=3, nL=-12, nR=0,                     # spina: una cubica spezzata nel flesso (ksp risolto)
              ki1=26, ki2=46, ki3=49, kB=10)                     # interno (pettine: R e Ti continui)


def S_params(dot_key=None, **over):
    """Parametri della S master. La spina segue il diametro DISEGNATO del punto (D + 2·D_OV)."""
    dd = dims(dot_key)["DD"]
    p = dict(S_BASE, **over)
    key = (dot_key or DOT, tuple(sorted(over.items())))
    if key not in _KSP:
        _KSP[key] = solve_ksp(dict(p, ksp=170), dd)
    p["ksp"] = _KSP[key]
    return p


def S_master(dot_key=None, ox=0, oy=0):
    p = S_params(dot_key)
    return S_ref(p, ox, oy), p["w"]


# ======================================================================================
# 4. Altre lettere e wordmark
# ======================================================================================
O_RX = 214           # o: 428 di larghezza (giro 2: 444); vedi note.md §6


def glyph_o(x0, d):
    rx, ry = O_RX, XH // 2 + OV
    cx, cy = x0 + rx, XH // 2
    return [ellipse(cx, cy, rx, ry, 0.58), ellipse(cx, cy, rx - VRL, ry - HRL, 0.565, hole=True)], 2 * rx


def glyph_l(x0, d):
    return [rect(x0, 0, x0 + V, d["ASC"])], V


def glyph_i(x0, d):
    return [rect(x0, 0, x0 + V, XH), dot(x0 + V // 2, d["DOT_CY_LC"], d["DD"])], V


SP = {"So": 44, "ol": 62, "li": 80}      # luci fra le scatole (giro 2: 52 / 66 / 84); prove capovolte e sfocate: note.md §6


def wordmark(dot_key=None, sp=None, rx=None):
    global O_RX
    sp = sp or SP
    old = O_RX
    if rx:
        O_RX = rx
    d = dims(dot_key)
    S, w = S_master(dot_key, 0, -OV)
    out = [S]
    x = w
    for gap, fn in ((sp["So"], glyph_o), (sp["ol"], glyph_l), (sp["li"], glyph_i)):
        x += gap
        cs, gw = fn(x, d)
        out += cs
        x += gw
    O_RX = old
    return out, x


# ======================================================================================
# 5. Geometria di servizio
# ======================================================================================
def bez(p0, a, b, p3, t):
    mt = 1 - t
    return (mt**3 * p0[0] + 3 * mt * mt * t * a[0] + 3 * mt * t * t * b[0] + t**3 * p3[0],
            mt**3 * p0[1] + 3 * mt * mt * t * a[1] + 3 * mt * t * t * b[1] + t**3 * p3[1])


def bez_d(p0, a, b, p3, t):
    mt = 1 - t
    d1 = tuple(3 * mt * mt * (a[i] - p0[i]) + 6 * mt * t * (b[i] - a[i]) + 3 * t * t * (p3[i] - b[i]) for i in (0, 1))
    d2 = tuple(6 * mt * (b[i] - 2 * a[i] + p0[i]) + 6 * t * (p3[i] - 2 * b[i] + a[i]) for i in (0, 1))
    return d1, d2


def curvature(p0, a, b, p3, t):
    d1, d2 = bez_d(p0, a, b, p3, t)
    n = math.hypot(*d1)
    if n < 1e-9:
        return 0.0
    return (d1[0] * d2[1] - d1[1] * d2[0]) / n**3


def flatten(contours, steps=24):
    polys = []
    for c in contours:
        pts = [c.start]; cur = c.start
        for sg in c.segs:
            if sg[0] == "L":
                pts.append(sg[1])
            else:
                for k in range(1, steps + 1):
                    pts.append(bez(cur, sg[1], sg[2], sg[3], k / steps))
            cur = sg[-1]
        polys.append(pts)
    return polys


def area_signed(pts):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) / 2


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


def ink(contours, steps=48):
    """Area e perimetro (contorni orientati: area con segno)."""
    A = Pm = 0.0
    for pts in flatten(contours, steps):
        A += area_signed(pts)
        Pm += sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return abs(A), Pm


def stroke_colour(contours):
    """Spessore medio del tratto = 2·area/perimetro: misura il «colore» di una lettera indipendente dalla scatola."""
    A, Pm = ink(contours)
    return 2 * A / Pm


def spine_thickness(contour, w, h):
    cx, cy = w / 2, h / 2
    best = min(math.hypot(x - cx, y - cy) for poly in flatten([contour], 300) for x, y in poly)
    return 2 * best


def thickness_profile(contour, w, h, n=16):
    """Spessore del tratto lungo la S, misurato sulla normale: dal bordo esterno della pancia alta (da T, sommità)
    lungo il fianco sinistro e il bordo basso-sinistro della spina fino a R (interno della pancia bassa), si lancia un
    raggio verso l'interno e si misura dove esce dal nero. Una spina «a pancia» ha un minimo prima del centro più
    sottile delle pance; una spina continua cresce senza scendere sotto lo spessore delle pance."""
    poly = flatten([contour], 120)[0]
    edges = list(zip(poly, poly[1:] + poly[:1]))
    segs = contour.segs
    pts = [contour.start] + [s[-1] for s in segs]
    sample = []
    for i in (1, 2, 3):                     # T -> Lo -> Io -> R
        a0, sg = pts[i], segs[i]
        for k in range(0, 30):
            t = k / 30
            q = bez(a0, sg[1], sg[2], sg[3], t)
            d1, _ = bez_d(a0, sg[1], sg[2], sg[3], t)
            nn = math.hypot(*d1) or 1
            # contorno esterno in senso antiorario (y in su): l'interno è a sinistra della tangente
            sample.append((q, (-d1[1] / nn, d1[0] / nn)))
    out = []
    for q, nv in sample:
        best = None
        for (x0, y0), (x1, y1) in edges:
            ex, ey = x1 - x0, y1 - y0
            den = nv[0] * ey - nv[1] * ex
            if abs(den) < 1e-12:
                continue
            t = ((x0 - q[0]) * ey - (y0 - q[1]) * ex) / den
            u = ((x0 - q[0]) * nv[1] - (y0 - q[1]) * nv[0]) / den
            if t > 2 and 0 <= u <= 1 and (best is None or t < best):
                best = t
        out.append(best or 0)
    step = max(1, len(out) // n)
    return [round(v) for v in out[::step]]


# ======================================================================================
# 6. Monogramma
# ======================================================================================
MARK = 24 * U


def mark_raw(dot_key=None):
    d = dims(dot_key)
    S, w = S_master(dot_key, 0, -OV)
    return [S, dot(w // 2, d["DOT_CY_CAP"], d["DD"])], w


def mark_placement(dot_key=None):
    """Come ai giri 1-2: centro verticale a metà fra centro della scatola e baricentro d'area."""
    cs, w = mark_raw(dot_key)
    x0, y0, x1, y1 = bbox(cs)
    gx, gy = centroid(cs)
    target = ((y0 + y1) / 2 + gy) / 2
    return MARK // 2 - w // 2, int(round(MARK / 2 - target))


def mark_contours(dot_key=None):
    cs, _ = mark_raw(dot_key)
    dx, dy = mark_placement(dot_key)
    return [c.map(lambda x, y: (x + dx, y + dy)) for c in cs]


# ======================================================================================
# 7. Small: disegnate sulla griglia di pixel (coordinate intere, y verso l'alto, origine in basso a sinistra)
#    Stessa costruzione della master (S_ref), con valori in pixel.
# ======================================================================================
SMALL = {
    # 16 px: S 10 × 10 px (x 3-13, y 0-10), punto tondo 4 px (x 6-10, y 11-15): il punto NON tocca il bordo alto
    # (1 px d'aria); la S poggia sul bordo basso. Spina 2.8 px contro punto 4: a 16 px la regola non si tiene.
    # Valori cercati confrontando il raster (8×8 campioni per pixel) con la master ridotta, a lint pulito.
    16: dict(s=dict(w=10, h=10, xa=7, tb=2, yb=7, kA=5, kL=2, kx=7, ky=3, dK=(4, -1), k1=2, k2=1, kv=1, kb=4),
             sx=3, sy=0, dot=(6, 11, 4, 2)),
    # 24 px: S 14 × 15 px (x 5-19, y 2-17), luce 2 px, punto 4 px (x 10-14, y 19-23). Spina 4.0 px = punto 4.
    24: dict(s=dict(w=14, h=15, xa=10, tb=3, yb=10, kA=6, kL=4, kx=11, ky=4, dK=(3, -1), k1=2, k2=3, kv=1, kb=4),
             sx=5, sy=2, dot=(10, 19, 4, 2)),
    # 32 px: S 18 × 20 px (x 7-25, y 3-23), luce 2 px, punto 4 px (x 14-18, y 25-29). Spina 4.7 px, punto 4.
    32: dict(s=dict(w=18, h=20, xa=13, tb=4, yb=14, kA=9, kL=4, kx=14, ky=6, dK=(4, -1), k1=4, k2=1, kv=2, kb=7),
             sx=7, sy=3, dot=(14, 25, 4, 2)),
}


def S_small(p, ox=0, oy=0):
    """S delle small (16-32 px), sulla griglia dei pixel. Stesso disegno della master ridotto all'essenziale:
    terminali piatti (la discesa della sommità, 0.85 u, a queste taglie è meno di un pixel), spina come una sola curva
    convessa dal fianco Lo all'angolo K, dove la controforma finisce contro l'interno della pancia (angolo > 60°).
    Senza K le controforme da 1-2 px non hanno spazio per un estremo arrotondato a coordinate intere.
      A  (xa, h)           terminale alto esterno = sommità (maniglia orizzontale kA)
      Lo (0, yb)           fianco sinistro esterno (maniglie verticali kL, k1)
      K  (kx, ky)          fine della controforma bassa: arriva lungo dK (vettore intero), riparte in verticale (kv)
      rot(B) (w - xa, tb)  terminale basso interno (maniglia orizzontale kb)"""
    w, h = p["w"], p["h"]

    def rot(pt):
        return (w - pt[0], h - pt[1])
    xa = p["xa"]
    A = (xa, h); Lo = (0, p["yb"]); K = (p["kx"], p["ky"]); dK = p["dK"]
    rB = (w - xa, p["tb"])
    half = [
        ("C", (xa - p["kA"], h), (0, Lo[1] + p["kL"]), Lo),
        ("C", (0, Lo[1] - p["k1"]), add(K, dK, -p["k2"]), K),
        ("C", (K[0], K[1] - p["kv"]), (rB[0] + p["kb"], rB[1]), rB),
    ]
    segs = list(half) + [("L", rot(A))] + [("C",) + tuple(rot(q) for q in sg[1:]) for sg in half]
    c = Contour((A[0] + ox, A[1] + oy))
    for sg in segs:
        if sg[0] == "L":
            c.L((sg[1][0] + ox, sg[1][1] + oy))
        else:
            c.C(*[(q[0] + ox, q[1] + oy) for q in sg[1:]])
    return c


def small_contours(px):
    cfg = SMALL[px]
    S = S_small(cfg["s"], cfg["sx"], cfg["sy"]) if "kx" in cfg["s"] else S_ref(cfg["s"], cfg["sx"], cfg["sy"])
    return [S, pixel_dot(*cfg["dot"])]


# ======================================================================================
# 8. App icon e lockup
# ======================================================================================
ICON, ICON_SCALE, SAFE, CIRCLE = 1024, 0.66, 0.61, 0.40
ICON_DY = -14          # in unità dell'icona (y verso l'alto): il segno scende di 14 px rispetto al monogramma


def scaled_mark(k, dot_key=None):
    """Monogramma ricostruito con i PARAMETRI scalati di k e arrotondati (non i nodi): la spina si rispezza nel flesso
    alla nuova scala, così l'arrotondamento non crea flessi dentro una cubica né maniglie storte."""
    p = S_params(dot_key)
    q = {}
    for key, v in p.items():
        if isinstance(v, tuple) or key in ("flat",):
            q[key] = v
        else:
            q[key] = int(round(v * k))
    d = dims(dot_key)

    def clean(c):
        cur = c.start
        for sg in c.segs:
            if sg[0] == "C" and (inflections(cur, *sg[1:]) or cubic_interior_extrema(cur, *sg[1:])):
                return False
            cur = sg[-1]
        return True
    # alla nuova scala l'arrotondamento può spostare una maniglia della spina dal lato sbagliato del flesso:
    # si corregge la spinta (nL, nR) di poche unità, la più piccola che dà un tracciato pulito
    base_nL, base_nR = q["nL"], q["nR"]
    for dn in sorted(((a, b) for a in range(-6, 7) for b in range(-6, 7)), key=lambda t: abs(t[0]) + abs(t[1])):
        q["nL"], q["nR"] = base_nL + dn[0], base_nR + dn[1]
        S = S_ref(q, 0, -int(round(OV * k)))
        if clean(S):
            break
    dd = int(round(d["DD"] * k / 2)) * 2
    cy = int(round(d["DOT_CY_CAP"] * k))
    return [S, dot(q["w"] // 2, cy, dd)], q["w"]


def icon_mark_contours(scale=ICON_SCALE, dy=ICON_DY):
    cs, w = scaled_mark(scale)
    dx0, dy0 = mark_placement()
    off = ICON / 2 - scale * MARK / 2
    tx = int(round(ICON / 2 - w / 2)); ty = int(round(off + scale * dy0 + dy))
    return [c.map(lambda x, y: (x + tx, y + ty)) for c in cs]


LOCK_F, LOCK_GAP = 2.0, 5 * U          # scelta: segno a 2× (note.md §8)
LOCKV_F, LOCKV_GAP = 1.6, 4 * U


def lockup_h(f=None, gap=None):
    f = f or LOCK_F; gap = gap or LOCK_GAP
    wm, W = wordmark()
    mk, w = mark_raw()
    x0, y0, x1, y1 = bbox(mk)
    # il segno è centrato in verticale sul corpo del wordmark (dalla base alla sommità della l)
    mid = dims()["ASC"] / 2
    dy = mid - f * (y0 + y1) / 2
    mk2 = [c.map(lambda x, y: (int(round(f * x)), int(round(f * y + dy)))) for c in mk]
    shift = int(round(f * w)) + gap
    return mk2 + [c.map(lambda x, y: (x + shift, y)) for c in wm]


def lockup_v(f=None, gap=None):
    f = f or LOCKV_F; gap = gap or LOCKV_GAP
    wm, W = wordmark()
    mk, w = mark_raw()
    x0, y0, x1, y1 = bbox(mk)
    wx0, wy0, wx1, wy1 = bbox(wm)
    dx = (wx0 + wx1) / 2 - f * w / 2
    dy = wy1 + gap - f * y0
    return wm + [c.map(lambda x, y: (int(round(f * x + dx)), int(round(f * y + dy)))) for c in mk]


# ======================================================================================
# 9. Uscita SVG
# ======================================================================================
def fmt(v):
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return ("%.3f" % v).rstrip("0").rstrip(".")


def signed_area(path):
    pts = [p for _, ps in path.segments for p in ps if p is not None]
    return area_signed(pts)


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
        def _endPath(self): self.out.append(("E", []))
    r = Rec(); path.draw(r)
    return r.out


def path_d(segs, box):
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
        elif verb == "Z":
            d.append("Z")
    return "".join(d)


# ======================================================================================
# 10. Lint
# ======================================================================================
def contours_of(segs):
    out, cur = [], None
    for verb, pts in segs:
        if verb == "M":
            cur = dict(start=pts[0], ss=[], closed=False); out.append(cur)
        elif verb in ("L", "C"):
            cur["ss"].append((verb, pts))
        elif verb == "Z":
            cur["closed"] = True
    return out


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


def inflections(p0, a, b, p3):
    """Cambi di segno della curvatura dentro la cubica (t in 0.01..0.99)."""
    vals = [curvature(p0, a, b, p3, k / 200) for k in range(2, 199)]
    scale = max(abs(v) for v in vals) or 1
    sgn = [0 if abs(v) < 1e-3 * scale else (1 if v > 0 else -1) for v in vals]
    sgn = [s for s in sgn if s]
    return sum(1 for s0, s1 in zip(sgn, sgn[1:]) if s0 != s1)


def lint_segs(name, segs, need_int):
    cs = contours_of(segs)
    nodes = nonint = extrema = infl = nullh = 0
    open_ = sum(1 for c in cs if not c["closed"])
    angs = []
    orient_err = 0
    polys = []
    for c in cs:
        cur = c["start"]
        nodes += 1
        pts = [cur]
        for verb, ps in c["ss"]:
            for q in ps:
                if any(abs(v - round(v)) > 1e-6 for v in q):
                    nonint += 1
            if verb == "C":
                a, b, e = ps
                extrema += len(cubic_interior_extrema(cur, a, b, e))
                infl += inflections(cur, a, b, e)
                if a == cur or b == e:
                    nullh += 1
                for k in range(1, 25):
                    pts.append(bez(cur, a, b, e, k / 24))
            else:
                pts.append(ps[0])
            nodes += 1 if ps[-1] != c["start"] else 0
            cur = ps[-1]
        polys.append(pts)
        # angoli agli spigoli
        ss = list(c["ss"])
        nd = [c["start"]] + [s[1][-1] for s in ss]
        if nd[-1] != c["start"]:
            ss.append(("L", [c["start"]])); nd.append(c["start"])
        for i in range(len(ss)):
            s_in, s_out, node = ss[i - 1], ss[i], nd[i]
            prev = nd[i - 1]
            if s_in[0] == "C":
                pin = s_in[1][1] if s_in[1][1] != node else s_in[1][0]
            else:
                pin = prev
            pout = (s_out[1][0] if s_out[1][0] != node else s_out[1][1]) if s_out[0] == "C" else s_out[1][-1]
            v1 = (pin[0] - node[0], pin[1] - node[1]); v2 = (pout[0] - node[0], pout[1] - node[1])
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            if l1 < 1e-9 or l2 < 1e-9:
                continue
            ang = math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))))
            if ang < 179:
                angs.append(round(ang, 1))
    # direzioni: contorni esterni (profondità pari) in un verso, controforme nell'altro
    def inside(pt, poly):
        x, y = pt; ins = False
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                ins = not ins
        return ins
    for i, poly in enumerate(polys):
        depth = sum(1 for j, o in enumerate(polys) if j != i and inside(poly[0], o))
        if (area_signed(poly) > 0) != (depth % 2 == 0):
            orient_err += 1
    amin = min(angs) if angs else None
    ok = (open_ == 0 and orient_err == 0 and nonint == 0 and extrema == 0 and infl == 0 and nullh == 0
          and (amin is None or amin >= 60))
    rep = (f"{name}: contorni {len(cs)}, nodi {nodes}, aperti {open_}, versi incoerenti {orient_err}, "
           f"coordinate non intere {nonint}, estremi senza nodo {extrema}, flessi dentro una cubica {infl}, "
           f"maniglie nulle {nullh}, angolo minimo agli spigoli {amin}° -> {'OK' if ok else 'DA CORREGGERE'}")
    return rep, ok


def lint_svg_text(name, text):
    """Controlli sul file: un solo path currentColor, niente stroke/mask/clipPath/transform/width/height/g/text."""
    probs = []
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    if len(re.findall(r"<path\b", text)) != 1:
        probs.append("path != 1")
    if 'fill="currentColor"' not in text:
        probs.append("fill non currentColor")
    for bad in ("stroke", "mask", "clipPath", "transform", "<g", "<text", "<use", "font", "<image"):
        if bad in text:
            probs.append(bad)
    svg_tag = re.search(r"<svg[^>]*>", text).group(0)
    if re.search(r"\s(width|height)=", svg_tag):
        probs.append("width/height")
    return f"{name}: struttura {'OK' if not probs else 'DA CORREGGERE: ' + ', '.join(probs)}", not probs


LINT = []


def write_svg(name, contours, box, comment, subtract=None, need_int=True):
    path = pathops.simplify(P(*contours))
    if subtract:
        path = pathops.op(path, P(*subtract), pathops.PathOp.DIFFERENCE)
    path = orient(path)
    segs = cubic_segments(path)
    r1, ok1 = lint_segs(name, segs, need_int)
    x0, y0, x1, y1 = box
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(x1 - x0)} {fmt(y1 - y0)}">\n'
           f'<!-- {comment} -->\n<path fill="currentColor" d="{path_d(segs, box)}"/>\n</svg>\n')
    r2, ok2 = lint_svg_text(name, svg)
    LINT.append(r1)
    LINT.append("    " + r2)
    with open(os.path.join(HERE, name), "w") as f:
        f.write(svg)
    return segs


def int_box(cs):
    x0, y0, x1, y1 = bbox(cs)
    return (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))


OUT_FILES = ("wordmark.svg", "mark.svg", "mark-small-16.svg", "mark-small-24.svg", "mark-small-32.svg",
             "appicon-1024.svg", "lockup.svg", "lockup-verticale.svg")
NOTE = "Master B V3 Spina, rifinito (F3, brief v1.3 E.1: rifinitura delegata ad agenti). Nessun tracciato da font."


def build():
    wm, W = wordmark()
    write_svg("wordmark.svg", wm, int_box(wm), f"Wordmark Soli. u = {U}. {NOTE}")
    write_svg("mark.svg", mark_contours(), (0, 0, MARK, MARK), f"Monogramma S puntata, 24 u. {NOTE}")
    for px in (16, 24, 32):
        write_svg(f"mark-small-{px}.svg", small_contours(px), (0, 0, px, px),
                  f"Monogramma small {px} px, coordinate intere sulla griglia dei pixel. {NOTE}")
    write_svg("appicon-1024.svg", [rect(0, 0, ICON, ICON)], (0, 0, ICON, ICON),
              f"App icon 1024: fondo pieno, segno in negativo a {ICON_SCALE}x. {NOTE}", subtract=icon_mark_contours())
    lk = lockup_h()
    write_svg("lockup.svg", lk, int_box(lk), f"Lockup orizzontale: segno {LOCK_F}x, luce {LOCK_GAP / U:g} u. {NOTE}")
    lv = lockup_v()
    write_svg("lockup-verticale.svg", lv, int_box(lv), f"Lockup verticale: segno {LOCKV_F}x, luce {LOCKV_GAP / U:g} u. {NOTE}")


# ======================================================================================
# 11. Spaziatura ottica del wordmark (luce fra profili, con profondità limitata)
# ======================================================================================
def profile(contours, y, side):
    xs = []
    for poly in flatten(contours, 40):
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if (y0 > y) != (y1 > y):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    if not xs:
        return None
    return max(xs) if side == "r" else min(xs)


def pair_light(left, right, y0=0, y1=XH, depth=120, n=60):
    """Area di bianco fra due lettere nella fascia [y0, y1], con il bianco oltre `depth` dal bordo di ciascuna scatola
    non contato (le controforme profonde non entrano nella luce). In u²/u: area media per unità di altezza."""
    lx1 = bbox(left)[2]; rx0 = bbox(right)[0]
    tot = 0.0
    for k in range(n):
        y = y0 + (k + 0.5) * (y1 - y0) / n
        a = profile(left, y, "r"); b = profile(right, y, "l")
        a = lx1 - depth if a is None else max(a, lx1 - depth)
        b = rx0 + depth if b is None else min(b, rx0 + depth)
        tot += b - a
    return tot / n


def wordmark_glyphs(sp=None, rx=None):
    """Le quattro lettere come gruppi separati (per misurare le luci)."""
    global O_RX
    sp = sp or SP
    old = O_RX
    if rx:
        O_RX = rx
    d = dims()
    S, w = S_master(None, 0, -OV)
    out = [[S]]
    x = w
    for gap, fn in ((sp["So"], glyph_o), (sp["ol"], glyph_l), (sp["li"], glyph_i)):
        x += gap
        cs, gw = fn(x, d)
        out.append(cs)
        x += gw
    O_RX = old
    return out


def spacing_report(sp=None, rx=None):
    g = wordmark_glyphs(sp, rx)
    return {k: round(pair_light(g[i], g[i + 1])) for i, k in enumerate(("So", "ol", "li"))}


# ======================================================================================
# 12. Rapporto
# ======================================================================================
def icon_checks(scale=ICON_SCALE, dy=ICON_DY):
    mk = icon_mark_contours(scale, dy)
    x0, y0, x1, y1 = bbox(mk)
    lo, hi = ICON * (1 - SAFE) / 2, ICON * (1 + SAFE) / 2
    rmax = max(math.hypot(x - ICON / 2, y - ICON / 2) for poly in flatten(mk) for x, y in poly)
    return dict(svg_box=(round(x0), round(ICON - y1), round(x1), round(ICON - y0)), safe=(round(lo, 1), round(hi, 1)),
                margini_zona_sicura=dict(sx=round(x0 - lo), alto=round(ICON - y1 - lo), dx=round(hi - x1),
                                         basso=round(hi - (ICON - y0))),
                centro_box_svg_y=round(ICON - (y0 + y1) / 2, 1), rmax=round(rmax, 1), rlim=CIRCLE * ICON,
                in_circle=rmax <= CIRCLE * ICON)


def report():
    lines = list(LINT)
    lines.append("")
    S, w = S_master()
    p = S_params()
    d = dims()
    lines.append(f"punto: {DOT} u (disegnato {d['DD']} unità = {d['DD'] / U:.2f} u); "
                 f"spina {spine_thickness(S, w, p['h']):.1f} unità ({spine_thickness(S, w, p['h']) / U:.2f} u)")
    lines.append(f"spessore sulla normale, dalla sommità al centro della spina (dalla sommità per il fianco sinistro al flesso, poi a R): {thickness_profile(S, w, p['h'])}")
    for k in DOT_CHOICES:
        Sk, wk = S_master(k)
        lines.append(f"  prova punto {k} u: disegnato {dims(k)['DD']}, spina {spine_thickness(Sk, wk, p['h']):.1f}")
    g = wordmark_glyphs()
    cols = [stroke_colour(x) for x in g[:3]]
    lines.append("colore (spessore medio 2A/P, unità): S %.1f, o %.1f, l %.1f" % tuple(cols))
    lines.append(f"luci ottiche (bianco medio nella fascia x, profondità 3 u): {spacing_report()}  luci di scatola {SP}")
    for px in (16, 24, 32):
        cfg = SMALL[px]
        S16 = S_small(cfg["s"])
        x0, y0, x1, y1 = bbox(small_contours(px))
        lines.append(f"small {px}: spina {spine_thickness(S16, cfg['s']['w'], cfg['s']['h']):.2f} px, punto {cfg['dot'][2]} px, "
                     f"scatola x {x0:.0f}-{x1:.0f}, y (dal basso) {y0:.0f}-{y1:.0f}")
    lines.append(f"monogramma traslato di {mark_placement()}")
    src = open(os.path.abspath(__file__)).read()
    font_use = [k for k in ("TT" + "Font(", ".t" + "tf", ".o" + "tf", "wo" + "ff") if k in src]
    svg_font = [n for n in OUT_FILES if re.search(r"<(text|font|tspan)\b|font-family", open(me(n)).read())]
    lines.append(f"tracciati di font: _build.py non apre file di font ({'nessun riferimento' if not font_use else font_use}); "
                 f"elementi di testo/font negli SVG: {svg_font or 'nessuno'}. Archivo è stato solo un riferimento visivo.")
    lines.append(f"app icon: {icon_checks()}")
    return lines


# ======================================================================================
# 13. Foglio
# ======================================================================================
def raw(path):
    s = open(path).read()
    return re.sub(r"<!--.*?-->\n?", "", s).strip()


def svgf(path, style=""):
    return raw(path).replace("<svg ", f'<svg style="{style}" ', 1)


def g2(n):
    return os.path.join(GIRO2, n)


def me(n):
    return os.path.join(HERE, n)


def svg_inline(contours, box, style="", fill="currentColor", extra=""):
    path = orient(pathops.simplify(P(*contours)))
    segs = cubic_segments(path)
    x0, y0, x1, y1 = box
    return (f'<svg viewBox="0 0 {fmt(x1 - x0)} {fmt(y1 - y0)}" style="color:#111;{style}">'
            f'<path fill="{fill}" d="{path_d(segs, box)}"/>{extra}</svg>')


def distractor(px, family):
    fs = 0.952 * px; top = 0.12 * px; ds = 0.22 * px; left = px / 2 - ds / 2
    return (f'<div style="width:{px}px;height:{px}px;position:relative;font:700 {fs:.2f}px/{px}px {family};'
            f'text-align:center"><span style="position:relative;top:{top:.2f}px">S</span>'
            f'<div style="position:absolute;left:{left:.2f}px;top:0;width:{ds:.2f}px;height:{ds:.2f}px;'
            f'border-radius:50%;background:currentColor"></div></div>')


SIZES = (16, 20, 24, 32, 48, 96, 200)


def mark_for(size, which):
    if which == "g2":
        f = {16: "v3-spina-mark-small-16.svg", 24: "v3-spina-mark-small-24.svg", 32: "v3-spina-mark-small-32.svg"}
        return g2(f.get(size, "v3-spina-mark.svg"))
    f = {16: "mark-small-16.svg", 24: "mark-small-24.svg", 32: "mark-small-32.svg"}
    return me(f.get(size, "mark.svg"))


def compare_table():
    head = "".join(f"<th>{s}</th>" for s in SIZES)
    rows = []
    for lab, which in (("giro 2 V3", "g2"), ("rifinito", "r")):
        cells = "".join(f'<td>{svgf(mark_for(s, which), f"width:{s}px;height:{s}px;display:block")}</td>' for s in SIZES)
        rows.append(f"<tr><th>{lab}</th>{cells}</tr>")
    return f'<table class="cmp"><tr><th></th>{head}</tr>{"".join(rows)}</table>'


def distractor_table():
    cols = (16, 32, 48)
    head = "".join(f"<th>{s} px</th>" for s in cols)
    rows = []
    for lab, which in (("giro 2 V3", "g2"), ("rifinito", "r")):
        rows.append(f"<tr><th>{lab}</th>" + "".join(
            f'<td>{svgf(mark_for(s, which), f"width:{s}px;height:{s}px;display:block")}</td>' for s in cols) + "</tr>")
    for fam in ("Helvetica", "Arial"):
        rows.append(f"<tr><th>{fam} Bold S + punto</th>" + "".join(f"<td>{distractor(s, fam)}</td>" for s in cols) + "</tr>")
    # mescolati, come nel test: una riga con l'ordine alternato
    mix = []
    for i, s in enumerate((16, 32, 48)):
        items = [svgf(mark_for(s, "r"), f"width:{s}px;height:{s}px;display:block"), distractor(s, "Helvetica"),
                 distractor(s, "Arial")]
        items = items[i:] + items[:i]
        mix.append('<div class="row" style="gap:10px">' + "".join(f"<div>{x}</div>" for x in items) + "</div>")
    return (f'<table class="cmp"><tr><th></th>{head}</tr>{"".join(rows)}</table>'
            f'<p class="n" style="margin-top:8px">Mescolati (ordine che ruota):</p><div class="row">{"".join(mix)}</div>')


def raster_block(fg, px):
    items = []
    for lab, f in (("giro 2 V3", mark_for(px, "g2")), ("rifinito", mark_for(px, "r"))):
        d = html.escape(raw(f).replace("currentColor", fg))
        items.append(f'<div class="cap"><canvas class="px" data-n="{px}" data-svg="{d}" width="{px * 8}" height="{px * 8}"></canvas>{lab} {px}</div>')
    if px == 16:
        items.append(f'<div class="cap"><canvas class="px" data-n="16" data-font="Helvetica" data-fg="{fg}" width="128" height="128"></canvas>Helvetica S + punto</div>')
    return "".join(items)


def wordmark_rows():
    rows = []
    for lab, f in (("giro 2 V3", g2("v3-spina-wordmark.svg")), ("rifinito", me("wordmark.svg"))):
        vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', open(f).read())
        w, h = float(vb.group(1)), float(vb.group(2))
        cells = []
        for cap in (10, 16, 32, 80):
            k = cap / 580.0
            cells.append(f'<td>{svgf(f, f"height:{h * k:.1f}px;width:{w * k:.1f}px;display:block")}</td>')
        rows.append(f"<tr><th>{lab}</th>{''.join(cells)}</tr>")
    head = "".join(f"<th>S alta {c} px</th>" for c in (10, 16, 32, 80))
    return f'<table class="cmp"><tr><th></th>{head}</tr>{"".join(rows)}</table>'


def wordmark_flip(f, hpx, blur):
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', open(f).read())
    w, h = float(vb.group(1)), float(vb.group(2))
    st = f"height:{hpx}px;width:{w * hpx / h:.1f}px;display:block;transform:scaleY(-1);filter:blur({blur}px)"
    return svgf(f, st)


def flip_block():
    out = []
    for lab, f in (("giro 2 V3", g2("v3-spina-wordmark.svg")), ("rifinito", me("wordmark.svg"))):
        out.append(f'<div class="cap" style="color:#111">{wordmark_flip(f, 200, 6)}{lab} · 200 px, capovolto, sfocato</div>')
        out.append(f'<div class="cap" style="color:#111">{wordmark_flip(f, 16, 0.6)}{lab} · 16 px</div>')
    return '<div class="row" style="gap:28px">' + "".join(out) + "</div>"


def dot_trials():
    out = []
    for k in DOT_CHOICES:
        cs = mark_contours(k)
        wm, W = wordmark(k)
        bx = int_box(wm)
        out.append('<div class="cap">' + svg_inline(cs, (0, 0, MARK, MARK), "width:160px;height:160px;display:block")
                   + svg_inline(wm, bx, "width:200px;display:block;margin-top:6px")
                   + '<div style="display:flex;gap:6px;justify-content:center;margin-top:6px">'
                   + svg_inline(cs, (0, 0, MARK, MARK), "width:24px;height:24px")
                   + svg_inline(wm, bx, "height:14px") + "</div>"
                   + f"punto {k} u{' (scelto)' if k == DOT else ''}</div>")
    return '<div class="row" style="gap:40px">' + "".join(out) + "</div>"


def terminal_trials():
    out = []
    base = S_params()
    for lab, dx in (("bocca del giro 2 (taglio a x 8.35 u)", -18), ("chiusa ≈ 0.3 u, taglio a 8.8 u (scelta)", 0),
                    ("chiusa ≈ 0.5 u, taglio a 9 u", 8)):
        p = S_params(None, xa=S_BASE["xa"] + dx)
        S = S_ref(p, 0, -OV)
        d = dims()
        cs = [S, dot(p["w"] // 2, d["DOT_CY_CAP"], d["DD"])]
        o_cs, ow = glyph_o(p["w"] + SP["So"], d)
        l_cs, _ = glyph_l(p["w"] + SP["So"] + ow + SP["ol"], d)
        five = svg_inline([S], int_box([S]), "height:20px")
        out.append('<div class="cap">' + svg_inline(cs, int_box(cs), "height:120px;display:block;margin:0 auto")
                   + '<div style="display:flex;gap:4px;justify-content:center;margin-top:6px;align-items:flex-end">'
                   + five + '<span style="font:700 19px Helvetica;color:#111">5</span>'
                   + svg_inline([S] + o_cs + l_cs, int_box([S] + o_cs + l_cs), "height:10px")
                   + svg_inline([S] + o_cs + l_cs, int_box([S] + o_cs + l_cs), "height:20px") + "</div>"
                   + f"{lab}</div>")
    return '<div class="row" style="gap:40px">' + "".join(out) + "</div>"


def lockup_trials():
    out = []
    for f, gap in ((1.5, 6 * U), (2.0, 5 * U)):
        lk = lockup_h(f, gap)
        out.append('<div class="cap">' + svg_inline(lk, int_box(lk), "height:64px;display:block") + "<br>"
                   + svg_inline(lk, int_box(lk), "height:24px") + f"<br>segno {f}×{' (scelto)' if f == LOCK_F else ''}</div>")
    wm, W = wordmark()
    out.append('<div class="cap">' + svg_inline(wm, int_box(wm), "height:44px;display:block") + "<br>wordmark da solo (alternativa)</div>")
    return '<div class="row" style="gap:40px">' + "".join(out) + "</div>"


def construction():
    cs = mark_contours()
    M = MARK
    g = []
    for i in range(25):
        x = i * U
        g.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{M}" stroke="#ddd" stroke-width="2"/>')
        g.append(f'<line x1="0" y1="{x}" x2="{M}" y2="{x}" stroke="#ddd" stroke-width="2"/>')
    g.append(f'<line x1="{M / 2}" y1="0" x2="{M / 2}" y2="{M}" stroke="#999" stroke-width="3"/>')
    d = []
    for c in cs:
        d.append("M%g %g" % (c.start[0], M - c.start[1]))
        for s in c.segs:
            d.append(("L%g %g" % (s[1][0], M - s[1][1])) if s[0] == "L" else
                     "C" + " ".join("%g %g" % (q[0], M - q[1]) for q in s[1:]))
        d.append("Z")
    g.append(f'<path d="{"".join(d)}" fill="#111" fill-opacity="0.82"/>')
    # pettine di curvatura (solo la S)
    S = cs[0]
    cur = S.start
    comb = []
    for s in S.segs:
        if s[0] == "C":
            pts = []
            for k in range(0, 41):
                t = k / 40
                q = bez(cur, s[1], s[2], s[3], t)
                d1, _ = bez_d(cur, s[1], s[2], s[3], t)
                n = math.hypot(*d1) or 1
                kap = curvature(cur, s[1], s[2], s[3], t)
                L = -kap * 2500
                nx, ny = -d1[1] / n, d1[0] / n
                e = (q[0] + L * nx, q[1] + L * ny)
                comb.append(f'<line x1="{q[0]:.1f}" y1="{M - q[1]:.1f}" x2="{e[0]:.1f}" y2="{M - e[1]:.1f}" stroke="#18a058" stroke-width="1.5"/>')
                pts.append(e)
            comb.append('<polyline fill="none" stroke="#18a058" stroke-width="2.5" points="'
                        + " ".join(f"{x:.1f},{M - y:.1f}" for x, y in pts) + '"/>')
        cur = s[-1]
    g += comb
    cur = S.start
    for s in S.segs:
        if s[0] == "C":
            for a, q in ((cur, s[1]), (s[3], s[2])):
                g.append(f'<line x1="{a[0]}" y1="{M - a[1]}" x2="{q[0]}" y2="{M - q[1]}" stroke="#e0457b" stroke-width="3"/>')
                g.append(f'<circle cx="{q[0]}" cy="{M - q[1]}" r="7" fill="#e0457b"/>')
        cur = s[-1]
        g.append(f'<rect x="{cur[0] - 9}" y="{M - cur[1] - 9}" width="18" height="18" fill="#fff" stroke="#1c6dd0" stroke-width="4"/>')
    dx, dy = mark_placement()
    p = S_params()
    dd = dims()["DD"]
    scx, scy = dx + p["w"] / 2, dy - OV + p["h"] / 2
    g.append(f'<circle cx="{scx}" cy="{M - scy}" r="{dd / 2}" fill="none" stroke="#1c6dd0" stroke-width="4" stroke-dasharray="10 6"/>')
    g.append(f'<circle cx="{scx}" cy="{M - (dy + dims()["DOT_CY_CAP"])}" r="{dd / 2}" fill="none" stroke="#1c6dd0" stroke-width="4" stroke-dasharray="10 6"/>')
    return f'<svg viewBox="-20 -20 {M + 40} {M + 40}" style="width:640px;height:640px">{"".join(g)}</svg>'


def construction_g2():
    return svgf(g2("v3-spina-mark.svg"), "width:300px;height:300px;color:#111")


def icon_block():
    ic = me("appicon-1024.svg")
    lo, hi = 1024 * (1 - SAFE) / 2, 1024 * SAFE
    over = (f'<svg viewBox="0 0 1024 1024" style="position:absolute;left:0;top:0;width:256px;height:256px">'
            f'<rect x="{lo}" y="{lo}" width="{hi}" height="{hi}" fill="none" stroke="#e0457b" stroke-width="6" stroke-dasharray="20 14"/>'
            f'<circle cx="512" cy="512" r="409.6" fill="none" stroke="#e0457b" stroke-width="6"/></svg>')
    big = f'<div style="position:relative;width:256px;height:256px">{svgf(ic, "width:256px;height:256px;display:block")}{over}</div>'
    old = f'<div class="cap">{svgf(g2("v3-spina-appicon-1024.svg"), "width:128px;height:128px;display:block;border-radius:22%")}giro 2</div>'
    small = "".join(f'<div class="cap">{svgf(ic, f"width:{s}px;height:{s}px;display:block;border-radius:{r}")}{s}</div>'
                    for s, r in ((48, "22%"), (64, "22%"), (128, "22%")))
    av = "".join(f'<div class="cap">{svgf(ic, f"width:{s}px;height:{s}px;display:block;border-radius:50%")}{s} avatar</div>'
                 for s in (40, 80))
    return f'<div class="row" style="align-items:flex-end">{big}{old}{small}{av}</div>'


CSS = """
:root{--bg:#f2f2f2}
body{margin:0;background:#f2f2f2;color:#111;font:13px/1.4 -apple-system,Helvetica,Arial,sans-serif;padding:20px;width:1560px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:15px;margin:22px 0 8px} p.n{color:#555;margin:0 0 6px;max-width:1400px}
.pan{display:flex;gap:16px}.pan>div{flex:1;padding:14px}
.w{background:#fff;color:#111}.k{background:#000;color:#fff}
table.cmp{border-collapse:collapse} table.cmp th{font-weight:600;text-align:left;padding:6px 14px 6px 0;font-size:12px;white-space:nowrap}
table.cmp td{padding:6px 16px 6px 0;vertical-align:bottom}
.w .cap svg{color:#111}.k .cap svg{color:#fff}
.row{display:flex;gap:18px;flex-wrap:wrap;align-items:flex-end} .cap{font-size:11px;color:#777;text-align:center}
canvas.px{image-rendering:pixelated;display:block;margin-bottom:3px;outline:1px solid #8884}
pre{background:#fff;padding:10px;font-size:11px;white-space:pre-wrap}
"""

JS = """
document.querySelectorAll('canvas.px').forEach(cv=>{
  const z=8, px=+cv.dataset.n, c=cv.getContext('2d'); c.imageSmoothingEnabled=false;
  const off=document.createElement('canvas'); off.width=px; off.height=px; const o=off.getContext('2d');
  let el=cv; let bg='rgba(0,0,0,0)'; while(el){const b=getComputedStyle(el).backgroundColor; if(b!=='rgba(0, 0, 0, 0)'){bg=b;break;} el=el.parentElement;}
  o.fillStyle=bg; o.fillRect(0,0,px,px);
  const fin=()=>{c.drawImage(off,0,0,px*z,px*z);
    c.strokeStyle='rgba(128,128,128,.35)'; c.lineWidth=1;
    for(let i=0;i<=px;i++){c.beginPath();c.moveTo(i*z+.5,0);c.lineTo(i*z+.5,px*z);c.stroke();c.beginPath();c.moveTo(0,i*z+.5);c.lineTo(px*z,i*z+.5);c.stroke();}};
  if(cv.dataset.svg){const img=new Image(); img.onload=()=>{o.drawImage(img,0,0,px,px);fin();};
    img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(cv.dataset.svg);}
  else{o.fillStyle=cv.dataset.fg; o.font='700 15.23px '+cv.dataset.font; o.textAlign='center'; o.textBaseline='alphabetic';
    o.fillText('S',8,15.5); const ds=3.52; o.beginPath(); o.arc(8,ds/2,ds/2,0,Math.PI*2); o.fill(); fin();}
});
"""


def sheet(lines):
    pan = lambda cls, inner: f'<div class="{cls}">{inner}</div>'
    body = f"""
<h1>Master B V3 «Spina» — rifinitura (F3)</h1>
<p class="n">Giro 2 contro rifinito. Solo nero. u = 40 unità = 1/24 del monogramma. Scelte e motivi in <code>note.md</code>.
Rifinitura delegata ad agenti (brief v1.3, §E.1): la valutazione G3 la fa un revisore separato.</p>

<h2>1. Monogramma al 100% (16 / 20 / 24 / 32 / 48 / 96 / 200 px). A 16, 24 e 32 px le small; altrove il master ridotto</h2>
<div class="pan">{pan("w", compare_table())}{pan("k", compare_table())}</div>

<h2>2. Raster reale ×8 senza interpolazione (16 / 24 / 32 px) e distrattori Helvetica/Arial Bold + punto (16 / 32 / 48 px)</h2>
<div class="pan">{pan("w", '<div class="row">' + raster_block("#111", 16) + raster_block("#111", 24) + raster_block("#111", 32) + "</div>")}
{pan("k", '<div class="row">' + raster_block("#fff", 16) + raster_block("#fff", 24) + raster_block("#fff", 32) + "</div>")}</div>
<div class="pan" style="margin-top:12px">{pan("w", distractor_table())}{pan("k", distractor_table())}</div>

<h2>3. Prove: punto 3.25 / 3.5 / 3.75 u (spina = punto in tutte), terminali, lockup</h2>
<div class="pan">{pan("w", dot_trials())}</div>
<div class="pan" style="margin-top:12px">{pan("w", terminal_trials())}{pan("w", lockup_trials())}</div>

<h2>4. Wordmark «Soli»: giro 2 contro rifinito; luci capovolte e sfocate a 200 px e a 16 px</h2>
<div class="pan">{pan("w", wordmark_rows())}{pan("k", wordmark_rows())}</div>
<div class="pan" style="margin-top:12px">{pan("w", flip_block())}</div>

<h2>5. Costruzione del mark grande: nodi blu, maniglie rosa, pettine di curvatura verde; cerchi tratteggiati = diametro del punto, uno posato sul centro della spina</h2>
<div class="pan">{pan("w", '<div class="row" style="align-items:center">' + construction() + '<div class="cap">' + construction_g2() + '<br>giro 2 (stessa scala)</div></div>')}</div>

<h2>6. App icon (zona sicura 61% tratteggiata, cerchio r = 40%), avatar; lockup</h2>
<div class="pan">{pan("w", icon_block() + '<div style="margin-top:18px" class="row">' + svgf(me("lockup.svg"), "height:72px") + svgf(me("lockup.svg"), "height:28px") + svgf(me("lockup-verticale.svg"), "height:140px") + '</div>')}
{pan("k", icon_block() + '<div style="margin-top:18px" class="row">' + svgf(me("lockup.svg"), "height:72px") + svgf(me("lockup.svg"), "height:28px") + svgf(me("lockup-verticale.svg"), "height:140px") + '</div>')}</div>

<h2>Controlli automatici (anche in lint.txt)</h2>
<pre>{html.escape(chr(10).join(lines))}</pre>
"""
    out = f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Master B rifinito</title><style>{CSS}</style></head><body>{body}<script>{JS}</script></body></html>'
    with open(me("sheet.html"), "w") as f:
        f.write(out)


if __name__ == "__main__":
    build()
    lines = report()
    with open(me("lint.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sheet(lines)
