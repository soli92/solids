"""Base di costruzione del master B (D1-04 «SOLİ» / Ṡ) — F3.

NON è il master definitivo: è la base da cui l'autore rifinisce a mano il master (brief §E).

Uso (dalla cartella di questo file):
    venv/bin/python -I _build.py            # scrive tutti gli SVG e sheet.html
Poi lo screenshot del foglio (vedi prompt.md) produce sheet.png.

Metodo
- Nessun ricalco di raster e nessun tracciato preso dal font: ogni lettera è definita qui da nodi espliciti
  (punti sugli estremi, maniglie orizzontali o verticali), con misure in unità *u*.
- Carattere di partenza: Archivo 700, larghezza 100 (OFL). Serve solo come riferimento di proporzioni
  (rapporto asta/altezza 0.217, overshoot 1.75%, larghezze); le misure sono state riprese sulla griglia in u
  e cambiate dove serve (vedi costruzione.md).
- Coordinate di lavoro in unità di disegno, asse y verso l'alto, linea di base y = 0; l'SVG capovolge l'asse.
- Ogni SVG esce con un solo <path fill="currentColor">: unione e sottrazione con skia-pathops,
  poi i contorni vengono orientati (esterni antiorari, interni orari, in coordinate y-su).
"""
import os
import sys

import pathops

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

# ======================================================================================
# 1. Unità e misure di base (tutto in u; U = unità di disegno per u)
# ======================================================================================
U = 40                      # 1 u = 40 unità di disegno; il lato del monogramma è 24 u = 960
H = 14 * U                  # altezza delle maiuscole (cap height) = 14 u = 560
V = 3 * U                   # asta verticale dritta (L, I) = 3 u = 120
HB = 108                    # tratti orizzontali dritti (braccio della L) = 2.7 u: 90% di V
VR = 126                    # tratti verticali curvi (fianchi di O e S) = 3.15 u: +5% su V (i tondi alleggeriscono)
HR = 108                    # tratti orizzontali curvi (sommità e fondo di O e S) = 2.7 u
OV = 10                     # overshoot dei tondi sopra la linea delle maiuscole e sotto la base = 0.25 u (1.8% di H)
D = 4 * U                   # diametro nominale del punto = 4 u (= 4/3 V)
D_OV = 4                    # overshoot del punto: +4 per lato (diametro disegnato 168 = 4.2 u)
G = 2 * U                   # luce fra la linea delle maiuscole e il punto = 2 u (nominale)
DOT_CY = H + G + D // 2     # centro del punto = 18 u = 720


# ======================================================================================
# 2. Primitive: contorni come liste di segmenti espliciti
# ======================================================================================
class Contour:
    """Un contorno chiuso: punto iniziale + segmenti ('L', p) o ('C', c1, c2, p)."""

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
        """Stesso contorno percorso al contrario (per i contropunzoni: verso orario)."""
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
        """Applica f(x, y) -> (x, y) a nodi e maniglie (traslazioni, scale con arrotondamento)."""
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
    """Ovale con 4 nodi sugli estremi e maniglie orizzontali/verticali di lunghezza k·r.
    k = 0.5523 è il cerchio; valori più alti squadrano la curva (superellisse approssimata)."""
    kx, ky = round(k * rx), round(k * ry)
    c = Contour((cx + rx, cy))
    c.C((cx + rx, cy + ky), (cx + kx, cy + ry), (cx, cy + ry))
    c.C((cx - kx, cy + ry), (cx - rx, cy + ky), (cx - rx, cy))
    c.C((cx - rx, cy - ky), (cx - kx, cy - ry), (cx, cy - ry))
    c.C((cx + kx, cy - ry), (cx + rx, cy - ky), (cx + rx, cy))
    return c


def rect(x0, y0, x1, y1):
    return Contour((x0, y0)).L((x1, y0)).L((x1, y1)).L((x0, y1))


def dot(cx, cy, d, ov):
    """Il punto: cerchio di diametro d + 2·ov (overshoot), maniglie 0.5523 (cerchio vero)."""
    r = d // 2 + ov
    return ellipse(cx, cy, r, r, 0.5523)


# ======================================================================================
# 3. La S — ridisegnata da zero (non dal font)
# ======================================================================================
# Simmetria centrale (rotazione di 180° attorno al centro): si disegna metà contorno, l'altra metà è la
# stessa metà ruotata. Terminali tagliati in verticale. Parametri in unità di disegno, scatola 0..w × 0..h
# (h include l'overshoot sopra e sotto).
S_MASTER = dict(
    w=468, h=H + 2 * OV,     # scatola 468 × 580: 11.7 u × 14.5 u (overshoot compreso)
    ct=230,                  # x degli estremi alti (esterno T_o, interno I_t), 6 unità a sinistra del centro
    hr=HR, vr=VR,            # spessori: orizzontali curvi 108, verticali curvi 126
    yb=420, ybi=424,         # quota degli estremi sinistri della pancia alta: esterno L_o, interno L_i
    ax=440, ay=474, by=366,  # terminale alto: taglio verticale a x = ax, da ay (esterno) a by (interno)
    tA=(-30, 58),            # maniglia uscente dal nodo A (verso la sommità)
    vB=(-52, 44),            # maniglia entrante nel nodo B (dalla sommità interna)
    k_top=118, k_topi=96,    # maniglie orizzontali della sommità verso il terminale (esterna, interna)
    k_tl=128, k_tli=66,      # maniglie orizzontali della sommità verso sinistra (esterna, interna)
    k_l=88, k_li=44,         # maniglie verticali sul fianco sinistro, verso l'alto (esterno, interno)
    k_sp=160, k_spi=64,      # maniglie verticali della spina (bordo esterno lungo, interno corto): la spina
                             # è UNA curva fra due estremi; spessore perpendicolare al centro ≈ 119 (2.98 u)
)


def S_contour(p, ox=0, oy=0):
    """Contorno della S, 12 nodi (tutti sugli estremi o sui tagli dei terminali).

    Prima metà (y verso l'alto, verso antiorario):
      A (terminale alto, esterno) → T_o (sommità esterna) → L_o (fianco sinistro esterno)
      → R_i' (fianco destro interno della pancia bassa: la spina è una sola curva, senza nodo nel mezzo)
      → I_b' (fondo interno) → B' (terminale basso, interno) → taglio → A'
    La seconda metà è la prima ruotata di 180° attorno al centro della scatola: la S è simmetrica
    per rotazione, quindi «stabile» senza essere speculare.
    """
    w, h = p["w"], p["h"]

    def rot(pt):
        return (w - pt[0], h - pt[1])

    A = (p["ax"], p["ay"]); B = (p["ax"], p["by"])
    T_o = (p["ct"], h); I_t = (p["ct"], h - p["hr"])
    L_o = (0, p["yb"]); L_i = (p["vr"], p["ybi"])
    half = [
        ("C", (A[0] + p["tA"][0], A[1] + p["tA"][1]), (T_o[0] + p["k_top"], h), T_o),
        ("C", (T_o[0] - p["k_tl"], h), (0, L_o[1] + p["k_l"]), L_o),
        ("C", (0, L_o[1] - p["k_sp"]), rot((L_i[0], L_i[1] - p["k_spi"])), rot(L_i)),
        ("C", rot((L_i[0], L_i[1] + p["k_li"])), rot((I_t[0] - p["k_tli"], I_t[1])), rot(I_t)),
        ("C", rot((I_t[0] + p["k_topi"], I_t[1])), rot((B[0] + p["vB"][0], B[1] + p["vB"][1])), rot(B)),
    ]
    segs = list(half) + [("L", rot(A))] + [("C",) + tuple(rot(q) for q in sg[1:]) for sg in half]
    c = Contour((A[0] + ox, A[1] + oy))
    for sg in segs:
        if sg[0] == "L":
            c.L((sg[1][0] + ox, sg[1][1] + oy))
        else:
            c.C(*[(q[0] + ox, q[1] + oy) for q in sg[1:]])
    return c  # l'ultimo segmento (B → A, taglio del terminale alto) è la chiusura del contorno


# ======================================================================================
# 4. O, L, I
# ======================================================================================
O_RX, O_RY = 278, H // 2 + OV          # O esterna: 556 × 580 (13.9 u × 14.5 u)
O_K, O_KI = 0.60, 0.58                 # maniglie: O leggermente squadrata (superellisse), più calda del cerchio
L_W = 352                              # L: 8.8 u


def glyph_O(x0):
    cx, cy = x0 + O_RX, H // 2
    outer = ellipse(cx, cy, O_RX, O_RY, O_K)
    inner = ellipse(cx, cy, O_RX - VR, O_RY - HR, O_KI).reversed()
    return [outer, inner], 2 * O_RX


def glyph_L(x0):
    c = Contour((x0, 0)).L((x0 + L_W, 0)).L((x0 + L_W, HB)).L((x0 + V, HB)).L((x0 + V, H)).L((x0, H))
    return [c], L_W


def glyph_I(x0, with_dot=True):
    cs = [rect(x0, 0, x0 + V, H)]
    if with_dot:
        cs.append(dot(x0 + V // 2, DOT_CY, D, D_OV))
    return cs, V


def glyph_S(x0, p=S_MASTER):
    return [S_contour(p, ox=x0, oy=-OV)], p["w"]


# ======================================================================================
# 5. Spaziatura e kerning ottico (luce fra i limiti delle lettere, in unità; vedi costruzione.md)
# ======================================================================================
SP = {
    ("S", "O"): 72,     # tondo-tondo: 1.8 u
    ("O", "L"): 104,    # tondo-dritto: 2.6 u
    ("L", "I"): 60,     # braccio della L-asta: 1.5 u (il vuoto sopra il braccio aggiunge luce ottica)
}


def wordmark_contours(x0=0):
    out = []
    x = x0
    cs, w = glyph_S(x); out += cs; x += w + SP[("S", "O")]
    cs, w = glyph_O(x); out += cs; x += w + SP[("O", "L")]
    cs, w = glyph_L(x); out += cs; x += w + SP[("L", "I")]
    cs, w = glyph_I(x); out += cs; x += w
    return out, x - x0




# ======================================================================================
# 6. Monogramma Ṡ — estratto del wordmark: la S del wordmark + il punto della I, stessa u, stessa luce
# ======================================================================================
MARK = 24 * U               # lato del monogramma = 24 u = 960


def mark_raw():
    """S e punto in coordinate del wordmark (base y = 0): la S con sopra il punto della I,
    centrato sull'asse della S (la S è simmetrica per rotazione, il suo asse è x = w/2)."""
    cs, w = glyph_S(0)
    cs.append(dot(w // 2, DOT_CY, D, D_OV))
    return cs, w


def flatten(contours, steps=24):
    """Poligoni approssimati (per baricentro e controlli geometrici)."""
    polys = []
    for c in contours:
        pts = [c.start]
        cur = c.start
        for sg in c.segs:
            if sg[0] == "L":
                pts.append(sg[1])
            else:
                p0, a, b, p3 = cur, sg[1], sg[2], sg[3]
                for k in range(1, steps + 1):
                    t = k / steps
                    mt = 1 - t
                    pts.append((mt**3 * p0[0] + 3 * mt * mt * t * a[0] + 3 * mt * t * t * b[0] + t**3 * p3[0],
                                mt**3 * p0[1] + 3 * mt * mt * t * a[1] + 3 * mt * t * t * b[1] + t**3 * p3[1]))
            cur = sg[-1]
        polys.append(pts)
    return polys


def centroid(contours):
    """Baricentro d'area (contorni con verso: i fori, orari, sottraggono)."""
    A = cx = cy = 0.0
    for pts in flatten(contours):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            cr = x0 * y1 - x1 * y0
            A += cr
            cx += (x0 + x1) * cr
            cy += (y0 + y1) * cr
    A /= 2
    return cx / (6 * A), cy / (6 * A)


def bbox(contours):
    xs = [p[0] for poly in flatten(contours) for p in poly]
    ys = [p[1] for poly in flatten(contours) for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def mark_placement():
    """Posizione del segno nel quadrato di 24 u.
    Orizzontale: asse della S (e del punto) sull'asse del quadrato.
    Verticale: a metà fra centro geometrico (scatola) e baricentro d'area. Il baricentro sta in basso
    (la S pesa, il punto è piccolo): centrare la scatola fa sembrare il segno basso, centrare il
    baricentro lo fa sembrare alto (il punto tocca quasi il bordo). Valore di partenza da verificare a occhio."""
    cs, w = mark_raw()
    x0, y0, x1, y1 = bbox(cs)
    gx, gy = centroid(cs)
    ycb = (y0 + y1) / 2
    target = (ycb + gy) / 2
    dx = MARK // 2 - w // 2
    dy = int(round(MARK / 2 - target))
    return dx, dy, dict(bbox_cy=ycb, centroid_cy=gy, target=target)


def mark_contours():
    cs, _ = mark_raw()
    dx, dy, _ = mark_placement()
    return [c.map(lambda x, y: (x + dx, y + dy)) for c in cs]


# ======================================================================================
# 7. Monogramma small: ridisegnato su griglia di pixel (16, 24, 32), coordinate intere
# ======================================================================================
# Stessa topologia della S master (12 nodi, simmetria per rotazione, terminali a taglio verticale),
# parametri rifatti per la taglia: tratti verticali ispessiti, orizzontali su pixel interi, terminale
# corto per tenere aperta la bocca della S, punto e luce arrotondati al pixel.
SMALL = {
    16: dict(
        s=dict(w=9, h=10, ct=4, hr=2, vr=3, yb=7, ybi=7, ax=8, ay=9, by=7, tA=(-1, 1), vB=(-1, 1),
               k_top=2, k_topi=2, k_tl=2, k_tli=1, k_l=1, k_li=0, k_sp=3, k_spi=1),
        sx=3, sy=1,           # angolo basso-sinistro della S nel quadrato (y verso l'alto)
        dot=(6, 12, 3, 1, 0), # x0, y0, lato, raggio d'angolo, maniglia: punto 3 px smussato, luce 1 px
    ),
    24: dict(
        s=dict(w=12, h=14, ct=6, hr=3, vr=4, yb=9, ybi=10, ax=11, ay=12, by=9, tA=(-1, 1), vB=(-1, 1),
               k_top=3, k_topi=2, k_tl=3, k_tli=1, k_l=2, k_li=0, k_sp=4, k_spi=2),
        sx=6, sy=2,
        dot=(10, 18, 4, 2, 1),  # punto 4 px, luce 2 px
    ),
    32: dict(
        s=dict(w=16, h=20, ct=8, hr=4, vr=5, yb=13, ybi=14, ax=15, ay=17, by=13, tA=(-1, 1), vB=(-1, 1),
               k_top=4, k_topi=3, k_tl=4, k_tli=2, k_l=3, k_li=0, k_sp=5, k_spi=2),
        sx=8, sy=2,
        dot=(13, 24, 6, 3, 2),  # punto 6 px, luce 2 px
    ),
}


def round_square(x0, y0, side, r, hl):
    """Punto small: quadrato di lato `side` con angoli tondi di raggio r e maniglie lunghe hl (interi).
    hl = 0 → angoli smussati a 45° (ottagono): a 16 px, lato 3, è la forma intera più vicina al cerchio.
    24 px: lato 4, r 2, hl 1 (cerchio un po' più tondo del vero, k = 0.5);
    32 px: lato 6, r 3, hl 2 (k = 0.67, cerchio appena squadrato). Nodi e maniglie tutti interi."""
    x1, y1 = x0 + side, y0 + side

    def corner(p_from, h_from, h_to, p_to, c):
        if hl == 0:
            c.L(p_to)
        else:
            c.C(h_from, h_to, p_to)

    c = Contour((x1, y0 + r))
    if side - 2 * r > 0:
        c.L((x1, y1 - r))
    corner((x1, y1 - r), (x1, y1 - r + hl), (x1 - r + hl, y1), (x1 - r, y1), c)
    if side - 2 * r > 0:
        c.L((x0 + r, y1))
    corner((x0 + r, y1), (x0 + r - hl, y1), (x0, y1 - r + hl), (x0, y1 - r), c)
    if side - 2 * r > 0:
        c.L((x0, y0 + r))
    corner((x0, y0 + r), (x0, y0 + r - hl), (x0 + r - hl, y0), (x0 + r, y0), c)
    if side - 2 * r > 0:
        c.L((x1 - r, y0))
    if hl == 0:
        pass  # la chiusura del contorno traccia l'ultimo smusso
    else:
        c.C((x1 - r + hl, y0), (x1, y0 + r - hl), (x1, y0 + r))
    return c


def small_contours(px):
    cfg = SMALL[px]
    S = S_contour(cfg["s"], ox=cfg["sx"], oy=cfg["sy"])
    return [S, round_square(*cfg["dot"])]


# ======================================================================================
# 8. App icon 1024: fondo pieno con il segno in negativo (un solo tracciato)
# ======================================================================================
ICON = 1024
ICON_SCALE = 0.70           # segno = 0.70 × master: altezza ≈ 570 px (56% del lato) dentro la zona 61%
SAFE = 0.61                 # zona sicura quadrata (≈ 61% del lato)
CIRCLE = 0.40               # cerchio maskable: raggio 40% del lato


def icon_mark_contours():
    k = ICON_SCALE
    off = ICON / 2 - k * MARK / 2
    return [c.map(lambda x, y: (int(round(off + k * x)), int(round(off + k * y)))) for c in mark_contours()]


def icon_contours():
    bg = rect(0, 0, ICON, ICON)
    return [bg], icon_mark_contours()


# ======================================================================================
# 9. Lockup: monogramma + wordmark (orizzontale e verticale), spazi in multipli di u del wordmark
# ======================================================================================
LOCK_F = 1.5                # il monogramma nel lockup è 1.5 × il wordmark (la sua u vale 1.5 u)
LOCK_GAP = 6 * U            # orizzontale: luce fra il segno e il wordmark = 6 u
LOCK_VGAP = 10 * U          # verticale: luce fra la base della S del segno e la linea delle maiuscole = 10 u
LOCK_VF = 2                 # verticale: il segno è 2 × il wordmark


def scaled(cs, f, dx, dy):
    return [c.map(lambda x, y: (int(round(f * x + dx)), int(round(f * y + dy)))) for c in cs]


def lockup_h():
    wm, W = wordmark_contours()
    mk, w = mark_raw()
    # il corpo della S del segno e il corpo delle maiuscole condividono la linea mediana (H/2):
    # la S del segno sporge di 3.5 u sotto la base e sopra le maiuscole, i due punti stanno sopra.
    # (Centrare le scatole intere, punti compresi, abbassava il segno sotto la base: sembrava scivolato.)
    dy = H / 2 - LOCK_F * H / 2
    mk2 = scaled(mk, LOCK_F, 0, dy)
    shift = int(round(LOCK_F * w)) + LOCK_GAP
    wm2 = [c.map(lambda x, y: (x + shift, y)) for c in wm]
    return mk2 + wm2


def lockup_v():
    wm, W = wordmark_contours()
    mk, w = mark_raw()
    # segno centrato sull'asse della scatola del wordmark, base della S (senza overshoot) a H + 10 u
    dx = W / 2 - LOCK_VF * w / 2
    dy = H + LOCK_VGAP
    return scaled(mk, LOCK_VF, dx, dy) + wm


# ======================================================================================
# 10. Uscita SVG: semplificazione, verso dei contorni, controlli
# ======================================================================================
def fmt(v):
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    return ("%.3f" % v).rstrip("0").rstrip(".")


def signed_area(path):
    pts = [p for _, ps in path.segments for p in ps if p is not None]
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) / 2


def orient(path):
    """Esterni antiorari, interni orari (coordinate y-su, convenzione PostScript/Glyphs).
    Nell'SVG (y verso il basso) gli stessi contorni appaiono con verso visivo opposto."""
    cs = list(path.contours)
    out = pathops.Path()
    for i, c in enumerate(cs):
        x, y = next(iter(c.segments))[1][0]
        depth = sum(1 for j, o in enumerate(cs) if j != i and o.contains((x, y)))
        want_ccw = depth % 2 == 0
        if (signed_area(c) > 0) != want_ccw:
            c.reverse()
        out.addPath(c)
    return out


def cubic_interior_extrema(p0, a, b, p3):
    """Parametri t in (0.02, 0.98) dove x' o y' si annullano: estremi senza nodo."""
    ts = []
    for i in (0, 1):
        q0, q1, q2, q3 = p0[i], a[i], b[i], p3[i]
        A = -q0 + 3 * q1 - 3 * q2 + q3
        B = 2 * (q0 - 2 * q1 + q2)
        C = q1 - q0
        roots = []
        if abs(A) < 1e-9:
            if abs(B) > 1e-9:
                roots = [-C / B]
        else:
            disc = B * B - 4 * A * C
            if disc >= 0:
                r = disc ** 0.5
                roots = [(-B + r) / (2 * A), (-B - r) / (2 * A)]
        ts += [t for t in roots if 0.02 < t < 0.98]
    return ts


def cubic_segments(path):
    """Segmenti del tracciato finale, solo M/L/C/Z. skia riduce a quadratica una cubica che lo è
    esattamente (es. maniglie a 2/3 del raggio nel punto small 32): qui la si rialza a cubica."""
    from fontTools.pens.basePen import BasePen

    class Rec(BasePen):
        def __init__(self):
            super().__init__(None)
            self.out = []

        def _moveTo(self, p):
            self.out.append(("M", [p]))

        def _lineTo(self, p):
            self.out.append(("L", [p]))

        def _curveToOne(self, a, b, c):
            self.out.append(("C", [a, b, c]))

        def _closePath(self):
            self.out.append(("Z", []))

    r = Rec()
    path.draw(r)
    return r.out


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
    rep = f"{name}: contorni {ncont}, nodi {nodes}, coordinate non intere {nonint}, estremi senza nodo {extrema}"
    if need_int and nonint:
        rep += "  <-- ATTENZIONE: la variante small deve avere solo coordinate intere"
    return rep


LINT = []


def write_svg(name, contours, box, comment, need_int=False, subtract=None):
    """box = (x0, y0, x1, y1) in coordinate y-su; il viewBox è 0 0 (x1-x0) (y1-y0)."""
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
    return path


BASE_NOTE = "Base di costruzione F3 (candidato B, D1-04): NON e' il master definitivo, va rifinita a mano dall'autore."


def build():
    # wordmark: scatola = limiti del segno (overshoot compreso), nessun margine
    wm, W = wordmark_contours()
    x0, y0, x1, y1 = bbox(wm)
    box = (0, int(round(y0)), W, int(round(y1)))
    write_svg("wordmark.svg", wm, box, f"Wordmark SOLI con la I puntata. u = {U}. {BASE_NOTE}")
    # monogramma
    write_svg("mark.svg", mark_contours(), (0, 0, MARK, MARK),
              f"Monogramma S puntata, quadrato 24 u ({MARK}). {BASE_NOTE}")
    # small
    for px in (16, 24, 32):
        write_svg(f"mark-small-{px}.svg", small_contours(px), (0, 0, px, px),
                  f"Monogramma small ridisegnato per {px} px, coordinate intere. {BASE_NOTE}", need_int=True)
    # app icon: fondo pieno meno il segno
    bg, mk = icon_contours()
    write_svg("appicon-1024.svg", bg, (0, 0, ICON, ICON),
              f"App icon 1024: fondo pieno, segno in negativo, dentro la zona 61% e il cerchio r=40%. {BASE_NOTE}",
              subtract=mk)
    # lockup
    for name, cs, note in (("lockup.svg", lockup_h(), "Lockup orizzontale: segno 1.5x, luce 6 u"),
                           ("lockup-verticale.svg", lockup_v(), "Lockup verticale: segno 2x, luce 10 u")):
        bx0, by0, bx1, by1 = bbox(cs)
        box = (int(round(bx0)), int(round(by0)), int(round(bx1)), int(round(by1)))
        write_svg(name, cs, box, f"{note}. {BASE_NOTE}")


def icon_checks():
    """Zona sicura quadrata 61% e cerchio maskable r = 40%: verifica numerica sul contorno appiattito."""
    mk = icon_mark_contours()
    x0, y0, x1, y1 = bbox(mk)
    lo, hi = ICON * (1 - SAFE) / 2, ICON * (1 + SAFE) / 2
    rmax = max(((x - ICON / 2) ** 2 + (y - ICON / 2) ** 2) ** 0.5 for poly in flatten(mk) for x, y in poly)
    return dict(bbox=(round(x0), round(y0), round(x1), round(y1)), safe=(round(lo, 1), round(hi, 1)),
                in_safe=lo <= x0 and x1 <= hi and lo <= y0 and y1 <= hi,
                rmax=round(rmax, 1), rlim=CIRCLE * ICON, in_circle=rmax <= CIRCLE * ICON)


if __name__ == "__main__":
    build()
    for line in LINT:
        print(line)
    dx, dy, info = mark_placement()
    print("monogramma: traslazione", dx, dy, {k: round(v, 1) for k, v in info.items()})
    print("app icon:", icon_checks())
    if "--no-sheet" not in sys.argv:
        sys.path.insert(0, HERE)
        import _sheet  # noqa: E402  (importa questo file come modulo _build e rigenera i controlli)
        _sheet.main()
