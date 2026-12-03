"""F4 — genera gli stimoli SVG in stimoli/ e li inserisce in kit-sessione.html.

Uso (dalla radice del repo):
    <venv>/bin/python -I design/logo/tests/f4/_build_stimoli.py

Dipendenze: fontTools (solo per gli stimoli di test: varianti P3 con la S di Helvetica e distrattori).
I font servono SOLO a questi stimoli di test, mai al master. Il master B non viene modificato.

Spazio delle coordinate: quello di master/B-d1-04/rifinito/mark.svg (960 x 960, y verso il basso).
S: x 246-714, y 256-836 (altezza 580). Punto: centro (480,141), diametro 136.
Ogni variante P3 cambia UN solo tratto rispetto al segno vero.
"""
import json
import math
import os
import re
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTCollection, TTFont
from fontTools.varLib import instancer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MASTER = os.path.join(REPO, "design/logo/master/B-d1-04/rifinito")
ATTUALE = os.path.join(REPO, "docs/brand-assets/soli-icons")
OUT = os.path.join(HERE, "stimoli")
FONTS = os.environ.get("F4_FONTS", "")  # cartella dei font OFL (DMSans.ttf, Inter.ttf)
SYS = "/System/Library/Fonts"

# --------------------------------------------------------------------------- S del master, per segmenti
S0 = (598, 290)
SEGS = [
    ("C", (566, 274), (524, 256), (466, 256)),
    ("C", (330, 256), (246, 354), (246, 452)),
    ("C", (246, 534), (367, 577), (466, 613)),   # bordo basso della spina (nodo Lo-spina)
    ("C", (532, 637), (592, 665), (592, 688)),
    ("C", (592, 714), (516, 728), (470, 728)),
    ("C", (421, 728), (382, 712), (362, 702)),   # -> terminale basso, angolo alto
    ("L", (362, 802)),                             # taglio verticale del terminale basso
    ("C", (394, 818), (436, 836), (494, 836)),
    ("C", (630, 836), (714, 738), (714, 640)),
    ("C", (714, 558), (593, 515), (494, 479)),   # bordo alto della spina
    ("C", (428, 455), (368, 427), (368, 404)),
    ("C", (368, 378), (444, 364), (490, 364)),
    ("C", (539, 364), (578, 380), (598, 390)),   # -> terminale alto, angolo basso
]
DOT_C, DOT_R = (480, 141), 68


def fmt(v):
    return str(int(round(v)))


def s_path(start, segs, close_with=None):
    d = "M%s %s" % (fmt(start[0]), fmt(start[1]))
    for s in segs:
        if s[0] == "C":
            d += "C" + " ".join("%s %s" % (fmt(p[0]), fmt(p[1])) for p in s[1:])
        elif s[0] == "L":
            d += "L%s %s" % (fmt(s[1][0]), fmt(s[1][1]))
        elif s[0] == "A":
            d += s[1]
    if close_with:
        d += close_with
    return d + "Z"


def circle(c, r):
    x, y = c
    k = 0.5523 * r
    return ("M%s %sC%s %s %s %s %s %sC%s %s %s %s %s %sC%s %s %s %s %s %sC%s %s %s %s %s %sZ" % tuple(
        fmt(v) for v in (
            x + r, y,
            x + r, y + k, x + k, y + r, x, y + r,
            x - k, y + r, x - r, y + k, x - r, y,
            x - r, y - k, x - k, y - r, x, y - r,
            x + k, y - r, x + r, y - k, x + r, y)))


def square(c, side):
    x, y = c
    h = side / 2
    return "M%s %sL%s %sL%s %sL%s %sZ" % tuple(fmt(v) for v in (x - h, y - h, x + h, y - h, x + h, y + h, x - h, y + h))


def svg(d, vb="0 0 960 960", note=""):
    c = "<!-- %s -->\n" % note if note else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s">\n%s<path fill="currentColor" d="%s"/>\n</svg>\n'
            % (vb, c, d))


# --------------------------------------------------------------------------- geometria delle varianti
def blossom(P, u):
    """Blossom di una cubica con 3 parametri (u1,u2,u3)."""
    pts = list(P)
    for t in u:
        pts = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(pts, pts[1:])]
    return pts[0]


def rot(p):  # simmetria centrale della S, centro (480,546)
    return (960 - p[0], 1092 - p[1])


def variant_spina_sottile(d=22):
    n = (4 / math.hypot(4, 11), -11 / math.hypot(4, 11))  # normale dal bordo basso verso il bordo alto
    segs = [list(s) for s in SEGS]
    mv = lambda p, k: (p[0] + n[0] * k, p[1] + n[1] * k)
    segs[2][2] = mv(segs[2][2], d); segs[2][3] = mv(segs[2][3], d); segs[3][1] = mv(segs[3][1], d)
    segs[9][2] = mv(segs[9][2], -d); segs[9][3] = mv(segs[9][3], -d); segs[10][1] = mv(segs[10][1], -d)
    return s_path(S0, [tuple(s) for s in segs])


def trim_to_x(P, X):
    """Parte iniziale della cubica P, da t=0 al punto dove x = X (taglio esatto, nessuna estrapolazione)."""
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        if (blossom(P, (m, m, m))[0] - X) * (P[0][0] - X) > 0:
            lo = m
        else:
            hi = m
    t = (lo + hi) / 2
    return [P[0], blossom(P, (0, 0, t)), blossom(P, (0, t, t)), blossom(P, (t, t, t))]


def variant_terminali_obliqui(X=558):
    """Terminali tagliati perpendicolari al tratto invece che in verticale: si accorcia solo il bordo interno
    del terminale fino a x = X; l'angolo esterno resta dov'e'."""
    inner = [(490, 364), (539, 364), (578, 380), (598, 390)]
    i = trim_to_x(inner, X)
    ib = [rot(p) for p in i]
    segs = list(SEGS)
    segs[5] = ("C", ib[1], ib[2], ib[3])
    segs[12] = ("C", i[1], i[2], i[3])
    return s_path(S0, segs)


# --------------------------------------------------------------------------- glifi da font (solo stimoli di test)
def load(path, idx=None, wght=None):
    f = TTCollection(path).fonts[idx] if idx is not None else TTFont(path)
    if wght is not None and "fvar" in f:
        loc = {"wght": wght}
        if any(a.axisTag == "opsz" for a in f["fvar"].axes):
            loc["opsz"] = max(a.maxValue for a in f["fvar"].axes if a.axisTag == "opsz")
        f = instancer.instantiateVariableFont(f, loc)
    return f


def glyph(font, ch, H, cx, ybottom):
    gs = font.getGlyphSet()
    name = font.getBestCmap()[ord(ch)]
    bp = BoundsPen(gs)
    gs[name].draw(bp)
    x0, y0, x1, y1 = bp.bounds
    s = H / (y1 - y0)
    tx = cx - (x0 + x1) / 2 * s
    ty = ybottom + y0 * s
    pen = SVGPathPen(gs, ntos=lambda v: fmt(v))
    gs[name].draw(TransformPen(pen, (s, 0, 0, -s, tx, ty)))
    return pen.getCommands(), (x1 - x0) * s


# --------------------------------------------------------------------------- logo attuale: ritaglio al contenuto
def attuale(name):
    src = open(os.path.join(ATTUALE, name)).read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', src).group(1).split()]
    tr = re.search(r'translate\(([-\d.]+),([-\d.]+)\) scale\(([-\d.]+),([-\d.]+)\)', src)
    tx, ty, sx, sy = (float(v) for v in tr.groups())
    paths = re.findall(r'<path d="([^"]+)"', src, re.S)
    bp = BoundsPen(None)
    for d in paths:
        parse_path(d.replace("\n", " "), bp)
    x0, y0, x1, y1 = bp.bounds
    X0, X1 = tx + sx * x0, tx + sx * x1
    Y0, Y1 = ty + sy * y1, ty + sy * y0
    body = "".join('<path d="%s"/>' % " ".join(d.split()) for d in paths)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%.1f %.1f %.1f %.1f">\n'
            '<!-- Logo attuale (controllo), %s: tracciato potrace originale, solo ritagliato al contenuto. -->\n'
            '<g transform="translate(%s,%s) scale(%s,%s)" fill="currentColor" stroke="none">%s</g>\n</svg>\n'
            % (X0, Y0, X1 - X0, Y1 - Y0, name, tx, ty, sx, sy, body))


def main():
    if not FONTS or not os.path.isdir(FONTS):
        sys.exit("Imposta F4_FONTS sulla cartella dei font OFL (DMSans.ttf, Inter.ttf).")
    os.makedirs(OUT, exist_ok=True)
    mark = open(os.path.join(MASTER, "mark.svg")).read()
    mark_d = re.search(r' d="([^"]+)"', mark).group(1)
    s_true = s_path(S0, SEGS)
    assert mark_d.startswith(s_true[:-1]), "la S ricostruita non coincide con mark.svg"

    dot = circle(DOT_C, DOT_R)
    helv = load(os.path.join(SYS, "Helvetica.ttc"), 1)
    helv_s, _ = glyph(helv, "S", 580, 480, 836)
    files = {
        # --- P3 scelta forzata: il vero + varianti a un tratto
        "p3-vero.svg": (mark_d, "P3: il segno vero (copia di mark.svg)"),
        "p3-v1-punto-quadrato.svg": (s_true + square(DOT_C, 120), "P3 v1: punto quadrato (stessa area)"),
        "p3-v2-punto-spostato.svg": (s_true + circle((560, DOT_C[1]), DOT_R), "P3 v2: punto spostato a destra di 2 u, sopra il terminale"),
        "p3-v3-punto-piccolo.svg": (s_true + circle(DOT_C, 46), "P3 v3: punto piu piccolo (diametro 0,68x)"),
        "p3-v4-spina-sottile.svg": (variant_spina_sottile() + dot, "P3 v4: spina sottile (circa 92 invece di 135, piu leggera delle pance)"),
        "p3-v5-terminali-obliqui.svg": (variant_terminali_obliqui() + dot, "P3 v5: terminali tagliati perpendicolari al tratto invece che in verticale"),
        "p3-v6-s-helvetica.svg": (helv_s + dot, "P3 v6: S di Helvetica Bold (stessa altezza) + lo stesso punto. Solo stimolo di test"),
    }
    # --- P3 falso riconoscimento: distrattori generici mai mostrati prima
    dm = load(os.path.join(FONTS, "DMSans.ttf"), wght=900)
    d1, w1 = glyph(dm, "S", 580, 480, 836)
    files["p3-d1-dmsans-s-punto.svg"] = (d1 + circle((480, 150), 64), "Distrattore d1: S DM Sans Black + punto sopra (S puntata generica)")
    fu = load(os.path.join(SYS, "Supplemental/Futura.ttc"), 2)
    files["p3-d2-futura-s.svg"] = (glyph(fu, "S", 640, 480, 800)[0], "Distrattore d2: S Futura Bold")
    ge = TTFont(os.path.join(SYS, "Supplemental/Georgia Bold.ttf"))
    files["p3-d3-georgia-s.svg"] = (glyph(ge, "S", 640, 480, 800)[0], "Distrattore d3: S Georgia Bold")
    ar = TTFont(os.path.join(SYS, "Supplemental/Arial Bold.ttf"))
    files["p3-d4-dollaro.svg"] = (glyph(ar, "$", 760, 480, 860)[0], "Distrattore d4: simbolo del dollaro, Arial Bold")
    it = load(os.path.join(FONTS, "Inter.ttf"), wght=800)
    # anello: cerchio esterno in un verso, interno nel verso opposto -> foro (anche con fill nonzero)
    x, y, r = 480, 480, 340
    k = 0.5523 * r
    inner_rev = ("M%s %sC%s %s %s %s %s %sC%s %s %s %s %s %sC%s %s %s %s %s %sC%s %s %s %s %s %sZ" % tuple(fmt(v) for v in (
        x + r, y, x + r, y - k, x + k, y - r, x, y - r, x - k, y - r, x - r, y - k, x - r, y,
        x - r, y + k, x - k, y + r, x, y + r, x + k, y + r, x + r, y + k, x + r, y)))
    files["p3-d5-inter-s-cerchio.svg"] = (circle((480, 480), 400) + inner_rev + glyph(it, "S", 400, 480, 680)[0],
                                          "Distrattore d5: S Inter ExtraBold dentro un anello (lettera nel cerchio)")
    for name, (d, note) in files.items():
        open(os.path.join(OUT, name), "w").write(svg(d, note=note + ". F4, generato da _build_stimoli.py"))

    # --- copie dei master e del controllo per P1/P4/P5/P6/lettura
    for src, dst in [("lockup.svg", "b-lockup.svg"), ("wordmark.svg", "b-wordmark.svg"),
                     ("mark-small-16.svg", "b-mark-16.svg"), ("mark-small-24.svg", "b-mark-24.svg"),
                     ("mark.svg", "b-mark.svg")]:
        open(os.path.join(OUT, dst), "w").write(open(os.path.join(MASTER, src)).read())
    open(os.path.join(OUT, "attuale-lockup.svg"), "w").write(attuale("soli-icon-4x3-with-text-mono.svg"))
    open(os.path.join(OUT, "attuale-segno.svg"), "w").write(attuale("soli-icon-1x1-symbol-only-mono.svg"))

    # --- inserimento in kit-sessione.html (blocco fra i marcatori)
    data = {}
    for name in sorted(os.listdir(OUT)):
        if name.endswith(".svg"):
            t = open(os.path.join(OUT, name)).read()
            t = re.sub(r"<!--.*?-->\n?", "", t, flags=re.S).strip()
            data[name[:-4]] = t
    for page in ("kit-sessione.html",):
        p = os.path.join(HERE, page)
        if not os.path.exists(p):
            continue
        html = open(p).read()
        block = "/*BEGIN-STIMOLI*/\nconst STIMOLI = " + json.dumps(data, ensure_ascii=False) + ";\n/*END-STIMOLI*/"
        html2, n = re.subn(r"/\*BEGIN-STIMOLI\*/.*?/\*END-STIMOLI\*/", lambda m: block, html, flags=re.S)
        assert n == 1, "marcatori non trovati in " + page
        open(p, "w").write(html2)
    print("stimoli:", len(data))


if __name__ == "__main__":
    main()
