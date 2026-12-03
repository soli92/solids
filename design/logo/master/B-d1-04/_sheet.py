"""Compone sheet.html per la base di costruzione del master B (D1-04). Chiamato da _build.py.

SVG inline (currentColor segue il fondo). Griglie e quote in grigio: sono strumenti di lavoro, non parte del segno.
Le small ingrandite ×8 sono mostrate due volte: vettoriale con griglia dei pixel, e rasterizzata al 100% poi
ingrandita senza interpolazione (canvas), che è quello che vede il browser.
"""
import os
import re

import _build as b

HERE = b.HERE


def svg(name, style=""):
    s = open(os.path.join(HERE, name)).read()
    s = re.sub(r"<!--.*?-->\n?", "", s)
    return s.replace("<svg ", f'<svg style="{style}" ', 1)


def d_of(name):
    return re.search(r' d="([^"]+)"', open(os.path.join(HERE, name)).read()).group(1)


GRID = "#9a9a9a"
GRID2 = "#d4d4d4"
TXT = "#555"


# --------------------------------------------------------------------------------------
# Griglia di costruzione del wordmark (coordinate dell'SVG: x da 0, y = top - y_su)
# --------------------------------------------------------------------------------------
def wordmark_grid():
    wm, W = b.wordmark_contours()
    x0, y0, x1, y1 = b.bbox(wm)
    top = round(y1)
    pad_l, pad_r, pad_t, pad_b = 80, 520, 120, 260
    lab_l = 300                      # spazio a sinistra per le etichette di overshoot
    vb = f"{-pad_l - lab_l} {-pad_t} {W + pad_l + lab_l + pad_r} {top - round(y0) + pad_t + pad_b}"
    g = []
    # griglia in u
    for i in range(-2, int((W + 400) / b.U) + 1):
        x = i * b.U
        g.append(f'<line x1="{x}" y1="{-pad_t}" x2="{x}" y2="{top + 200}" stroke="{GRID2}" stroke-width="1.5"/>')
    for j in range(-4, 24):
        y = top - j * b.U
        g.append(f'<line x1="{-pad_l}" y1="{y}" x2="{W + 360}" y2="{y}" stroke="{GRID2}" stroke-width="1.5"/>')
    # linee chiave
    keys = [(0, "base 0"), (b.H, "maiuscole 14 u"), (-b.OV, "overshoot −0.25 u"), (b.H + b.OV, "overshoot +0.25 u"),
            (b.H + b.G, "luce 2 u → punto 16 u"), (b.H + b.G + b.D, "punto 20 u")]
    for yy, lab in keys:
        y = top - yy
        left = "overshoot" in lab   # le linee di overshoot sono a 10 unità dalle altre: etichetta a sinistra
        g.append(f'<line x1="{-pad_l}" y1="{y}" x2="{W + 80}" y2="{y}" stroke="{GRID}" stroke-width="3"/>')
        if left:
            dy = -10 if "+" in lab else 34
            g.append(f'<text x="{-pad_l - 10}" y="{y + dy}" font-size="30" text-anchor="end" fill="{TXT}">{lab}</text>')
        else:
            g.append(f'<text x="{W + 100}" y="{y + 12}" font-size="34" fill="{TXT}">{lab}</text>')
    # quote orizzontali: lettere e spazi
    xs = []
    x = 0
    letters = [("S", b.S_MASTER["w"]), ("O", 2 * b.O_RX), ("L", b.L_W), ("I", b.V)]
    sp = [b.SP[("S", "O")], b.SP[("O", "L")], b.SP[("L", "I")]]
    for i, (ch, w) in enumerate(letters):
        xs.append((x, x + w, ch))
        x += w + (sp[i] if i < 3 else 0)
    yq = top + 70
    for a, c, ch in xs:
        g.append(f'<line x1="{a}" y1="{yq}" x2="{c}" y2="{yq}" stroke="{GRID}" stroke-width="3"/>')
        g.append(f'<text x="{(a + c) / 2}" y="{yq + 44}" font-size="32" text-anchor="middle" fill="{TXT}">'
                 f'{ch} {(c - a) / b.U:g} u</text>')
    for i in range(3):
        a, c = xs[i][1], xs[i + 1][0]
        g.append(f'<rect x="{a}" y="{top - b.H}" width="{c - a}" height="{b.H}" fill="#000" fill-opacity="0.07"/>')
        g.append(f'<text x="{(a + c) / 2}" y="{yq + 120}" font-size="30" text-anchor="middle" fill="{TXT}">'
                 f'{(c - a) / b.U:g} u</text>')
    # misure del punto e dell'asta
    ix = xs[3][0]
    g.append(f'<text x="{ix + b.V + 110}" y="{top - b.DOT_CY + 12}" font-size="32" fill="{TXT}">'
             f'punto ⌀ 4 u (+0.1 u per lato)</text>')
    g.append(f'<text x="{ix + b.V + 110}" y="{top - b.H / 2}" font-size="32" fill="{TXT}">asta V = 3 u</text>')
    g.append(f'<text x="{ix + b.V + 110}" y="{top - b.H / 2 + 44}" font-size="32" fill="{TXT}">braccio L = 2.7 u</text>')
    g.append(f'<text x="{ix + b.V + 110}" y="{top - b.H / 2 + 88}" font-size="32" fill="{TXT}">tondi 3.15 / 2.7 u</text>')
    path = f'<path fill="currentColor" d="{d_of("wordmark.svg")}"/>'
    return (f'<svg viewBox="{vb}" style="width:100%;height:auto;display:block">{"".join(g)}{path}</svg>')


def mark_grid():
    M = b.MARK
    dx, dy, info = b.mark_placement()
    g = []
    for i in range(25):
        v = i * b.U
        w = 3 if i in (0, 12, 24) else 1.5
        col = GRID if i in (0, 12, 24) else GRID2
        g.append(f'<line x1="{v}" y1="0" x2="{v}" y2="{M}" stroke="{col}" stroke-width="{w}"/>')
        g.append(f'<line x1="0" y1="{v}" x2="{M}" y2="{v}" stroke="{col}" stroke-width="{w}"/>')
    # centro della scatola e baricentro (in coordinate SVG: y = M - y_su)
    for yy, lab, dash in ((info["bbox_cy"] + dy, "centro scatola", "18 10"),
                          (info["centroid_cy"] + dy, "baricentro", "4 8"),
                          (info["target"] + dy, "posto sul centro", "")):
        y = M - yy
        g.append(f'<line x1="-40" y1="{y}" x2="{M + 40}" y2="{y}" stroke="#000" stroke-width="2.5" '
                 f'stroke-dasharray="{dash}"/>')
        g.append(f'<text x="{M + 50}" y="{y + 10}" font-size="30" fill="{TXT}">{lab}</text>')
    path = f'<path fill="currentColor" fill-opacity="0.9" d="{d_of("mark.svg")}"/>'
    return f'<svg viewBox="-60 -40 {M + 360} {M + 80}" style="width:100%;height:auto;display:block">{"".join(g)}{path}</svg>'


def pixel_zoom(px, z=8):
    """Vettoriale ingrandito con griglia dei pixel."""
    lines = "".join(
        f'<line x1="{i}" y1="0" x2="{i}" y2="{px}" stroke="{GRID}" stroke-width="{0.6 / z * 1.5}"/>'
        f'<line x1="0" y1="{i}" x2="{px}" y2="{i}" stroke="{GRID}" stroke-width="{0.6 / z * 1.5}"/>'
        for i in range(px + 1))
    return (f'<svg viewBox="0 0 {px} {px}" width="{px * z}" height="{px * z}" style="display:block">'
            f'<path fill="currentColor" d="{d_of(f"mark-small-{px}.svg")}"/>{lines}</svg>')


def main():
    if not b.LINT:
        b.build()
    small_svgs = {px: open(os.path.join(HERE, f"mark-small-{px}.svg")).read() for px in (16, 24, 32)}
    checks = b.icon_checks()
    lint = "\n".join(b.LINT)

    def panel(bg):
        fg = "#000" if bg == "light" else "#fff"
        icon = d_of("appicon-1024.svg")
        S, R = b.SAFE, b.CIRCLE
        lo = b.ICON * (1 - S) / 2
        icon_big = (f'<svg viewBox="0 0 1024 1024" width="300" height="300" style="display:block">'
                    f'<path fill="currentColor" d="{icon}"/>'
                    f'<rect x="{lo}" y="{lo}" width="{b.ICON * S}" height="{b.ICON * S}" fill="none" stroke="#888" '
                    f'stroke-width="6" stroke-dasharray="20 12"/>'
                    f'<circle cx="512" cy="512" r="{b.ICON * R}" fill="none" stroke="#888" stroke-width="6"/></svg>')
        icons_small = "".join(
            f'<div class="cap"><svg viewBox="0 0 1024 1024" width="{s}" height="{s}" style="display:block">'
            f'<path fill="currentColor" d="{icon}"/></svg>{s}</div>'
            f'<div class="cap"><svg viewBox="0 0 1024 1024" width="{s}" height="{s}" '
            f'style="display:block;border-radius:22%"><path fill="currentColor" d="{icon}"/></svg>{s} arr.</div>'
            for s in (48, 64, 128))
        avatars = "".join(
            f'<div class="cap"><svg viewBox="0 0 1024 1024" width="{s}" height="{s}" style="display:block;'
            f'border-radius:50%"><path fill="currentColor" d="{icon}"/></svg>{s}</div>'
            f'<div class="cap"><div class="ring" style="width:{s}px;height:{s}px">'
            f'{svg("mark.svg", f"width:{s * 0.62:.0f}px;height:{s * 0.62:.0f}px;display:block")}</div>{s} pos.</div>'
            for s in (40, 80, 160))
        smalls = "".join(
            f'<div class="cap">{svg(f"mark-small-{px}.svg", f"width:{px}px;height:{px}px;display:block")}{px}</div>'
            for px in (16, 24, 32))
        zooms = "".join(
            f'<div class="cap">{pixel_zoom(px)}vettoriale ×8</div>'
            f'<div class="cap"><canvas class="px" data-px="{px}" data-fg="{fg}" width="{px * 8}" height="{px * 8}">'
            f'</canvas>raster {px} px ×8</div>'
            for px in (16, 24, 32))
        return f'''
<div class="panel {bg}">
  <h3>Wordmark 48 px e 20 px (altezza della scatola del segno)</h3>
  <div class="row">{svg("wordmark.svg", "height:48px;width:auto;display:block")}
    {svg("wordmark.svg", "height:20px;width:auto;display:block")}</div>
  <h3>Monogramma 96 / 32 / 16 px (quadrato 24 u intero)</h3>
  <div class="row">{svg("mark.svg", "height:96px;width:96px;display:block;outline:1px dashed #888")}
    {svg("mark.svg", "height:32px;width:32px;display:block")}{svg("mark.svg", "height:16px;width:16px;display:block")}
    <span class="note">← master ridotto (confronto)</span></div>
  <h3>Small ridisegnate 16 / 24 / 32 px al 100%</h3>
  <div class="row">{smalls}<span class="note">← varianti small</span></div>
  <h3>Small ×8: vettoriale su griglia dei pixel, e raster reale ingrandito</h3>
  <div class="row wrap">{zooms}</div>
  <h3>App icon 1024 (zona sicura 61% tratteggiata, cerchio r = 40%) e 48 / 64 / 128</h3>
  <div class="row wrap">{icon_big}{icons_small}</div>
  <h3>Avatar: maschera circolare (icona piena e segno positivo)</h3>
  <div class="row wrap">{avatars}</div>
  <h3>Lockup orizzontale (64 px) e verticale (140 px)</h3>
  <div class="row wrap">{svg("lockup.svg", "height:64px;width:auto;display:block")}
    {svg("lockup-verticale.svg", "height:140px;width:auto;display:block")}</div>
</div>'''

    html = f'''<!doctype html><html lang="it"><head><meta charset="utf-8">
<title>Master B base</title>
<style>
body{{margin:0;padding:24px;font:13px/1.4 system-ui,sans-serif;background:#f2f2f2;color:#000}}
h1{{font-size:20px;margin:0 0 4px}} h2{{font-size:15px;margin:22px 0 8px}} h3{{font-size:12px;margin:14px 0 6px;font-weight:600;opacity:.75}}
p.note{{margin:0 0 12px;color:#444;max-width:1100px}}
.grid2{{display:grid;grid-template-columns:3fr 2fr;gap:16px;background:#fff;padding:16px}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.panel{{padding:18px}} .light{{background:#fff;color:#000}} .dark{{background:#000;color:#fff}}
.row{{display:flex;align-items:flex-end;gap:22px}} .wrap{{flex-wrap:wrap}}
.cap{{display:flex;flex-direction:column;align-items:center;gap:4px;font-size:11px;opacity:.9}}
.note{{font-size:11px;opacity:.6}}
.ring{{border-radius:50%;display:flex;align-items:center;justify-content:center;outline:1px solid #888}}
canvas.px{{image-rendering:pixelated;display:block}}
pre{{font-size:11px;background:#fff;padding:10px;margin:0}}
</style></head><body>
<h1>Master B · D1-04 «SOLİ» / Ṡ — base di costruzione (F3)</h1>
<p class="note">Base di costruzione generata da <code>_build.py</code>: <b>non è il master definitivo</b>, l'autore la rifinisce a
mano (brief §E). Unità u = {b.U} unità di disegno = 1/24 del lato del monogramma. Misure e motivi in
<code>costruzione.md</code> e <code>correzioni-ottiche.md</code>. Solo nero: il colore è F5.</p>
<h2>Griglia di costruzione quotata (u)</h2>
<div class="grid2"><div>{wordmark_grid()}</div><div>{mark_grid()}</div></div>
<h2>Prove di taglia, nero su bianco e bianco su nero</h2>
<div class="pair">{panel("light")}{panel("dark")}</div>
<h2>Controlli automatici</h2>
<pre>{lint}
app icon: scatola del segno {checks["bbox"]} · zona 61% {checks["safe"]} → {"dentro" if checks["in_safe"] else "FUORI"}
app icon: distanza massima dal centro {checks["rmax"]} px · cerchio maskable {checks["rlim"]:.1f} px → {"dentro" if checks["in_circle"] else "FUORI"}</pre>
<script>
const SRC = {{{", ".join(f"{px}: {small_svgs[px]!r}" for px in (16, 24, 32))}}};
document.querySelectorAll("canvas.px").forEach(cv => {{
  const px = +cv.dataset.px, fg = cv.dataset.fg, z = 8;
  const src = SRC[px].replace(/<!--.*?-->/s, "").replace('<svg ', `<svg width="${{px}}" height="${{px}}" `).replace("currentColor", fg);
  const img = new Image();
  img.onload = () => {{
    const off = document.createElement("canvas"); off.width = px; off.height = px;
    off.getContext("2d").drawImage(img, 0, 0, px, px);
    const c = cv.getContext("2d"); c.imageSmoothingEnabled = false;
    c.drawImage(off, 0, 0, px * z, px * z);
    c.strokeStyle = "rgba(128,128,128,.55)"; c.lineWidth = 1;
    for (let i = 0; i <= px; i++) {{
      c.beginPath(); c.moveTo(i * z + .5, 0); c.lineTo(i * z + .5, px * z); c.stroke();
      c.beginPath(); c.moveTo(0, i * z + .5); c.lineTo(px * z, i * z + .5); c.stroke();
    }}
  }};
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(src);
}});
</script>
</body></html>'''
    with open(os.path.join(HERE, "sheet.html"), "w") as f:
        f.write(html)
    print("sheet.html scritto")


if __name__ == "__main__":
    b.build()
    main()
