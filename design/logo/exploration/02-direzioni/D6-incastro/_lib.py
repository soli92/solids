"""Helper di esplorazione D6 (F2). Non master: geometria generata per schizzi."""
import math
import pathops
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONTS = "/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/"
U, D, I = pathops.PathOp.UNION, pathops.PathOp.DIFFERENCE, pathops.PathOp.INTERSECTION


def union(*ps):
    out = pathops.Path()
    for p in ps:
        out = pathops.op(out, p, U)
    return out


def diff(a, *bs):
    for b in bs:
        a = pathops.op(a, b, D)
    return a


def inter(a, b):
    return pathops.op(a, b, I)


def poly(pts):
    p = pathops.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    p.close()
    return p


def rect(x0, y0, x1, y1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def circle(cx, cy, r, n=96):
    # cubic approximation (4 arcs)
    k = 0.5522847498 * r
    p = pathops.Path()
    p.moveTo(cx + r, cy)
    p.cubicTo(cx + r, cy + k, cx + k, cy + r, cx, cy + r)
    p.cubicTo(cx - k, cy + r, cx - r, cy + k, cx - r, cy)
    p.cubicTo(cx - r, cy - k, cx - k, cy - r, cx, cy - r)
    p.cubicTo(cx + k, cy - r, cx + r, cy - k, cx + r, cy)
    p.close()
    return p


def grow_poly(pts, g):
    """Offset approssimato di un poligono convesso/ortogonale: usa stroke di skia."""
    p = poly(pts)
    s = pathops.Path()
    s.addPath(p)
    s.stroke(2 * g, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 10)
    return union(s, p)


def grow(path, g):
    s = pathops.Path(); s.addPath(path)
    s.stroke(2 * g, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 10)
    return union(s, path)


def letters(font, text, axes=None, tracking=0):
    """Ritorna (lista glifi, metriche). Coordinate font, y verso l'alto."""
    path = FONTS + font + ".ttf"
    tt = TTFont(path)
    axes = axes or {}
    if "fvar" in tt:
        lim = {a.axisTag: a.defaultValue for a in tt["fvar"].axes}
        lim.update({k: v for k, v in axes.items() if k in lim})
        tt = instancer.instantiateVariableFont(tt, lim)
    gs = tt.getGlyphSet(); order = tt.getGlyphOrder()
    face = hb.Face(hb.Blob.from_file_path(path)); f = hb.Font(face)
    if axes:
        f.set_variations(axes)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(f, buf, {"kern": True, "liga": False})
    out = []; x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        p = pathops.Path()
        gs[order[info.codepoint]].draw(TransformPen(p.getPen(gs), (1, 0, 0, 1, x + pos.x_offset, pos.y_offset)))
        p.simplify()
        out.append({"path": p, "x": x, "adv": pos.x_advance, "b": p.bounds})
        x += pos.x_advance + tracking
    os2 = tt["OS/2"]
    return out, {"xh": os2.sxHeight, "cap": os2.sCapHeight, "upm": tt["head"].unitsPerEm}


def to_d(path, flip=False, H=0):
    pen = SVGPathPen(None, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
    m = (1, 0, 0, -1, 0, H) if flip else (1, 0, 0, 1, 0, 0)
    path.draw(TransformPen(pen, m))
    return pen.getCommands()


def write_svg(fn, path, flip, pad_frac=0.08, square=False, title=""):
    x0, y0, x1, y1 = path.bounds
    if flip:  # coordinate font: porto y in giu'
        H = y1 + y0
        d = to_d(path, True, H)
        y0, y1 = H - y1, H - y0
    else:
        d = to_d(path)
    w, h = x1 - x0, y1 - y0
    if square:
        s = max(w, h); pad = s * pad_frac
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        vb = (cx - s / 2 - pad, cy - s / 2 - pad, s + 2 * pad, s + 2 * pad)
    else:
        pad = h * pad_frac
        vb = (x0 - pad, y0 - pad, w + 2 * pad, h + 2 * pad)
    vbs = " ".join("%.1f" % v for v in vb)
    with open(fn, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vbs}" role="img" aria-label="{title}">'
                f'<path fill="currentColor" fill-rule="nonzero" d="{d}"/></svg>\n')


def hslice(p, y0, y1, xpad=1e5):
    return inter(p, rect(-xpad, y0, xpad, y1))
