"""Compone sheet.html del secondo giro (candidato B). Chiamato da _build.py.

SVG inline (currentColor segue il fondo). Griglie e quote in grigio: strumenti di lavoro, non parte del segno.
Il distrattore «Helvetica/Arial Bold S + punto» è testo di sistema con un cerchio sopra, costruito come nella
pre-revisione G3 (tests/g3-pre/t1-B-*.html): non è un file del marchio.
"""
import html
import os
import re

import _build as b

HERE = b.HERE
G1 = b.GIRO1


def raw(path):
    s = open(path).read()
    return re.sub(r"<!--.*?-->\n?", "", s).strip()


def svg(path, style=""):
    return raw(path).replace("<svg ", f'<svg style="{style}" ', 1)


def p2(name):
    return os.path.join(HERE, name)


def p1(name):
    return os.path.join(G1, name)


PN = b.NOMI[b.PROPOSTA]          # prefisso dei file della variante proposta


def mrow(var, lab):
    nm = b.NOMI[var]
    f = lambda px: p2(f"{nm}-mark-small-{px}.svg") if os.path.exists(p2(f"{nm}-mark-small-{px}.svg")) else p2(f"{nm}-mark.svg")
    return (lab + (" (proposta)" if var == b.PROPOSTA else ""), f(16), f(24), f(32), p2(f"{nm}-mark.svg"))


ROWS = [("giro 1", p1("mark-small-16.svg"), p1("mark-small-24.svg"), p1("mark-small-32.svg"), p1("mark.svg")),
        mrow("V1", "V1 Asse"), mrow("V2", "V2 45°"), mrow("V3", "V3 Spina")]
SIZES = (16, 24, 32, 48, 96)


def distractor(px, family):
    # stesso schema della pre-revisione: S bold a 0.952 del lato, punto tondo di 0.22 del lato sull'asse
    fs = 0.952 * px; top = 0.12 * px; ds = 0.22 * px; left = px / 2 - ds / 2
    return (f'<div style="width:{px}px;height:{px}px;position:relative;font:700 {fs:.2f}px/{px}px {family};'
            f'text-align:center"><span style="position:relative;top:{top:.2f}px">S</span>'
            f'<div style="position:absolute;left:{left:.2f}px;top:0;width:{ds:.2f}px;height:{ds:.2f}px;'
            f'border-radius:50%;background:currentColor"></div></div>')


def compare_table():
    head = "".join(f"<th>{s} px</th>" for s in SIZES)
    rows = []
    for lab, f16, f24, f32, fbig in ROWS:
        cells = []
        for s in SIZES:
            f = {16: f16, 24: f24, 32: f32}.get(s, fbig)
            note = "" if (s <= 32 and "small" in f) or s > 32 else '<i>m</i>'
            cells.append(f'<td>{svg(f, f"width:{s}px;height:{s}px;display:block")}{note}</td>')
        rows.append(f"<tr><th>{lab}</th>{''.join(cells)}</tr>")
    for fam, lab in (("Helvetica", "distrattore: Helvetica Bold S + punto"), ("Arial", "distrattore: Arial Bold S + punto")):
        rows.append(f"<tr><th>{lab}</th>" + "".join(f"<td>{distractor(s, fam)}</td>" for s in SIZES) + "</tr>")
    return f'<table class="cmp"><tr><th></th>{head}</tr>{"".join(rows)}</table>'


def raster_row(fg):
    items = []
    for lab, f16, *_ in ROWS:
        d = html.escape(raw(f16).replace("currentColor", fg))
        items.append(f'<div class="cap"><canvas class="px" data-svg="{d}" width="128" height="128"></canvas>{lab}</div>')
    items.append(f'<div class="cap"><canvas class="px" data-font="Helvetica" data-fg="{fg}" width="128" height="128">'
                 f'</canvas>Helvetica S + punto</div>')
    return '<div class="row">' + "".join(items) + "</div>"


WM = [("giro 1 · SOLİ", p1("wordmark.svg"))] + [
    (f"{v} · Soli" + (" (proposta)" if v == b.PROPOSTA else ""), p2(f"{b.NOMI[v]}-wordmark.svg")) for v in ("V1", "V2", "V3")
] + [(f"{b.PROPOSTA} · SOLİ rivisto", p2(f"{PN}-wordmark-SOLI.svg"))]


def wordmark_table():
    # altezza fissata dalle maiuscole: la S misura 14 u in tutti, quindi px = altezza della S
    rows = []
    for lab, f in WM:
        vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', open(f).read())
        w, h = float(vb.group(1)), float(vb.group(2))
        cells = []
        for cap in (10, 12, 16, 32):
            k = cap / 580.0  # 580 = S con overshoot
            cells.append(f'<td>{svg(f, f"height:{h * k:.1f}px;width:{w * k:.1f}px;display:block")}</td>')
        rows.append(f"<tr><th>{lab}</th>{''.join(cells)}</tr>")
    head = "".join(f"<th>S alta {c} px</th>" for c in (10, 12, 16, 32))
    return f'<table class="cmp wm"><tr><th></th>{head}</tr>{"".join(rows)}</table>'


def construction():
    """Proposta: monogramma con griglia in u, nodi e maniglie; wordmark Soli con le linee di costruzione."""
    cs = b.mark_contours(b.PROPOSTA)
    g = []
    for i in range(25):
        x = i * b.U
        g.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{b.MARK}" stroke="#ddd" stroke-width="2"/>')
        g.append(f'<line x1="0" y1="{x}" x2="{b.MARK}" y2="{x}" stroke="#ddd" stroke-width="2"/>')
    g.append(f'<line x1="{b.MARK / 2}" y1="0" x2="{b.MARK / 2}" y2="{b.MARK}" stroke="#999" stroke-width="3"/>')
    d = []
    for c in cs:
        d.append("M%g %g" % (c.start[0], b.MARK - c.start[1]))
        for s in c.segs:
            if s[0] == "L":
                d.append("L%g %g" % (s[1][0], b.MARK - s[1][1]))
            else:
                d.append("C" + " ".join("%g %g" % (q[0], b.MARK - q[1]) for q in s[1:]))
        d.append("Z")
    g.append(f'<path d="{"".join(d)}" fill="#111" fill-opacity="0.85" fill-rule="nonzero"/>')
    for c in cs[:1]:
        cur = c.start
        for s in c.segs:
            if s[0] == "C":
                for a, q in ((cur, s[1]), (s[3], s[2])):
                    g.append(f'<line x1="{a[0]}" y1="{b.MARK - a[1]}" x2="{q[0]}" y2="{b.MARK - q[1]}" stroke="#e0457b" stroke-width="3"/>')
                    g.append(f'<circle cx="{q[0]}" cy="{b.MARK - q[1]}" r="7" fill="#e0457b"/>')
            cur = s[-1]
            g.append(f'<rect x="{cur[0] - 9}" y="{b.MARK - cur[1] - 9}" width="18" height="18" fill="#fff" stroke="#1c6dd0" stroke-width="4"/>')
    dx, dy, _ = b.mark_placement(b.PROPOSTA)
    ps = {"V1": b.S_V1, "V2": b.S_V2, "V3": b.S_V3}[b.PROPOSTA]
    scx, scy = dx + ps["w"] / 2, dy - b.OV + ps["h"] / 2
    r = b.D / 2 + b.D_OV
    g.append(f'<circle cx="{scx}" cy="{b.MARK - scy}" r="{r}" fill="none" stroke="#1c6dd0" stroke-width="4" stroke-dasharray="10 6"/>')
    g.append(f'<circle cx="{dx + ps["w"] / 2}" cy="{b.MARK - (dy + b.DOT_CY_CAP)}" r="{r}" fill="none" stroke="#1c6dd0" stroke-width="4" stroke-dasharray="10 6"/>')
    mk = f'<svg viewBox="-20 -20 {b.MARK + 40} {b.MARK + 40}" style="width:420px;height:420px">{"".join(g)}</svg>'

    wm, W = b.wordmark(b.PROPOSTA)
    top = b.ASC + 40
    L = []
    for yy, lab in ((0, "base 0"), (b.XH, "x 10.5 u"), (b.H, "maiuscole 14 u"), (b.XH + b.G, "luce 1.5 u"),
                    (b.ASC, "ascendente = sommità del punto 15.5 u")):
        L.append(f'<line x1="-40" y1="{top - yy}" x2="{W + 40}" y2="{top - yy}" stroke="#aaa" stroke-width="3"/>')
        L.append(f'<text x="{W + 60}" y="{top - yy + 12}" font-size="36" fill="#555">{lab}</text>')
    dd = []
    for c in wm:
        dd.append("M%g %g" % (c.start[0], top - c.start[1]))
        for s in c.segs:
            dd.append(("L%g %g" % (s[1][0], top - s[1][1])) if s[0] == "L" else
                      "C" + " ".join("%g %g" % (q[0], top - q[1]) for q in s[1:]))
        dd.append("Z")
    L.append(f'<path d="{"".join(dd)}" fill="#111"/>')
    wmv = f'<svg viewBox="-60 0 {W + 900} {top + 60}" style="width:760px">{"".join(L)}</svg>'
    return mk, wmv


def icon_block():
    ic = p2(f"{PN}-appicon-1024.svg")
    lo, hi = 1024 * (1 - b.SAFE) / 2, 1024 * b.SAFE
    over = (f'<svg viewBox="0 0 1024 1024" style="position:absolute;left:0;top:0;width:256px;height:256px">'
            f'<rect x="{lo}" y="{lo}" width="{hi}" height="{hi}" fill="none" stroke="#888" stroke-width="6" stroke-dasharray="20 14"/>'
            f'<circle cx="512" cy="512" r="409.6" fill="none" stroke="#888" stroke-width="6"/></svg>')
    big = f'<div style="position:relative;width:256px;height:256px">{svg(ic, "width:256px;height:256px;display:block")}{over}</div>'
    small = "".join(f'<div class="cap">{svg(ic, f"width:{s}px;height:{s}px;display:block;border-radius:{r}")}{s}{" arr." if r != "0" else ""}</div>'
                    for s, r in ((48, "0"), (48, "22%"), (64, "22%"), (128, "22%")))
    av = "".join(f'<div class="cap">{svg(ic, f"width:{s}px;height:{s}px;display:block;border-radius:50%")}{s} avatar</div>'
                 for s in (40, 80))
    return f'<div class="row" style="align-items:flex-end">{big}{small}{av}</div>'


CSS = """
:root{--bg:#f2f2f2}
body{margin:0;background:#f2f2f2;color:#111;font:13px/1.4 -apple-system,Helvetica,Arial,sans-serif;padding:20px;width:1560px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:15px;margin:22px 0 8px} p.n{color:#555;margin:0 0 6px;max-width:1300px}
.pan{display:flex;gap:16px}.pan>div{flex:1;padding:14px}
.w{background:#fff;color:#111}.k{background:#000;color:#fff}
table.cmp{border-collapse:collapse} table.cmp th{font-weight:600;text-align:left;padding:6px 14px 6px 0;font-size:12px;white-space:nowrap}
table.cmp td{padding:6px 18px 6px 0;vertical-align:bottom} table.cmp td i{font-size:9px;color:#888}
.cap svg{color:inherit}.w .cap svg{color:#111}.k .cap svg{color:#fff}
.row{display:flex;gap:18px;flex-wrap:wrap;align-items:flex-end} .cap{font-size:11px;color:#777;text-align:center}
canvas.px{image-rendering:pixelated;display:block;margin-bottom:3px;outline:1px solid #8884}
pre{background:#fff;padding:10px;font-size:11px;white-space:pre-wrap}
"""

JS = """
document.querySelectorAll('canvas.px').forEach(cv=>{
  const z=8, px=16, c=cv.getContext('2d'); c.imageSmoothingEnabled=false;
  const off=document.createElement('canvas'); off.width=px; off.height=px; const o=off.getContext('2d');
  const bg=getComputedStyle(cv.parentElement.parentElement.parentElement).backgroundColor;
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


def main(lines):
    mk, wmv = construction()
    pan = lambda cls, inner: f'<div class="{cls}">{inner}</div>'
    body = f"""
<h1>Master B · D1-04 Ṡ — secondo giro (F3): tre S e due grafie</h1>
<p class="n">Base di costruzione generata da <code>_build.py</code>: <b>non è il master definitivo</b>, l'autore la rifinisce a mano
(brief §E). Risponde alla pre-revisione G3 (B1-B8). Solo nero. u = 40 unità = 1/24 del monogramma. Misure e motivi in
<code>costruzione.md</code>. <i>m</i> = master ridotto (per V1 e V2 esiste solo la small 16).</p>

<h2>1. Monogramma: giro 1 contro le tre varianti e i distrattori, al 100% (16 / 24 / 32 / 48 / 96 px)</h2>
<div class="pan">{pan("w", compare_table())}{pan("k", compare_table())}</div>

<h2>2. Raster reale a 16 px, ingrandito ×8 senza interpolazione</h2>
<div class="pan">{pan("w", raster_row("#111"))}{pan("k", raster_row("#fff"))}</div>

<h2>3. Wordmark a parità di altezza della S (10 / 12 / 16 / 32 px)</h2>
<div class="pan">{pan("w", wordmark_table())}{pan("k", wordmark_table())}</div>

<h2>4. Proposta {b.PROPOSTA} «Spina»: costruzione (griglia in u, nodi blu, maniglie rosa; cerchio tratteggiato = diametro disegnato del punto, posato sul centro della spina)</h2>
<div class="pan">{pan("w", '<div class="row" style="align-items:center">' + mk + wmv + '</div>')}</div>

<h2>5. Proposta {b.PROPOSTA}: app icon (zona sicura 61% tratteggiata, cerchio r = 40%), avatar e lockup</h2>
<div class="pan">{pan("w", icon_block() + '<div style="margin-top:18px">' + svg(p2(f"{PN}-lockup.svg"), "height:64px") + "&nbsp;&nbsp;" + svg(p2(f"{PN}-lockup.svg"), "height:28px") + '</div>')}
{pan("k", icon_block() + '<div style="margin-top:18px">' + svg(p2(f"{PN}-lockup.svg"), "height:64px") + "&nbsp;&nbsp;" + svg(p2(f"{PN}-lockup.svg"), "height:28px") + '</div>')}</div>

<h2>Controlli automatici (anche in lint.txt)</h2>
<pre>{html.escape(chr(10).join(lines))}</pre>
"""
    out = f'<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Master B giro 2</title><style>{CSS}</style></head><body>{body}<script>{JS}</script></body></html>'
    with open(os.path.join(HERE, "sheet.html"), "w") as f:
        f.write(out)
