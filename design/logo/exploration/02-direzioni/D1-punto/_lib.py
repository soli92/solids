"""Libreria minima per gli schizzi D1 «Punto» (F2, esplorazione: NON master).

Lavora in coordinate font normalizzate a 1000 unità/em, asse y verso l'alto, baseline y=0.
Le lettere vengono dai tracciati reali dei font OFL (harfbuzz per kerning), le forme
d'accento sono disegnate qui. Le booleane (unione, sottrazione) usano skia-pathops,
così ogni SVG esce come un unico tracciato pieno, senza stroke né sovrapposizioni.
"""
import math

import pathops
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONTS = "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/"


def _instance(font, axes):
    tt = TTFont(FONTS + font)
    if "fvar" in tt:
        limits = {a.axisTag: a.defaultValue for a in tt["fvar"].axes}
        limits.update({k: v for k, v in axes.items() if k in limits})
        tt = instancer.instantiateVariableFont(tt, limits)
    return tt


def glyph_path(gs, name, k, dx):
    rec = DecomposingRecordingPen(gs)
    gs[name].draw(rec)
    p = pathops.Path()
    rec.replay(TransformPen(p.getPen(), (k, 0, 0, k, dx, 0)))
    return pathops.simplify(p)


def word(font, text, axes, tracking=0.0):
    """Restituisce (letters, metrics). letters: lista di dict ch, path, x0 (avanzamento)."""
    tt = _instance(font, axes)
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    upm = tt["head"].unitsPerEm
    k = 1000.0 / upm
    os2 = tt["OS/2"]
    blob = hb.Blob.from_file_path(FONTS + font)
    hf = hb.Font(hb.Face(blob))
    if axes:
        hf.set_variations(axes)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hf, buf, {"kern": True, "liga": False})
    x = 0.0
    letters = []
    for i, (inf, pos) in enumerate(zip(buf.glyph_infos, buf.glyph_positions)):
        name = order[inf.codepoint]
        letters.append({"ch": text[inf.cluster], "path": glyph_path(gs, name, k, x * k), "x0": x * k,
                        "adv": pos.x_advance * k})
        x += pos.x_advance + tracking * upm / 1000.0
    m = {"xh": os2.sxHeight * k, "cap": os2.sCapHeight * k, "width": x * k}
    return letters, m


def contours(path):
    return list(path.contours)


def bounds(path):
    return path.bounds  # (xmin, ymin, xmax, ymax)


def split_dot(ipath):
    """Separa la «i» in (asta, punto): il punto è il contorno più alto."""
    cs = contours(ipath)
    cs.sort(key=lambda c: c.bounds[1])
    stem, dot = cs[0], cs[-1]
    return stem, dot


def union(paths):
    out = pathops.Path()
    for p in paths:
        out = pathops.op(out, p, pathops.PathOp.UNION)
    return out


def diff(a, b):
    return pathops.op(a, b, pathops.PathOp.DIFFERENCE)


def inter(a, b):
    return pathops.op(a, b, pathops.PathOp.INTERSECTION)


def poly(pts):
    p = pathops.Path()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    return p


def rect(x0, y0, x1, y1):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def rot_rect(cx, cy, w, h, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + dx * c - dy * s, cy + dx * s + dy * c))
    return poly(pts)


def circle(cx, cy, r):
    kk = 0.5522847498 * r
    p = pathops.Path()
    p.moveTo(cx + r, cy)
    p.cubicTo(cx + r, cy + kk, cx + kk, cy + r, cx, cy + r)
    p.cubicTo(cx - kk, cy + r, cx - r, cy + kk, cx - r, cy)
    p.cubicTo(cx - r, cy - kk, cx - kk, cy - r, cx, cy - r)
    p.cubicTo(cx + kk, cy - r, cx + r, cy - kk, cx + r, cy)
    p.close()
    return p


def translate(path, dx, dy=0.0):
    p = pathops.Path()
    path.draw(TransformPen(p.getPen(), (1, 0, 0, 1, dx, dy)))
    return p


def scale(path, s, ox=0.0, oy=0.0):
    p = pathops.Path()
    path.draw(TransformPen(p.getPen(), (s, 0, 0, s, ox - s * ox, oy - s * oy)))
    return p


def to_svg(path, pad=0.0, square=False, comment=""):
    """Emette un SVG con un solo <path fill="currentColor">, y capovolta, viewBox sui limiti."""
    path = pathops.simplify(path)
    x0, y0, x1, y1 = path.bounds
    if square:
        w, h = x1 - x0, y1 - y0
        side = max(w, h) + 2 * pad
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        vx, vy, vw, vh = cx - side / 2, -(cy + side / 2), side, side
    else:
        vx, vy, vw, vh = x0 - pad, -(y1 + pad), (x1 - x0) + 2 * pad, (y1 - y0) + 2 * pad
    pen = SVGPathPen(None, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
    path.draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
    c = f"<!-- {comment} -->\n" if comment else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx:.1f} {vy:.1f} {vw:.1f} {vh:.1f}">\n{c}'
            f'<path fill="currentColor" d="{pen.getCommands()}"/>\n</svg>\n')


def to_shapely(path, steps=16):
    """Appiattisce un tracciato pathops in un (Multi)Polygon shapely (regola nonzero risolta da simplify)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    rings, cur, last = [], [], None
    for verb, pts in pathops.simplify(path).segments:
        if verb == "moveTo":
            cur = [pts[0]]
        elif verb == "lineTo":
            cur.append(pts[0])
        elif verb in ("curveTo", "qCurveTo"):
            p0 = cur[-1]
            for t in range(1, steps + 1):
                u = t / steps
                if verb == "curveTo":
                    a, b, c = pts
                    x = (1-u)**3*p0[0] + 3*(1-u)**2*u*a[0] + 3*(1-u)*u*u*b[0] + u**3*c[0]
                    y = (1-u)**3*p0[1] + 3*(1-u)**2*u*a[1] + 3*(1-u)*u*u*b[1] + u**3*c[1]
                else:
                    a, c = pts[0], pts[-1]
                    x = (1-u)**2*p0[0] + 2*(1-u)*u*a[0] + u*u*c[0]
                    y = (1-u)**2*p0[1] + 2*(1-u)*u*a[1] + u*u*c[1]
                cur.append((x, y))
        elif verb in ("closePath", "endPath"):
            if len(cur) > 2:
                rings.append(Polygon(cur).buffer(0))
            cur = []
    # pathops.simplify dà contorni esterni e fori con verso opposto: XOR li ricompone
    out = None
    for r in rings:
        out = r if out is None else out.symmetric_difference(r)
    return out
