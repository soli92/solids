"""F5 — sistema congelato del marchio «Soli» (B V3 «Spina», colore Verderame).

Genera TUTTA la cartella design/logo/consegna/ dai master, senza ridisegnare:
- master (sola lettura): ../master/B-d1-04/rifinito/{mark,wordmark,lockup,lockup-verticale,mark-small-16/24/32}.svg
- operazioni ammesse: separare il sotto-tracciato del punto, traslare, scalare in modo uniforme, aggiungere
  il nome di prodotto (V8) da Inter. Nessun nodo del marchio viene spostato a mano.

Uscite
- *.svg                SVG finali (S1-S9), ottimizzati con SVGO 4 (preset-default) se `npx svgo@4` è disponibile
- png/*.png            PNG dei SVG principali (Chromium headless)
- favicon/             favicon.ico (16+32), icon.svg (prefers-color-scheme), apple-touch-icon.png, icon-192.png,
                       icon-512.png, icon-maskable-512.png, site.webmanifest
- contrasti.md         T9 (generato: nessun numero scritto a mano)
- lint.txt             controlli S1-S9 sui file finali e controlli sui raster
- sheet.html, sheet.png

Uso (dalla radice del repo o da qui):
    <venv>/bin/python -I design/logo/consegna/_build.py
Variabili d'ambiente facoltative: SOLI_CHROME (chrome-headless-shell), SOLI_INTER_TTF (Inter variabile, OFL),
SOLI_NODE_BIN (cartella con npx). Senza Inter la V8 non si rigenera (il resto sì).
"""
import glob
import html
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(os.path.dirname(HERE), "master", "B-d1-04", "rifinito")
PNG_DIR = os.path.join(HERE, "png")
FAV_DIR = os.path.join(HERE, "favicon")

CHROME = os.environ.get("SOLI_CHROME") or os.path.expanduser(
    "~/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell")
INTER = os.environ.get("SOLI_INTER_TTF") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "_fonts", "Inter.ttf")
NODE_BIN = os.environ.get("SOLI_NODE_BIN") or next(iter(sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/v22*/bin")))), "")

# ======================================================================================
# 1. Colori (decisions.md, F5: Verderame) e sfondi (src/tokens/themes/{light,dark}.json)
# ======================================================================================
BRAND = "#0B8673"          # --soli-brand, sfondi chiari
BRAND_ON_DARK = "#2E9A86"  # --soli-brand-on-dark, sfondi scuri
NEUTRAL = "#0B0F14"        # corpo su chiaro
INVERSE = "#FFFFFF"        # corpo su scuro
FILL_BRAND = f"var(--soli-brand, {BRAND})"
FILL_ON_DARK = f"var(--soli-brand-on-dark, {BRAND_ON_DARK})"

BG_LIGHT = [("#FFFFFF", "bianco / bg.elevated light"), ("#FAFBFC", "bg.canvas light"),
            ("#F6F9FF", "surface M3 light"), ("#F0F2F5", "bg.surface light")]
# Sfondi chiari dei temi del DS con fondo colorato (G6, visual oracle): ammessi solo se ogni elemento >= 3:1.
BG_THEME_LIGHT = [("#F0E6D2", "Fantasy bg.canvas"), ("#E4D5BC", "Fantasy bg.surface"),
                  ("#FAF6EE", "Fantasy bg.elevated")]
BG_DARK = [("#111317", "surface M3 dark"), ("#0C0E12", "bg.canvas dark"), ("#161922", "bg.surface dark"),
           ("#1E2430", "bg.elevated dark"), ("#0B0F14", "neutral #0B0F14"), ("#000000", "nero")]
# sfondi vietati, misurati (non esaustivo: ogni sfondo non elencato fra gli ammessi va misurato prima)
BG_FORBIDDEN = [("#0B8673", "brand Verderame"), ("#2E9A86", "brand on-dark"), ("#2563EB", "primary / link light"),
                ("#1C55D0", "primary M3 light"), ("#60A5FA", "primary dark"), ("#DC2626", "danger"),
                ("#16A34A", "success"), ("#D97706", "warning"), ("#838993", "border.strong light"),
                ("#727781", "outline M3"), ("#4B5563", "text.secondary light")]

# ======================================================================================
# 2. Misure (u = 40 unità di disegno = 1/24 della tela del master monogramma). Vedi misure.md.
# ======================================================================================
U = 40
CLEAR_U = {"lockup": 10, "vertical": 10, "product": 10, "wordmark": 7, "mark": 4}   # area di rispetto [I]
MIN_PX = {"lockup": 50, "vertical": 65, "product": 50, "wordmark": 20, "mark": 40, "small": 16}  # altezza CSS px
LOCKUP_DS_GAP = 5 * U      # V8: luce fra il punto della i e la D, come la luce segno-wordmark del lockup
DS_WGHT, DS_OPSZ = 600, 32  # Inter SemiBold, ottica display
XH = 420                   # altezza x piatta del wordmark (10.5 u): l'altezza delle maiuscole di «DS»
LOCKUP_BASE = 1068         # linea di base del wordmark nel lockup (piede della l e della i)


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(h):
    h = h.lstrip("#")
    r, g, b = (_lin(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ======================================================================================
# 3. Tracciati: lettura dei master (solo M L C Z assoluti, coordinate intere) e trasformazioni
# ======================================================================================
TOK = re.compile(r"[MLCZ]|-?\d+(?:\.\d+)?")


def parse(d):
    subs, cur, toks, i = [], None, TOK.findall(d), 0
    while i < len(toks):
        t = toks[i]
        if t == "M":
            cur = [("M", [(float(toks[i + 1]), float(toks[i + 2]))])]; subs.append(cur); i += 3
        elif t == "L":
            cur.append(("L", [(float(toks[i + 1]), float(toks[i + 2]))])); i += 3
        elif t == "C":
            cur.append(("C", [(float(toks[i + k]), float(toks[i + k + 1])) for k in (1, 3, 5)])); i += 7
        elif t == "Z":
            cur.append(("Z", [])); i += 1
        else:
            raise ValueError(t)
    return subs


def num(v):
    v = round(v, 2)
    return str(int(v)) if v == int(v) else ("%.2f" % v).rstrip("0").rstrip(".")


def to_d(subs, f=lambda p: p):
    out = []
    for sp in subs:
        for cmd, pts in sp:
            out.append(cmd + " ".join("%s %s" % (num(x), num(y)) for x, y in map(f, pts)))
    return "".join(out)


def nodes(subs):
    return [p for sp in subs for cmd, pts in sp for p in (pts[-1:] if cmd == "C" else pts)]


def flat_pts(subs, steps=32):
    out = []
    for sp in subs:
        cur = None
        for cmd, pts in sp:
            if cmd in ("M", "L"):
                cur = pts[0]; out.append(cur)
            elif cmd == "C":
                a, b, c = pts
                for k in range(1, steps + 1):
                    t = k / steps; m = 1 - t
                    out.append((m ** 3 * cur[0] + 3 * m * m * t * a[0] + 3 * m * t * t * b[0] + t ** 3 * c[0],
                                m ** 3 * cur[1] + 3 * m * m * t * a[1] + 3 * m * t * t * b[1] + t ** 3 * c[1]))
                cur = c
    return out


def bbox(subs):
    xs, ys = zip(*nodes(subs))   # i master hanno un nodo su ogni estremo (lint del master: 0 estremi senza nodo)
    return min(xs), min(ys), max(xs), max(ys)


def read_master(name):
    s = open(os.path.join(MASTER, name)).read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', s).group(1).split()]
    return vb, parse(re.search(r' d="([^"]+)"', s).group(1))


# punto d'inizio del sotto-tracciato del punto colorato (come colore/_build.py)
DOT_START = {"mark.svg": (548, 141), "wordmark.svg": (1315, 68), "lockup.svg": (604, 136),
             "lockup-verticale.svg": (766, 109), "mark-small-16.svg": (10, 3), "mark-small-24.svg": (14, 3),
             "mark-small-32.svg": (18, 5)}


def split(name):
    vb, subs = read_master(name)
    dot = [sp for sp in subs if sp[0][1][0] == DOT_START[name]]
    assert len(dot) == 1, name
    return vb, [sp for sp in subs if sp is not dot[0]], dot


# ======================================================================================
# 4. V8: «DS» in Inter (OFL), tracciati, maiuscole alte quanto la x del wordmark
# ======================================================================================
def ds_outline(x_left, baseline, cap_target):
    import pathops
    import uharfbuzz as hb
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    loc = {"wght": DS_WGHT, "opsz": DS_OPSZ}
    font = instancer.instantiateVariableFont(TTFont(INTER), loc)
    gs, order = font.getGlyphSet(), font.getGlyphOrder()
    hbf = hb.Font(hb.Face(hb.Blob.from_file_path(INTER))); hbf.set_variations(loc)
    buf = hb.Buffer(); buf.add_str("DS"); buf.guess_segment_properties(); hb.shape(hbf, buf, {"kern": True})
    path, x = pathops.Path(), 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gs[order[info.codepoint]].draw(TransformPen(path.getPen(), (1, 0, 0, 1, x + pos.x_offset, pos.y_offset)))
        x += pos.x_advance
    path.simplify()
    dpath = pathops.Path(); gs["D"].draw(dpath.getPen())
    cap = dpath.bounds[3]                       # sommità piatta della D = altezza delle maiuscole
    s = cap_target / cap
    x0, y0, x1, y1 = path.bounds
    pen = SVGPathPen(None, ntos=num)
    path.draw(TransformPen(pen, (s, 0, 0, -s, x_left - x0 * s, baseline)))
    version = font["name"].getDebugName(5)
    return pen.getCommands(), x_left + (x1 - x0) * s, dict(cap=cap, s=s, version=version)


# ======================================================================================
# 5. Composizione degli SVG grezzi (prima di SVGO)
# ======================================================================================
def svg(vb, paths):
    body = "".join(f'<path fill="{f}" d="{d}"/>' for f, d in paths)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(num(v) for v in vb)}">{body}</svg>\n'


def variants(vb, body_d, dot_d, colored=True):
    """brand / inverse / mono. colored=False: il punto resta del colore del corpo (un solo path anche in brand)."""
    if colored:
        return {"": svg(vb, [("currentColor", body_d), (FILL_BRAND, dot_d)]),
                "-inverse": svg(vb, [(INVERSE, body_d), (FILL_ON_DARK, dot_d)]),
                "-mono": svg(vb, [("currentColor", body_d + dot_d)])}
    return {"": svg(vb, [("currentColor", body_d + dot_d)]), "-inverse": svg(vb, [(INVERSE, body_d + dot_d)]),
            "-mono": svg(vb, [("currentColor", body_d + dot_d)])}


def icon_art(side, ink_h=None, ink_r=None):
    """Segno del master (tela 960, posizione ottica del master) su fondo pieno, scalato in modo uniforme:
    ink_h = altezza del segno in unità della tela; ink_r = distanza massima dal centro (zona sicura maskable)."""
    _, body, dot = split("mark.svg")
    pts = flat_pts(body + dot)
    if ink_h:
        x0, y0, x1, y1 = bbox(body + dot); k = ink_h / (y1 - y0)
    else:
        k = ink_r / max(math.hypot(x - 480, y - 480) for x, y in pts)
    c = side / 2
    f = lambda p: (c + (p[0] - 480) * k, c + (p[1] - 480) * k)
    rmax = max(math.hypot(*(a - c for a in f(p))) for p in pts)
    tx = [f(p) for p in nodes(body + dot)]
    info = dict(k=k, rmax=rmax, ink=(min(p[0] for p in tx), min(p[1] for p in tx), max(p[0] for p in tx), max(p[1] for p in tx)))
    sq = f"M0 0H{side}V{side}H0Z"
    return body, dot, f, sq, info


def build_raw(raw):
    """Scrive i SVG grezzi in raw/ e restituisce le misure per i documenti."""
    info = {}
    files = {}
    # V4 monogramma: viewBox quadrato stretto sull'inchiostro (S2), sola traslazione
    _, body, dot = split("mark.svg")
    x0, y0, x1, y1 = bbox(body + dot)
    side = max(x1 - x0, y1 - y0)
    tx, ty = math.floor((x0 + x1) / 2 - side / 2), y0
    t = lambda p: (p[0] - tx, p[1] - ty)
    for suf, s in variants([0, 0, side, side], to_d(body, t), to_d(dot, t)).items():
        files[f"logo-mark{suf}.svg"] = s
    info["mark"] = dict(side=side, shift=(tx, ty), ink=(x0 - tx, y0 - ty, x1 - tx, y1 - ty))
    # V5 small 16 / 24 / 32: geometria del master sulla griglia dei pixel, invariata
    for px in (16, 24, 32):
        vb, body, dot = split(f"mark-small-{px}.svg")
        for suf, s in variants(vb, to_d(body), to_d(dot)).items():
            files[f"logo-mark-{px}{suf}.svg"] = s
    # V1, V2: solo il punto del segno è colorato; il punto della i resta nel corpo
    for name, out in (("lockup.svg", "logo"), ("lockup-verticale.svg", "logo-vertical")):
        vb, body, dot = split(name)
        for suf, s in variants(vb, to_d(body), to_d(dot)).items():
            files[f"{out}{suf}.svg"] = s
        info[out] = dict(vb=vb)
    # V3 wordmark: un solo punto (la i), che porta l'accento (come la prova F5 verderame-wordmark-b)
    vb, body, dot = split("wordmark.svg")
    for suf, s in variants(vb, to_d(body), to_d(dot)).items():
        files[f"logo-wordmark{suf}.svg"] = s
    info["wordmark"] = dict(vb=vb)
    # V8 lockup di prodotto: lockup V1 invariato + «DS»
    vb, body, dot = split("lockup.svg")
    if os.path.exists(INTER):
        ds_d, right, dsi = ds_outline(vb[2] + LOCKUP_DS_GAP, LOCKUP_BASE, XH)
        W = math.ceil(right)
        for suf, s in variants([0, 0, W, vb[3]], to_d(body) + ds_d, to_d(dot)).items():
            files[f"logo-product-ds{suf}.svg"] = s
        info["product"] = dict(vb=[0, 0, W, vb[3]], **dsi)
    else:
        print("ATTENZIONE: Inter non trovato (%s): V8 non rigenerata" % INTER)
    # V7 maskable: segno nel cerchio di raggio 40% (con margine: distanza massima 37% del lato)
    body, dot, f, sq, mi = icon_art(1024, ink_r=0.37 * 1024)
    files["logo-mark-maskable.svg"] = svg([0, 0, 1024, 1024], [(NEUTRAL, sq), (INVERSE, to_d(body, f)), (FILL_ON_DARK, to_d(dot, f))])
    info["maskable"] = mi
    for n, s in files.items():
        open(os.path.join(raw, n), "w").write(s)
    return info


# ======================================================================================
# 6. SVGO e lint (S1-S9)
# ======================================================================================
def svgo(raw):
    npx = os.path.join(NODE_BIN, "npx")
    if not os.path.exists(npx):
        print("SVGO non disponibile: copio i SVG grezzi (già senza metadati, coordinate a 2 decimali)")
        for n in os.listdir(raw):
            shutil.copy(os.path.join(raw, n), os.path.join(HERE, n))
        return "non disponibile"
    env = dict(os.environ, PATH=NODE_BIN + os.pathsep + os.environ.get("PATH", ""))
    r = subprocess.run([npx, "-y", "svgo@4", "-q", "-f", raw, "-o", HERE], env=env, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    v = subprocess.run([npx, "-y", "svgo@4", "--version"], env=env, capture_output=True, text=True).stdout.strip()
    return "SVGO " + v + " preset-default"


FORBIDDEN = re.compile(r"<(text|tspan|use|image|mask|clipPath|g|style|filter|linearGradient|radialGradient)\b|stroke|transform|font")


def lint(names):
    out, ok_all = [], True
    for n in sorted(names):
        s = open(os.path.join(HERE, n)).read()
        root = re.search(r"<svg[^>]*>", s).group(0)
        vb = re.search(r'viewBox="([^"]+)"', root)
        errs = []
        if not vb:
            errs.append("S1 viewBox assente")
        if re.search(r'\s(width|height)=', root):
            errs.append("S1 width/height")
        if FORBIDDEN.search(s):
            errs.append("elemento vietato: " + FORBIDDEN.search(s).group(0))
        fills = re.findall(r'<path[^>]*fill="([^"]+)"', s)
        npath = s.count("<path")
        if "-mono" in n and (npath != 1 or fills != ["currentColor"]):
            errs.append("S4 mono: atteso 1 path currentColor")
        if n.startswith("logo-mark") and vb:
            w, h = vb.group(1).split()[2:]
            if w != h:
                errs.append("S2 viewBox non quadrato")
        if "-inverse" in n and "var(--soli-brand-on-dark" not in s:
            errs.append("inverse senza --soli-brand-on-dark")
        if not any(k in n for k in ("-mono", "-inverse", "maskable")) and fills[-1:] != [FILL_BRAND.replace(BRAND, BRAND.lower())] and fills[-1:] != [FILL_BRAND]:
            errs.append("brand: ultimo path non --soli-brand")
        ok_all &= not errs
        out.append("%-34s %5d B  path %d  fill %s  %s" % (n, len(s.encode()), npath, ",".join(fills),
                                                          "OK" if not errs else "ERRORE " + "; ".join(errs)))
    return out, ok_all


# ======================================================================================
# 7. PNG: rendering con Chromium headless, lettura e scrittura minime (zlib) per i controlli e l'ICO
# ======================================================================================
def chrome(html_path, out, w, h, extra=()):
    r = subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--default-background-color=00000000", f"--window-size={w},{h}", f"--screenshot={out}",
                        *extra, "file://" + html_path], capture_output=True, text=True)
    if not os.path.exists(out):
        raise SystemExit("screenshot fallito: " + r.stderr[-400:])


def png_read(path):
    b = open(path, "rb").read()
    i, idat, ihdr = 8, b"", None
    while i < len(b):
        n, = struct.unpack(">I", b[i:i + 4]); t = b[i + 4:i + 8]; d = b[i + 8:i + 8 + n]
        if t == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", d)
        elif t == b"IDAT":
            idat += d
        i += 12 + n
    w, h, depth, ctype = ihdr[:4]
    assert depth == 8 and ctype in (2, 6), ihdr
    bpp = 4 if ctype == 6 else 3
    raw, stride, rows, prev = zlib.decompress(idat), w * bpp, [], bytearray(w * bpp)
    p = 0
    for _ in range(h):
        ft = raw[p]; line = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            up = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if ft == 1:
                line[x] = (line[x] + a) & 255
            elif ft == 2:
                line[x] = (line[x] + up) & 255
            elif ft == 3:
                line[x] = (line[x] + ((a + up) >> 1)) & 255
            elif ft == 4:
                pa, pb, pc = abs(up - c), abs(a - c), abs(a + up - 2 * c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else up if pb <= pc else c)) & 255
        rows.append(bytes(line)); prev = line
    if bpp == 3:
        rows = [bytes(v for k in range(w) for v in (r[3 * k], r[3 * k + 1], r[3 * k + 2], 255)) for r in rows]
    return w, h, rows


def page(inner, w, h, bg="transparent", color=NEUTRAL, extra_css=""):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;background:{bg};color:{color}}}'
            f'svg{{display:block;width:{w}px;height:{h}px}}{extra_css}</style></head><body>{inner}</body></html>')


def render_svg(svg_text, out, w, h, color=NEUTRAL, tmp=None):
    hp = os.path.join(tmp, os.path.basename(out) + ".html")
    open(hp, "w").write(page(svg_text, w, h, color=color))
    chrome(hp, out, w, h)


def color_census(path):
    """Conta i pixel opachi per colore (arrotondato): verifica che il punto sia davvero Verderame e il corpo neutro."""
    w, h, rows = png_read(path)
    cnt = {}
    for r in rows:
        for k in range(0, len(r), 4):
            if r[k + 3] == 255:
                key = "#%02X%02X%02X" % (r[k], r[k + 1], r[k + 2])
                cnt[key] = cnt.get(key, 0) + 1
    return w, h, sorted(cnt.items(), key=lambda kv: -kv[1])[:3]


def ico(pngs, out):
    head = struct.pack("<HHH", 0, 1, len(pngs))
    off, dirs, data = 6 + 16 * len(pngs), b"", b""
    for size, b in pngs:
        dirs += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(b), off + len(data))
        data += b
    open(out, "wb").write(head + dirs + data)


# ======================================================================================
# 8. T9 — contrasti.md
# ======================================================================================
VARIANT_COLORS = {   # elementi colorati di ogni variante (T9: ognuno >= 3:1 sullo sfondo)
    "brand (corpo neutro + punto Verderame)": [("corpo", NEUTRAL), ("punto", BRAND)],
    "mono positivo (currentColor = neutro)": [("segno", NEUTRAL)],
    "inverse (bianco + punto on-dark)": [("corpo", INVERSE), ("punto", BRAND_ON_DARK)],
    "mono negativo (currentColor = bianco)": [("segno", INVERSE)],
}


def t9_rows():
    rows = []
    for vn, cols in VARIANT_COLORS.items():
        for hexbg, name in BG_LIGHT + BG_THEME_LIGHT + BG_DARK + BG_FORBIDDEN:
            vals = [(lbl, contrast(c, hexbg)) for lbl, c in cols]
            rows.append((vn, hexbg, name, vals, min(v for _, v in vals)))
    return rows


def write_contrasts():
    L = ["---", "title: T9 — contrasto delle varianti del marchio «Soli» sugli sfondi", "fase: F5, gate G5 (T9)",
         "generato_da: design/logo/consegna/_build.py (non modificare a mano: rigenerare)",
         "formula: WCAG 2.x, luminanza relativa sRGB; regola interna >= 3:1 per ogni elemento colorato del segno",
         "---", "", "# T9 — contrasto delle varianti sugli sfondi", "",
         "Ogni cella è il contrasto **minimo** fra gli elementi colorati della variante (corpo e punto) e lo sfondo.",
         "La regola interna è ≥ 3:1 per ogni elemento (WCAG esenta i loghi: è una regola nostra, "
         "`wiki/concepts/logo-linee-guida-consegna-svg-react.md` §4). Valori di `colore/contrasti.txt` per i colori "
         "e i 9 sfondi già misurati; qui si aggiungono `bg.canvas light` `#FAFBFC`, le varianti mono e inverse e gli "
         "sfondi vietati.", ""]
    rows = t9_rows()
    for title, bgs in (("Sfondi ammessi — chiari", BG_LIGHT),
                       ("Sfondi ammessi — temi chiari colorati del DS (brand e mono positivo)", BG_THEME_LIGHT),
                       ("Sfondi ammessi — scuri", BG_DARK),
                       ("Sfondi colorati e grigi medi (misurati): vietati per brand e inverse, mono solo dove supera 3:1", BG_FORBIDDEN)):
        L += [f"## {title}", "", "| sfondo | " + " | ".join(VARIANT_COLORS) + " |",
              "|---|" + "---|" * len(VARIANT_COLORS)]
        for hexbg, name in bgs:
            cells = []
            for vn in VARIANT_COLORS:
                r = next(x for x in rows if x[0] == vn and x[1] == hexbg)
                det = " / ".join("%s %.2f" % (l, v) for l, v in r[3]) if len(r[3]) > 1 else ""
                cells.append(("**%.2f**" % r[4] if r[4] >= 3 else "~~%.2f~~ NO" % r[4]) + (f" ({det})" if det else ""))
            L.append(f"| `{hexbg}` {name} | " + " | ".join(cells) + " |")
        L.append("")
    # riepilogo per variante sugli sfondi d'uso
    L += ["## Esito per variante (sfondi d'uso)", "",
          "| variante | sfondi d'uso | min | sfondo peggiore | esito |", "|---|---|---|---|---|"]
    for vn, bgs, lbl in (("brand (corpo neutro + punto Verderame)", BG_LIGHT, "chiari"),
                         ("mono positivo (currentColor = neutro)", BG_LIGHT, "chiari"),
                         ("inverse (bianco + punto on-dark)", BG_DARK, "scuri"),
                         ("mono negativo (currentColor = bianco)", BG_DARK, "scuri")):
        rr = [x for x in rows if x[0] == vn and x[1] in dict(bgs)]
        worst = min(rr, key=lambda x: x[4])
        L.append(f"| {vn} | {lbl} ({len(rr)}) | {worst[4]:.2f} | `{worst[1]}` | {'OK' if worst[4] >= 3 else 'NO'} |")
    L += ["", "## Icone a fondo pieno (favicon set, V7)", "", "| coppia | contrasto | esito |", "|---|---|---|"]
    for lbl, a, b in (("S bianca su fondo `#0B0F14` (apple-touch, 192, 512, maskable)", INVERSE, NEUTRAL),
                      ("punto on-dark `#2E9A86` su fondo `#0B0F14`", BRAND_ON_DARK, NEUTRAL),
                      ("favicon chiaro: S `#0B0F14` su tab bianca", NEUTRAL, "#FFFFFF"),
                      ("favicon chiaro: punto `#0B8673` su tab bianca", BRAND, "#FFFFFF"),
                      ("favicon chiaro: punto `#0B8673` su tab `#F0F2F5`", BRAND, "#F0F2F5"),
                      ("favicon scuro: S bianca su tab `#1E2430`", INVERSE, "#1E2430"),
                      ("favicon scuro: punto `#2E9A86` su tab `#1E2430`", BRAND_ON_DARK, "#1E2430"),
                      ("favicon.ico (nessun tema): S `#0B0F14` su tab scura `#1E2430`", NEUTRAL, "#1E2430"),
                      ("favicon.ico (nessun tema): punto `#0B8673` su tab scura `#1E2430`", BRAND, "#1E2430")):
        c = contrast(a, b)
        L.append(f"| {lbl} | {c:.2f} | {'OK' if c >= 3 else 'NO'} |")
    L += ["", "## Regole che ne seguono", "",
          "- **brand** e **mono positivo** solo sui 4 sfondi chiari ammessi e sui 3 del tema Fantasy (minimo 3,11 sulla "
          "surface `#E4D5BC`: ammesso, ma con poco margine); **inverse** e **mono negativo** solo sui 6 scuri ammessi.",
          "- Il punto on-dark `#2E9A86` sui chiari supera 3:1 (3,08-3,45) ma non è una variante: sul chiaro si usa "
          "sempre `#0B8673`.",
          "- **Vietato**: brand sullo scuro (il corpo neutro sparisce), inverse sul chiaro, qualunque variante a colori "
          "su `#0B8673`/`#2E9A86` (il punto sparisce: 1,00-1,3), sui colori semantici del DS (primary, danger, success, "
          "warning) e sui grigi medi. Su uno sfondo colorato non in tabella si usa il **mono** che supera 3:1 "
          "(bianco o neutro), dopo averlo misurato.",
          "- Foto e sfondi non uniformi: non misurabili con un solo valore. Solo dentro un riquadro pieno ammesso, "
          "con l'area di rispetto (misure.md).",
          "- `favicon.ico` non conosce il tema: sulle tab scure il corpo `#0B0F14` va sotto 3:1. È il fallback dei "
          "browser senza favicon SVG (caniuse 92,55% con SVG, wiki §7); i browser recenti usano `icon.svg`.", ""]
    open(os.path.join(HERE, "contrasti.md"), "w").write("\n".join(L))
    return rows


# ======================================================================================
# 9. Foglio
# ======================================================================================
def vb_of(s):
    return [float(v) for v in re.search(r'viewBox="([^"]+)"', s).group(1).split()]


def inline(name, h=None, w=None, extra=""):
    s = open(os.path.join(HERE, name)).read().strip()
    vb = vb_of(s)
    if h is not None:
        w = h * vb[2] / vb[3]
    else:
        h = w * vb[3] / vb[2]
    return s.replace("<svg ", f'<svg width="{num(w)}" height="{num(h)}" {extra}', 1)


def inner(name):
    s = open(os.path.join(HERE, name)).read()
    return re.search(r"<svg[^>]*>(.*)</svg>", s, re.S).group(1)


def clear_space(name, key, h, fg, bg):
    """Il logo con l'area di rispetto (tratteggio) e un quadretto di 1 u negli angoli."""
    s = open(os.path.join(HERE, name)).read()
    vb = vb_of(s)
    uu = U   # tutti i file sono in unità del master a 1x (il segno del lockup è 2x, il wordmark 1x): u = 40
    m = CLEAR_U[key] * uu
    W, H = vb[2] + 2 * m, vb[3] + 2 * m
    sw = W / 250
    grid = "".join(f'<rect x="{num(-m + i * uu)}" y="{num(-m)}" width="{uu}" height="{uu}" fill="none" stroke="#E11D48" stroke-width="{num(sw)}"/>'
                   for i in range(CLEAR_U[key]))
    over = (f'<rect x="{num(-m)}" y="{num(-m)}" width="{num(W)}" height="{num(H)}" fill="none" stroke="#E11D48" '
            f'stroke-width="{num(sw)}" stroke-dasharray="{num(sw * 6)} {num(sw * 4)}"/>'
            f'<rect x="0" y="0" width="{num(vb[2])}" height="{num(vb[3])}" fill="none" stroke="#2563EB" stroke-width="{num(sw)}"/>' + grid)
    w = h * W / H
    return (f'<svg width="{num(w)}" height="{h}" viewBox="{num(-m)} {num(-m)} {num(W)} {num(H)}" '
            f'style="background:{bg};color:{fg}">{inner(name)}{over}</svg>')


def write_sheet(info, lint_lines, fav_pngs, dark_ok):
    import base64
    b64 = lambda b: "data:image/png;base64," + base64.b64encode(b).decode()
    light_bgs = [("#FFFFFF", "bianco"), ("#F0F2F5", "bg.surface light")]
    dark_bgs = [("#161922", "bg.surface dark"), ("#0B0F14", "#0B0F14")]
    forms = [("V1 lockup orizzontale", "logo", 56), ("V2 lockup verticale", "logo-vertical", 120),
             ("V3 wordmark", "logo-wordmark", 40), ("V4 monogramma", "logo-mark", 96),
             ("V8 lockup di prodotto «DS»", "logo-product-ds", 56)]
    cols = [("brand", "", light_bgs[0]), ("brand", "", light_bgs[1]), ("mono +", "-mono", light_bgs[0]),
            ("mono −", "-mono", dark_bgs[0]), ("inverse", "-inverse", dark_bgs[0]), ("inverse", "-inverse", dark_bgs[1])]
    th = "".join(f'<th>{c[0]}<br><code>{c[2][0]}</code></th>' for c in cols)
    trs = []
    for lbl, base, h in forms:
        tds = []
        for v, suf, (bg, _) in cols:
            fg = NEUTRAL if lum(bg) > 0.2 else INVERSE
            tds.append(f'<td style="background:{bg};color:{fg}">{inline(base + suf + ".svg", h=h)}</td>')
        trs.append(f"<tr><th>{lbl}<br><code>{base}{{,-mono,-inverse}}.svg</code></th>{''.join(tds)}</tr>")
    # V5 small: 1:1 e ×6
    tds = []
    for v, suf, (bg, _) in cols:
        fg = NEUTRAL if lum(bg) > 0.2 else INVERSE
        cell = "".join(inline(f"logo-mark-{px}{suf}.svg", h=px) for px in (16, 24, 32))
        cell += "<br>" + "".join(inline(f"logo-mark-{px}{suf}.svg", h=px * 3, extra='shape-rendering="crispEdges" ') for px in (16, 24, 32))
        tds.append(f'<td style="background:{bg};color:{fg}">{cell}</td>')
    trs.insert(4, f"<tr><th>V5 small 16 / 24 / 32<br><small>1:1 e ×3</small></th>{''.join(tds)}</tr>")
    matrix = f'<table class="mx"><tr><th></th>{th}</tr>{"".join(trs)}</table>'

    # V7 maskable con cerchio r = 40% e maschere
    mk = inner("logo-mark-maskable.svg")
    circ = '<circle cx="512" cy="512" r="409.6" fill="none" stroke="#E11D48" stroke-width="6" stroke-dasharray="24 16"/>'
    maskable = (f'<svg width="200" height="200" viewBox="0 0 1024 1024">{mk}{circ}</svg>'
                f'<svg width="160" height="160" viewBox="0 0 1024 1024" style="border-radius:50%">{mk}</svg>'
                f'<svg width="160" height="160" viewBox="0 0 1024 1024" style="border-radius:22%">{mk}</svg>'
                f'<svg width="160" height="160" viewBox="0 0 1024 1024" style="clip-path:circle(40% at 50% 50%)">{mk}</svg>')
    m = info["maskable"]

    # favicon reali
    ic = lambda n: os.path.join("favicon", n)
    fav = f"""
<div class="row">
  <div class="tab light"><img src="{ic('icon.svg')}" width="16" height="16"> Soli — chiaro (icon.svg)</div>
  <div class="tab dark"><img src="png/_check-icon-svg-dark.png" width="16" height="16"> Soli — scuro (icon.svg con prefers-color-scheme: dark, render reale)</div>
  <div class="tab light"><img src="{ic('favicon.ico')}" width="16" height="16"> favicon.ico 16</div>
  <div class="tab dark"><img src="{ic('favicon.ico')}" width="16" height="16"> favicon.ico su tab scura (fallback, vedi T9)</div>
</div>
<div class="row">
  <figure><img src="{b64(fav_pngs[16])}" width="16" height="16"><img src="{b64(fav_pngs[32])}" width="32" height="32"><figcaption>ICO: livelli 16 e 32 a 1:1</figcaption></figure>
  <figure><img class="px" src="{b64(fav_pngs[16])}" width="128" height="128"><figcaption>livello 16 ×8</figcaption></figure>
  <figure><img class="px" src="{b64(fav_pngs[32])}" width="128" height="128"><figcaption>livello 32 ×4</figcaption></figure>
  <figure><img src="{ic('icon.svg')}" width="32" height="32"><figcaption>icon.svg a 32</figcaption></figure>
  <figure><img class="px" src="png/_check-icon-svg-dark.png" width="128" height="128" style="background:#1E2430"><figcaption>icon.svg scuro (render con preferredColorScheme dark) ×4: {'OK' if dark_ok else 'NON VERIFICATO'}</figcaption></figure>
</div>
<div class="row">
  <figure><img src="{ic('apple-touch-icon.png')}" width="180" height="180"><figcaption>apple-touch-icon.png 180 (segno alto 140)</figcaption></figure>
  <figure><img src="{ic('apple-touch-icon.png')}" width="180" height="180" style="border-radius:22.37%"><figcaption>come la ritaglia iOS</figcaption></figure>
  <figure><img src="{ic('icon-192.png')}" width="96" height="96"><figcaption>icon-192 (½)</figcaption></figure>
  <figure><img src="{ic('icon-512.png')}" width="128" height="128"><figcaption>icon-512 (¼)</figcaption></figure>
  <figure><img src="{ic('icon-maskable-512.png')}" width="128" height="128" style="border-radius:50%"><figcaption>icon-maskable-512 in cerchio</figcaption></figure>
</div>"""

    # minimi
    mins = []
    for lbl, n, key in (("lockup V1", "logo", "lockup"), ("lockup verticale V2", "logo-vertical", "vertical"),
                        ("wordmark V3", "logo-wordmark", "wordmark"), ("monogramma V4", "logo-mark", "mark"),
                        ("V8 «DS»", "logo-product-ds", "product")):
        h = MIN_PX[key]
        mins.append(f'<figure><div class="mn" style="background:#fff;color:{NEUTRAL}">{inline(n + ".svg", h=h)}</div>'
                    f'<div class="mn" style="background:#161922">{inline(n + "-inverse.svg", h=h)}</div>'
                    f'<figcaption>{lbl}: {h} px di altezza</figcaption></figure>')
    mins.append(f'<figure><div class="mn" style="background:#fff;color:{NEUTRAL}">{inline("logo-mark-16.svg", h=16)}</div>'
                f'<div class="mn" style="background:#161922">{inline("logo-mark-16-inverse.svg", h=16)}</div>'
                f'<figcaption>small V5: 16 px</figcaption></figure>')

    clear = "".join(f'<figure>{clear_space(n + ".svg", key, h, NEUTRAL, "#fff")}<figcaption>{lbl}: {CLEAR_U[key]} u</figcaption></figure>'
                    for lbl, n, key, h in (("lockup", "logo", "lockup", 150), ("wordmark", "logo-wordmark", "wordmark", 120),
                                           ("monogramma", "logo-mark", "mark", 150), ("lockup verticale", "logo-vertical", "vertical", 230)))

    # usi vietati (misurati in contrasti.md)
    bad = [("brand su scuro", inline("logo.svg", h=40), "#161922", NEUTRAL),
           ("inverse su chiaro", inline("logo-inverse.svg", h=40), "#FFFFFF", NEUTRAL),
           ("brand su Verderame", inline("logo.svg", h=40), BRAND, NEUTRAL),
           ("brand su primary", inline("logo.svg", h=40), "#2563EB", NEUTRAL),
           ("deformato", inline("logo.svg", h=40).replace("<svg ", '<svg preserveAspectRatio="none" style="width:200px;height:40px" ', 1), "#FFFFFF", NEUTRAL)]
    # due accenti: colora anche il punto della i (sotto-tracciato finale del corpo) solo nel foglio
    bad_html = "".join(f'<figure><div class="mn bad" style="background:{bg};color:{fg}">{s}</div><figcaption>✕ {l}</figcaption></figure>'
                       for l, s, bg, fg in bad)
    lvb, lbody, ldot = split("lockup.svg")   # nel master il punto della i è l'ultimo sotto-tracciato del corpo
    two = (f'<svg width="{num(40 * lvb[2] / lvb[3])}" height="40" viewBox="0 0 {num(lvb[2])} {num(lvb[3])}">'
           f'<path fill="currentColor" d="{to_d(lbody[:-1])}"/>'
           f'<path fill="{BRAND}" d="{to_d(lbody[-1:] + ldot)}"/></svg>')
    bad_html += f'<figure><div class="mn bad" style="background:#fff;color:{NEUTRAL}">{two}</div><figcaption>✕ due accenti (punto della i colorato)</figcaption></figure>'

    pi = info.get("product", {})
    css = """
body{margin:0;padding:24px;background:#E5E7EB;font:13px/1.4 system-ui,-apple-system,sans-serif;color:#111827;width:1752px}
h1{margin:0 0 4px;font-size:22px} h2{margin:26px 0 8px;font-size:17px} code{font-size:11px}
section{background:#F9FAFB;border:1px solid #D1D5DB;border-radius:8px;padding:6px 16px 16px;margin-bottom:16px}
table.mx{border-collapse:separate;border-spacing:6px} .mx th{font-weight:600;text-align:left;vertical-align:middle;font-size:12px}
.mx td{border-radius:6px;border:1px solid #D1D5DB;padding:16px;text-align:center;vertical-align:middle;min-width:200px}
.mx td svg{display:inline-block;vertical-align:middle;margin:0 4px}
.row{display:flex;flex-wrap:wrap;gap:20px;align-items:flex-end;margin:10px 0}
figure{margin:0;display:flex;flex-direction:column;gap:6px;align-items:flex-start} figcaption{font-size:12px;color:#374151}
.px{image-rendering:pixelated}
.tab{display:flex;align-items:center;gap:8px;padding:8px 14px;border-radius:8px 8px 0 0;font-size:13px;min-width:300px}
.tab.light{background:#FFFFFF;color:#111827;border:1px solid #D1D5DB} .tab.dark{background:#1E2430;color:#F9FAFB}
.mn{padding:12px;border:1px solid #D1D5DB;border-radius:6px;color:#fff} .mn svg{display:block}
.bad{outline:2px solid #DC2626}
pre{font-size:11px;background:#fff;padding:8px;border:1px solid #D1D5DB;overflow:hidden}
.k{display:inline-block;width:14px;height:14px;border-radius:3px;vertical-align:-2px;margin:0 4px 0 10px;border:1px solid #9CA3AF}
"""
    html_ = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Soli sistema</title><style>{css}</style></head><body>
<h1>«Soli» — sistema congelato (F5): B V3 «Spina», Verderame</h1>
<div>Generato da <code>consegna/_build.py</code> dai master <code>master/B-d1-04/rifinito/</code>. Token:
<span class="k" style="background:{BRAND}"></span><code>--soli-brand {BRAND}</code>
<span class="k" style="background:{BRAND_ON_DARK}"></span><code>--soli-brand-on-dark {BRAND_ON_DARK}</code>
<span class="k" style="background:{NEUTRAL}"></span><code>neutral {NEUTRAL}</code>
<span class="k" style="background:{INVERSE}"></span><code>inverse {INVERSE}</code>.
Solo il punto della Ṡ è colorato; nel lockup il punto della i resta neutro; nel wordmark da solo il punto della i porta l'accento.
u = 40 unità di disegno (1/24 della tela del master).</div>
<section><h2>1. Matrice V1-V8 × brand / mono / inverse (V6 = colonne mono)</h2>{matrix}</section>
<section><h2>2. V7 maskable — cerchio di raggio 40% (tratteggio), maschere cerchio, squircle e zona sicura</h2>
<div class="row">{maskable}</div><div>Distanza massima dell'inchiostro dal centro: {m['rmax']:.0f} / 1024 = {m['rmax'] / 1024:.1%} del lato (limite 40%).</div></section>
<section><h2>3. Favicon set reale (file in <code>favicon/</code>, a 1:1 dove non indicato)</h2>{fav}</section>
<section><h2>4. Dimensioni minime (altezza in px CSS), chiaro e scuro</h2><div class="row">{''.join(mins)}</div></section>
<section><h2>5. Area di rispetto (tratteggio rosso; quadretti = 1 u; blu = viewBox del file)</h2><div class="row">{clear}</div></section>
<section><h2>6. Usi vietati (misure in contrasti.md)</h2><div class="row">{bad_html}</div></section>
<section><h2>7. Lint dei file finali</h2><pre>{html.escape(chr(10).join(lint_lines))}</pre>
<div>V8: «DS» in {pi.get('version', '?')} wght {DS_WGHT} opsz {DS_OPSZ}, maiuscole alte quanto la x del wordmark (420 = 10,5 u), luce 5 u dal punto della i.</div></section>
</body></html>"""
    open(os.path.join(HERE, "sheet.html"), "w").write(html_)


# ======================================================================================
# 10. Main
# ======================================================================================
def main():
    os.makedirs(PNG_DIR, exist_ok=True); os.makedirs(FAV_DIR, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="soli-consegna-")
    raw = os.path.join(tmp, "raw"); os.makedirs(raw)
    info = build_raw(raw)
    tool = svgo(raw)
    names = [n for n in os.listdir(raw)]
    lint_lines, ok = lint(names)
    lint_lines.insert(0, f"Ottimizzazione: {tool}. Controlli: S1 viewBox senza width/height, S2 monogramma quadrato, "
                         "S4 mono = 1 path currentColor, S8 niente <text>, niente stroke/mask/clipPath/transform/g.")

    # ---------------- PNG dei SVG principali
    png_specs = []
    for base in ("logo", "logo-vertical", "logo-wordmark", "logo-product-ds"):
        for suf in ("", "-inverse", "-mono"):
            png_specs.append((f"{base}{suf}", 2048, None))
    for suf in ("", "-inverse", "-mono"):
        png_specs.append((f"logo-mark{suf}", 1024, 1024))
    png_specs.append(("logo-mark-maskable", 1024, 1024))
    for base, w, h in png_specs:
        p = os.path.join(HERE, base + ".svg")
        if not os.path.exists(p):
            continue
        s = open(p).read(); vb = vb_of(s)
        h = h or round(w * vb[3] / vb[2])
        render_svg(s, os.path.join(PNG_DIR, base + ".png"), w, h, tmp=tmp)

    # ---------------- favicon set
    def fav_svg(name, colors):
        vb, body, dot = split(name)
        return svg(vb, [(colors[0], to_d(body)), (colors[1], to_d(dot))])
    fav_pngs = {}
    for px in (16, 32):
        out = os.path.join(tmp, f"fav{px}.png")
        render_svg(fav_svg(f"mark-small-{px}.svg", (NEUTRAL, BRAND)), out, px, px, tmp=tmp)
        fav_pngs[px] = open(out, "rb").read()
    ico([(16, fav_pngs[16]), (32, fav_pngs[32])], os.path.join(FAV_DIR, "favicon.ico"))

    vb, body, dot = split("mark-small-16.svg")
    icon_svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><style>'
                f'.b{{fill:{NEUTRAL}}}.d{{fill:{BRAND}}}@media (prefers-color-scheme:dark){{.b{{fill:{INVERSE}}}.d{{fill:{BRAND_ON_DARK}}}}}'
                f'</style><path class="b" d="{to_d(body)}"/><path class="d" d="{to_d(dot)}"/></svg>\n')
    open(os.path.join(FAV_DIR, "icon.svg"), "w").write(icon_svg)
    # verifica reale del tema scuro dell'icon.svg (immagine, non inline)
    hp = os.path.join(tmp, "ic.html")
    open(hp, "w").write(page(f'<img src="file://{os.path.join(FAV_DIR, "icon.svg")}" width="32" height="32">', 32, 32,
                             extra_css="img{display:block}"))
    chrome(hp, os.path.join(PNG_DIR, "_check-icon-svg-dark.png"), 32, 32, extra=("--blink-settings=preferredColorScheme=0",))
    chrome(hp, os.path.join(tmp, "light-check.png"), 32, 32)
    dk = [c for c, _ in color_census(os.path.join(PNG_DIR, "_check-icon-svg-dark.png"))[2]]
    lt = [c for c, _ in color_census(os.path.join(tmp, "light-check.png"))[2]]
    dark_ok = INVERSE in dk and BRAND_ON_DARK in dk
    light_ok = NEUTRAL in lt and BRAND in lt

    # apple-touch 180 (segno alto 140, fondo pieno), 192, 512; maskable 512 dal file V7
    b2, d2, f2, sq2, ai = icon_art(180, ink_h=140)
    apple = svg([0, 0, 180, 180], [(NEUTRAL, sq2), (INVERSE, to_d(b2, f2)), (BRAND_ON_DARK, to_d(d2, f2))])
    for n, px in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
        render_svg(apple, os.path.join(FAV_DIR, n), px, px, tmp=tmp)
    mask = open(os.path.join(HERE, "logo-mark-maskable.svg")).read()
    render_svg(mask, os.path.join(FAV_DIR, "icon-maskable-512.png"), 512, 512, tmp=tmp)
    manifest = {
        "name": "SoliDS", "short_name": "SoliDS",
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
            {"src": "icon.svg", "sizes": "any", "type": "image/svg+xml"}],
        "theme_color": BRAND, "background_color": NEUTRAL, "display": "standalone"}
    open(os.path.join(FAV_DIR, "site.webmanifest"), "w").write(json.dumps(manifest, indent=2) + "\n")

    # ---------------- controlli sui raster
    checks = []
    for n, exp in (("png/logo-mark.png", [NEUTRAL, BRAND]), ("png/logo-mark-inverse.png", [INVERSE, BRAND_ON_DARK]),
                   ("png/logo.png", [NEUTRAL, BRAND]), ("favicon/icon-maskable-512.png", [NEUTRAL, INVERSE, BRAND_ON_DARK]),
                   ("favicon/apple-touch-icon.png", [NEUTRAL, INVERSE, BRAND_ON_DARK])):
        w, h, top = color_census(os.path.join(HERE, n))
        got = [c for c, _ in top]
        checks.append("%-34s %dx%d  colori pieni piu' frequenti %s  %s" % (n, w, h, got, "OK" if all(e in got for e in exp) else "VERIFICARE"))
    for px, b in fav_pngs.items():
        p = os.path.join(tmp, f"fav{px}.png")
        w, h, top = color_census(p)
        checks.append("favicon.ico livello %-14d %dx%d  %s" % (px, w, h, [c for c, _ in top]))
    checks.append("icon.svg tema chiaro (render <img>): %s" % ("OK" if light_ok else "VERIFICARE " + str(lt)))
    checks.append("icon.svg tema scuro (blink preferredColorScheme=0): %s" % ("OK" if dark_ok else "VERIFICARE " + str(dk)))
    checks.append("maskable: distanza max dal centro %.1f / 1024 = %.1f%% (limite 40%%)" % (info["maskable"]["rmax"], info["maskable"]["rmax"] / 10.24))
    checks.append("apple-touch: segno %.1f x %.1f px in 180, bbox %s" % (ai["ink"][2] - ai["ink"][0], ai["ink"][3] - ai["ink"][1],
                                                                         tuple(round(v, 1) for v in ai["ink"])))
    if "product" in info:
        checks.append("V8: Inter %s, cap %d unita' font, scala %.4f, viewBox %s" % (info["product"]["version"], info["product"]["cap"],
                                                                                   info["product"]["s"], info["product"]["vb"]))
    checks.append("monogramma: viewBox 0 0 %d %d (traslazione %s dal master 960), inchiostro %s" % (
        info["mark"]["side"], info["mark"]["side"], info["mark"]["shift"], info["mark"]["ink"]))

    rows = write_contrasts()
    bad_t9 = [r for r in rows if r[4] < 3 and r[1] in dict(BG_LIGHT + BG_DARK)
              and (("brand" in r[0] or "positivo" in r[0]) == (r[1] in dict(BG_LIGHT)))]
    checks.append("T9 sugli sfondi d'uso: %s" % ("OK, nessuna coppia < 3:1" if not bad_t9 else "FALLITO %s" % bad_t9))
    with open(os.path.join(HERE, "lint.txt"), "w") as f:
        f.write("\n".join(lint_lines + ["", "Raster e favicon:"] + checks) + "\n")

    write_sheet(info, lint_lines, fav_pngs, dark_ok)
    hp = os.path.join(HERE, "sheet.html")
    # altezza della pagina letta dal DOM (--dump-dom), poi screenshot 1800 x H
    hp2 = os.path.join(tmp, "h.html")
    open(hp2, "w").write(open(hp).read().replace("</body>", "<script>document.title=document.documentElement.scrollHeight</script></body>"))
    r = subprocess.run([CHROME, "--headless", "--disable-gpu", "--window-size=1800,1000", "--dump-dom", "file://" + hp2],
                       capture_output=True, text=True)
    H = int(re.search(r"<title>(\d+)</title>", r.stdout).group(1))
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size=1800,{H}", "--screenshot=" + os.path.join(HERE, "sheet.png"), "file://" + hp],
                   capture_output=True)
    print("\n".join(lint_lines + [""] + checks + ["", "sheet.png 1800 x %d" % H, "OK" if ok else "LINT CON ERRORI"]))
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
