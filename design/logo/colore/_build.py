"""F5 — colore del marchio «Soli» (master B V3 «Spina»): tre proposte + oro attuale come confronto.

Legge i master in ../master/B-d1-04/rifinito/ (sola lettura, non li modifica) e scrive in questa cartella:
- contrasti.txt          T9: contrasto WCAG 2.x (luminanza relativa, formula sRGB) su ogni sfondo, + distanze OKLab
                         dai colori semantici del DS
- svg/                   SVG di prova: modo (a) segno tutto nel colore, modo (b) segno neutro + solo il punto nel
                         colore (il punto è un <path> separato)
- sheet.html             foglio di confronto; poi lo screenshot sheet.png con:
    chrome-headless-shell --headless --disable-gpu --hide-scrollbars --window-size=1600,4420 \
        --screenshot=sheet.png file://<questa cartella>/sheet.html

Uso:  <venv>/bin/python -I _build.py
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(os.path.dirname(HERE), "master", "B-d1-04", "rifinito")
SVG_OUT = os.path.join(HERE, "svg")

# --------------------------------------------------------------------------------------
# 1. Colori
# --------------------------------------------------------------------------------------
COLORS = [
    # id, nome, hex brand, hex on-dark (facoltativo, None = un solo valore)
    ("verderame", "Verderame", "#0B8673"),
    ("cocciniglia", "Cocciniglia", "#CA3C8C"),
    ("vermiglio", "Vermiglio", "#D8432A"),
    ("oro", "Oro attuale (confronto)", "#A77B00"),
]
# Variante facoltativa per sfondo scuro: stessa tinta e croma OKLCh, luminanza alzata fino a >= 4.5:1 sul
# peggiore sfondo scuro (#1E2430). Non serve per T9 (il valore unico passa), serve al punto a 16 px.
ON_DARK = {"verderame": "#2E9A86", "cocciniglia": "#E455A2", "vermiglio": "#EE583E"}
NEUTRAL_DARK = "#0B0F14"   # «nero» del segno neutro su sfondo chiaro
NEUTRAL_LIGHT = "#FFFFFF"  # inverse su sfondo scuro

# Sfondi ammessi (valori letti da src/tokens/themes/light.json e dark.json, semantic.json = light)
BACKGROUNDS = [
    ("#FFFFFF", "bianco", "light"),
    ("#F6F9FF", "surface (M3 light)", "light"),
    ("#F0F2F5", "bg.surface light", "light"),
    ("#111317", "surface (M3 dark)", "dark"),
    ("#0C0E12", "bg.canvas dark", "dark"),
    ("#161922", "bg.surface dark", "dark"),
    ("#1E2430", "bg.elevated dark", "dark"),
    ("#0B0F14", "#0b0f14", "dark"),
    ("#000000", "nero", "dark"),
]

# Colori semantici del DS per la collisione (themes/light.json, dark.json)
DS_REFS = [
    ("primary M3 light", "#1C55D0"),
    ("primary light", "#2563EB"),
    ("primary dark", "#60A5FA"),
    ("tertiary M3", "#6650A4"),
    ("danger", "#DC2626"),
    ("error M3", "#BD1017"),
    ("success", "#16A34A"),
    ("warning", "#D97706"),
]


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def lum(h):
    r, g, b = (_lin(x) for x in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def oklab(h):
    r, g, b = (_lin(x) for x in _rgb(h))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (x ** (1 / 3) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklch(h):
    L, a, b = oklab(h)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def de_ok(a, b):
    return math.dist(oklab(a), oklab(b))


def write_contrasts():
    out = ["T9 — contrasto WCAG 2.x (luminanza relativa sRGB), regola interna >= 3:1 su ogni sfondo ammesso.",
           "Calcolato da _build.py, non a memoria.", ""]
    head = "colore".ljust(26) + "hex      L_rel  " + " ".join(b[1][:14].rjust(14) for b in BACKGROUNDS) + "    min  esito"
    out.append(head)
    rows = {}
    for cid, name, hx in COLORS:
        vals = [contrast(hx, b[0]) for b in BACKGROUNDS]
        rows[cid] = vals
        out.append(name[:25].ljust(26) + hx + "  %.3f  " % lum(hx) + " ".join(("%.2f" % v).rjust(14) for v in vals)
                   + "   %.2f  %s" % (min(vals), "OK" if min(vals) >= 3 else "NO"))
    for cid, hx in ON_DARK.items():
        vals = [contrast(hx, b[0]) for b in BACKGROUNDS]
        rows[cid + "-on-dark"] = vals
        dk = [v for v, b in zip(vals, BACKGROUNDS) if b[2] == "dark"]
        out.append(("%s on-dark" % cid)[:25].ljust(26) + hx + "  %.3f  " % lum(hx)
                   + " ".join(("%.2f" % v).rjust(14) for v in vals) + "   %.2f  %s (min sui soli scuri)" % (min(dk), "OK" if min(dk) >= 3 else "NO"))
    out.append("")
    out.append("Segno neutro (modo b) e contenitori:")
    for lbl, a, b in [("nero #0B0F14 su bianco", NEUTRAL_DARK, "#FFFFFF"),
                      ("nero #0B0F14 su bg.surface light", NEUTRAL_DARK, "#F0F2F5"),
                      ("bianco su bg.surface dark", NEUTRAL_LIGHT, "#161922"),
                      ("bianco su bg.elevated dark", NEUTRAL_LIGHT, "#1E2430")]:
        out.append("  %-40s %.2f" % (lbl, contrast(a, b)))
    for cid, name, hx in COLORS:
        out.append("  %-40s %.2f" % ("bianco su %s (app icon/avatar a)" % hx, contrast("#FFFFFF", hx)))
        out.append("  %-40s %.2f" % ("%s su #0B0F14 (punto, app icon b)" % hx, contrast(hx, "#0B0F14")))
    out.append("")
    out.append("OKLCh e distanza OKLab (deltaE_ok) dai colori del DS. < 0.10 = stessa famiglia percepita.")
    out.append("colore".ljust(26) + "OKLCh             " + " ".join(r[0][:16].rjust(16) for r in DS_REFS))
    for cid, name, hx in COLORS:
        L, C, H = oklch(hx)
        out.append(name[:25].ljust(26) + ("%.3f %.3f %3.0f°" % (L, C, H)).ljust(18)
                   + " ".join(("%.3f" % de_ok(hx, r[1])).rjust(16) for r in DS_REFS))
    out.append("")
    out.append("Riferimento: colori DS")
    for n, h in DS_REFS:
        L, C, H = oklch(h)
        out.append("  %-18s %s  OKLCh %.3f %.3f %3.0f°" % (n, h, L, C, H))
    with open(os.path.join(HERE, "contrasti.txt"), "w") as f:
        f.write("\n".join(out) + "\n")
    return rows


# --------------------------------------------------------------------------------------
# 2. Geometria: subpath del corpo e del punto, dai master
# --------------------------------------------------------------------------------------
def read_d(name):
    s = open(os.path.join(MASTER, name)).read()
    vb = re.search(r'viewBox="([^"]+)"', s).group(1)
    d = re.search(r' d="([^"]+)"', s).group(1)
    return vb, ["M" + p for p in d.split("M") if p]


# punto d'inizio del sotto-tracciato del punto (accento) in ciascun master
DOT_START = {
    "mark.svg": ["M548 141"],
    "wordmark.svg": ["M1315 68"],
    "lockup.svg": ["M604 136"],           # solo il punto del segno: un solo accento nel lockup
    "lockup-verticale.svg": ["M766 109"],
    "mark-small-16.svg": ["M10 3"],
    "mark-small-24.svg": ["M14 3"],
    "mark-small-32.svg": ["M18 5"],
}


def split(name):
    vb, subs = read_d(name)
    dots = [p for p in subs if any(p.startswith(k + "C") for k in DOT_START[name])]
    assert len(dots) == len(DOT_START[name]), (name, len(dots))
    body = [p for p in subs if p not in dots]
    return vb, "".join(body), "".join(dots)


GEOM = {n: split(n) for n in DOT_START}
# app icon: subpath 0 = quadrato, 1 = S, 2 = punto (nel master sono fori nel quadrato)
_vb, _subs = read_d("appicon-1024.svg")
APP_S, APP_DOT = _subs[1], _subs[2]


def svg_mark(name, body_fill, dot_fill, size_attr=""):
    vb, body, dot = GEOM[name]
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s"%s><path fill="%s" d="%s"/>'
            '<path fill="%s" d="%s"/></svg>' % (vb, size_attr, body_fill, body, dot_fill, dot))


def svg_appicon(bg, s_fill, dot_fill, shape="rect", size_attr=""):
    if shape == "rect":
        field = '<rect width="1024" height="1024" rx="230" fill="%s"/>' % bg
    else:
        field = '<circle cx="512" cy="512" r="512" fill="%s"/>' % bg
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"%s>%s<path fill="%s" d="%s"/>'
            '<path fill="%s" d="%s"/></svg>' % (size_attr, field, s_fill, APP_S, dot_fill, APP_DOT))


def neutral_for(bg):
    return NEUTRAL_DARK if lum(bg) > 0.2 else NEUTRAL_LIGHT


def write_test_svgs():
    os.makedirs(SVG_OUT, exist_ok=True)
    note = "<!-- Prova F5, non master. Corpo e punto in due path. Generato da colore/_build.py. -->"
    for cid, name, hx in COLORS:
        for n in DOT_START:
            base = n.replace(".svg", "")
            # (a) tutto nel colore
            a = svg_mark(n, hx, hx).replace("><path", ">" + note + "<path", 1)
            # (b) corpo currentColor (neutro), punto nel colore
            b = svg_mark(n, "currentColor", hx).replace("><path", ">" + note + "<path", 1)
            open(os.path.join(SVG_OUT, "%s-%s-a.svg" % (cid, base)), "w").write(a + "\n")
            open(os.path.join(SVG_OUT, "%s-%s-b.svg" % (cid, base)), "w").write(b + "\n")
        if cid in ON_DARK:
            for n in DOT_START:
                b = svg_mark(n, "currentColor", ON_DARK[cid]).replace("><path", ">" + note + "<path", 1)
                open(os.path.join(SVG_OUT, "%s-%s-b-on-dark.svg" % (cid, n.replace(".svg", ""))), "w").write(b + "\n")
            open(os.path.join(SVG_OUT, "%s-appicon-b-on-dark.svg" % cid), "w").write(
                svg_appicon("#FFFFFF", NEUTRAL_DARK, ON_DARK[cid]) + "\n")
        open(os.path.join(SVG_OUT, "%s-appicon-a.svg" % cid), "w").write(svg_appicon(hx, "#FFFFFF", "#FFFFFF") + "\n")
        open(os.path.join(SVG_OUT, "%s-appicon-b.svg" % cid), "w").write(svg_appicon(NEUTRAL_DARK, "#FFFFFF", hx) + "\n")


# --------------------------------------------------------------------------------------
# 3. Foglio
# --------------------------------------------------------------------------------------
SHEET_BGS = [("#FFFFFF", "bianco"), ("#F0F2F5", "bg.surface light"), ("#161922", "bg.surface dark"),
             ("#000000", "nero")]


def tile(hx, mode, bg, hx_dark=None):
    neu = neutral_for(bg)
    if mode == "p":
        if neu == NEUTRAL_LIGHT:
            hx = hx_dark
        mode = "b"
    if mode == "a":
        bf, df = hx, hx
        app = svg_appicon(hx, "#FFFFFF", "#FFFFFF", "rect", ' width="72" height="72"')
        av = svg_appicon(hx, "#FFFFFF", "#FFFFFF", "circle", ' width="72" height="72"')
    else:
        bf, df = neu, hx
        app = svg_appicon(NEUTRAL_DARK if neu == NEUTRAL_DARK else "#FFFFFF",
                          "#FFFFFF" if neu == NEUTRAL_DARK else NEUTRAL_DARK, hx, "rect", ' width="72" height="72"')
        av = svg_appicon(NEUTRAL_DARK if neu == NEUTRAL_DARK else "#FFFFFF",
                         "#FFFFFF" if neu == NEUTRAL_DARK else NEUTRAL_DARK, hx, "circle", ' width="72" height="72"')
    c = contrast(hx, bg)
    lab = "%.2f:1" % c + ("" if c >= 3 else " NO")
    return f"""<div class="tile" style="background:{bg};color:{neu}">
  <div class="cr">{lab}</div>
  <div class="row">{svg_mark("lockup.svg", bf, df, ' height="48"')}</div>
  <div class="row">{svg_mark("wordmark.svg", bf, df, ' height="28"')}</div>
  <div class="row small">{svg_mark("mark-small-16.svg", bf, df, ' width="16" height="16"')}
    {svg_mark("mark-small-32.svg", bf, df, ' width="32" height="32"')}
    {svg_mark("mark.svg", bf, df, ' width="96" height="96"')}
    {app}{av}</div>
</div>"""


def collision_row(hx, name):
    cells = []
    for bg, pri, txt, link in [("#FFFFFF", "#2563EB", "#111827", "#2563EB"),
                               ("#161922", "#60A5FA", "#F9FAFB", "#60A5FA")]:
        neu = neutral_for(bg)
        on_pri = "#FFFFFF" if bg == "#FFFFFF" else "#0C0E12"
        cells.append(f"""<div class="coll" style="background:{bg};color:{txt}">
  {svg_mark("lockup.svg", neu, hx, ' height="36"')}
  {svg_mark("lockup.svg", hx, hx, ' height="36"')}
  <span class="btn" style="background:{pri};color:{on_pri}">Primary</span>
  <span style="color:{link};text-decoration:underline">link</span>
  <span class="avwrap">{svg_appicon(NEUTRAL_DARK if neu == NEUTRAL_DARK else '#FFFFFF', '#FFFFFF' if neu == NEUTRAL_DARK else NEUTRAL_DARK, hx, 'circle', ' width="40" height="40"')}<i class="badge"></i></span>
  <span class="chip" style="color:#DC2626;border-color:#DC2626">danger</span>
  <span class="chip" style="color:#16A34A;border-color:#16A34A">success</span>
  <span class="chip" style="color:{'#6650A4' if bg == '#FFFFFF' else '#CABEFF'};border-color:currentColor">tertiary</span>
</div>""")
    return f'<div class="collrow"><div class="lbl">{name} vicino ai colori del DS</div>{"".join(cells)}</div>'


def write_sheet(rows):
    # tabella contrasti
    th = "".join(f"<th>{b[1]}<br><code>{b[0]}</code></th>" for b in BACKGROUNDS)
    trs = []
    for cid, name, hx in COLORS + [(k + "-on-dark", k + " on-dark (solo scuri)", v) for k, v in ON_DARK.items()]:
        tds = "".join(f'<td class="{"ok" if v >= 3 else "no"}">{v:.2f}</td>' for v in rows[cid])
        trs.append(f'<tr><td><span class="sw" style="background:{hx}"></span>{name}<br><code>{hx}</code></td>{tds}'
                   f'<td><b>{min(rows[cid]):.2f}</b></td></tr>')
    table = f'<table><tr><th>colore</th>{th}<th>min</th></tr>{"".join(trs)}</table>'

    blocks = []
    for cid, name, hx in COLORS:
        L, C, H = oklch(hx)
        hdr = f'<h2><span class="sw big" style="background:{hx}"></span>{name} <code>{hx}</code> <small>OKLCh {L:.3f} {C:.3f} {H:.0f}°</small></h2>'
        parts = [hdr]
        modes = [("a", "(a) tutto il segno nel colore"), ("b", "(b) segno neutro, solo il punto nel colore")]
        if cid in ON_DARK:
            modes.append(("p", f"(b) coppia: <code>{hx}</code> sul chiaro, on-dark <code>{ON_DARK[cid]}</code> sullo scuro"))
        for mode, lbl in modes:
            heads = "".join(f'<div class="bgl">{n} <code>{b}</code></div>' for b, n in SHEET_BGS)
            tiles = "".join(tile(hx, mode, b, ON_DARK.get(cid)) for b, _ in SHEET_BGS)
            parts.append(f'<div class="mode"><div class="ml">{lbl}</div><div class="grid">{heads}{tiles}</div></div>')
        parts.append(collision_row(hx, name))
        blocks.append(f'<section>{"".join(parts)}</section>')

    html = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Soli colore F5</title>
<style>
body{{margin:0;padding:24px;background:#E5E7EB;font:14px/1.4 system-ui,-apple-system,sans-serif;color:#111827;width:1552px}}
h1{{margin:0 0 4px;font-size:22px}} h2{{margin:28px 0 8px;font-size:18px;display:flex;align-items:center;gap:10px}}
h2 small{{font-weight:400;color:#4B5563}} code{{font-size:12px}}
table{{border-collapse:collapse;background:#fff;margin:12px 0;font-size:12px}} td,th{{border:1px solid #D1D5DB;padding:4px 6px;text-align:center}}
td:first-child{{text-align:left}} td.no{{background:#FECACA}} td.ok{{background:#fff}}
.sw{{display:inline-block;width:14px;height:14px;border-radius:3px;margin-right:6px;vertical-align:-2px}} .sw.big{{width:22px;height:22px;margin:0}}
section{{background:#F9FAFB;border:1px solid #D1D5DB;border-radius:8px;padding:4px 16px 16px;margin-bottom:20px}}
.ml{{font-weight:600;margin:10px 0 4px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:0 8px}} .bgl{{font-size:12px;color:#4B5563;padding:2px 0}}
.tile{{position:relative;padding:14px;border-radius:6px;border:1px solid #D1D5DB;display:flex;flex-direction:column;gap:12px}}
.tile .cr{{position:absolute;right:8px;top:6px;font-size:11px;opacity:.7}}
.row{{display:flex;align-items:center;gap:14px}} .row.small{{align-items:center}}
.collrow{{margin-top:10px}} .lbl{{font-weight:600;margin-bottom:4px}}
.coll{{display:inline-flex;align-items:center;gap:16px;padding:12px 16px;border-radius:6px;border:1px solid #D1D5DB;margin-right:8px;width:732px;box-sizing:border-box}}
.btn{{padding:6px 12px;border-radius:6px;font-weight:600}} .chip{{border:1px solid;border-radius:999px;padding:1px 8px;font-size:12px}}
.avwrap{{position:relative;display:inline-block;width:40px;height:40px}}
.badge{{position:absolute;right:-2px;top:-2px;width:10px;height:10px;border-radius:50%;background:#DC2626;border:2px solid #fff}}
</style></head><body>
<h1>«Soli» — F5 colore: tre proposte + oro attuale</h1>
<div>Master B V3 «Spina» (non modificato). Monogramma a 16 / 32 / 96 px, app icon 72 px, avatar 72 px. Neutro: <code>{NEUTRAL_DARK}</code> su chiaro, <code>#FFFFFF</code> su scuro. In (b) app icon e avatar: fondo neutro, S neutra opposta, punto nel colore. Nel lockup (b) solo il punto del segno è colorato: il punto della i resta neutro (un solo accento).
Nella riga di collisione l'avatar porta un badge rosso di notifica <code>#DC2626</code> per confronto.</div>
<h2>T9 — contrasto con ogni sfondo ammesso (≥ 3:1)</h2>{table}
{"".join(blocks)}
</body></html>"""
    with open(os.path.join(HERE, "sheet.html"), "w") as f:
        f.write(html)


if __name__ == "__main__":
    rows = write_contrasts()
    write_test_svgs()
    write_sheet(rows)
    print(open(os.path.join(HERE, "contrasti.txt")).read())
