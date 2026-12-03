#!/usr/bin/env python3
"""Genera il kit del test di misreading (G2) come pagina HTML autonoma.

Uso: python kit_misreading.py DIREZIONI_DIR OUT.html          (set G2, bozze F2)
     python kit_misreading.py MASTER_DIR OUT.html --set g3  (set G3, giro 2 delle basi F3)

La pagina mostra ogni stimolo per 2 secondi su fondo bianco, poi lo nasconde e chiede la risposta.
Ordine: per ogni concetto, dalla taglia più piccola alla più grande (research/misreading.md §3).
Le risposte restano solo nel browser; il pulsante «Copia risultati» produce una tabella Markdown da
incollare in design/logo/tests/misreading-risultati.md.
"""
import json
import os
import re
import sys

# (id, file relativo, tipo, taglie in px, domanda)
STIMOLI = [
    ("D5-05", "D5-intaglio/d5-05-mark.svg", "mark", [16, 32], "Che cosa vedi? Che lettera è?"),
    ("D5-05", "D5-intaglio/d5-05-wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("D1-04", "D1-punto/d1-04-mark.svg", "mark", [16, 32], "Che cosa vedi? Che lettera è?"),
    ("D1-04", "D1-punto/d1-04-wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("D2-06", "D2-legatura/d2-06-mark.svg", "mark", [16, 32], "Che cosa vedi? Che lettere sono?"),
    ("D2-06", "D2-legatura/d2-06-wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("D3-05", "D3-crasi/d3-05-mark.svg", "mark", [16, 32], "Che lettera è?"),
    ("D1-05", "D1-punto/d1-05-mark.svg", "mark", [16, 32], "Che cosa vedi? Che lettera è?"),
    ("D1-05", "D1-punto/d1-05-wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("D2-03", "D2-legatura/d2-03-mark.svg", "mark", [16, 32], "Che cosa vedi? Che lettere sono?"),
    ("D2-03", "D2-legatura/d2-03-wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("D4-04", "D4-modulo/d4-04-mark.svg", "mark", [16], "Che lettera o cifra è?"),
]

# Set G3: giro 2 delle basi F3 (root = design/logo/master). I mark-small-16 di A2 sono identici: uno solo.
STIMOLI_G3 = [
    ("A2-piega", "A-d5-05/giro2/A2-piega/mark-small-16.svg", "mark", [16], "Che cosa vedi? Che lettera è?"),
    ("A2-piega", "A-d5-05/giro2/A2-piega/mark-small-32.svg", "mark", [32], "Che cosa vedi? Che lettera è?"),
    ("A2-piega", "A-d5-05/giro2/A2-piega/wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("A2-giunto", "A-d5-05/giro2/A2-giunto/mark-small-32.svg", "mark", [32], "Che cosa vedi? Che lettera è?"),
    ("A2-giunto", "A-d5-05/giro2/A2-giunto/wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("B1", "B-d1-04/mark-small-16.svg", "mark", [16], "Che cosa vedi? Che lettera è?"),
    ("B1", "B-d1-04/mark-small-32.svg", "mark", [32], "Che cosa vedi? Che lettera è?"),
    ("B1", "B-d1-04/wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("B2-V3", "B-d1-04/giro2/v3-spina-mark-small-16.svg", "mark", [16], "Che cosa vedi? Che lettera è?"),
    ("B2-V3", "B-d1-04/giro2/v3-spina-mark-small-32.svg", "mark", [32], "Che cosa vedi? Che lettera è?"),
    ("B2-V3", "B-d1-04/giro2/v3-spina-wordmark.svg", "wordmark", [20, 48], "Cosa c'è scritto?"),
    ("B2-V3-SOLI", "B-d1-04/giro2/v3-spina-wordmark-SOLI.svg", "wordmark", [20], "Cosa c'è scritto?"),
]


def load(root, rel):
    svg = open(os.path.join(root, rel)).read()
    svg = re.sub(r"<\?xml[^>]*>", "", svg).strip()
    m = re.search(r'viewBox="([\d.\s-]+)"', svg)
    _, _, w, h = [float(x) for x in m.group(1).split()]
    return svg, w / h


def main():
    root, out = sys.argv[1], sys.argv[2]
    g3 = "--set" in sys.argv and sys.argv[sys.argv.index("--set") + 1] == "g3"
    items = []
    for cid, rel, kind, sizes, q in (STIMOLI_G3 if g3 else STIMOLI):
        svg, ratio = load(root, rel)
        for s in sizes:
            items.append({"id": cid, "kind": kind, "size": s, "ratio": ratio, "svg": svg, "q": q})
    page = """<!doctype html><html lang=it><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Test di lettura</title>
<style>
body{font:16px system-ui;margin:0;background:#fff;color:#000;display:flex;flex-direction:column;align-items:center}
main{max-width:640px;width:100%;padding:24px 16px}
#stage{height:220px;display:flex;align-items:center;justify-content:center;border:1px solid #eee;margin:16px 0}
#stage svg{display:block}
button{font:inherit;padding:8px 16px;margin-right:8px}
input{font:inherit;padding:8px;width:100%;box-sizing:border-box}
.muted{color:#666;font-size:14px}
table{border-collapse:collapse;font-size:13px;margin-top:16px} td,th{border:1px solid #ddd;padding:4px 8px}
</style>
<main>
<h1>Test di lettura</h1>
<p class=muted>Per chi conduce: la persona non deve conoscere il nome. Ogni immagine resta visibile 2 secondi.
Annota la risposta alla lettera, anche se è «non so».</p>
<label>Persona (sigla) e profilo: <input id=who placeholder="es. P1, tecnico"></label>
<div id=stage><span class=muted>Premi «Mostra»</span></div>
<p id=q class=muted></p>
<input id=ans placeholder="risposta della persona" disabled>
<p><button id=show>Mostra</button><button id=next disabled>Salva e avanti</button>
<span id=prog class=muted></span></p>
<p><button id=copy>Copia risultati (Markdown)</button><button id=reset>Nuova persona</button></p>
<div id=out></div>
</main>
<script>
const ALL = __ITEMS__;
const KEY = '__KEY__';
// ordine dei concetti mescolato per ogni persona: dopo il primo wordmark la persona conosce il nome,
// quindi le letture successive sono condizionate. Mescolando, ogni concetto ha la stessa probabilità di essere visto «a freddo».
function order(){
  const ids = [...new Set(ALL.map(x => x.id + x.kind))];
  for (let k = ids.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [ids[k], ids[j]] = [ids[j], ids[k]]; }
  return ids.flatMap(g => ALL.filter(x => x.id + x.kind === g));
}
let ITEMS = order(), i = 0, rows = [];
try { rows = JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) {}
const $ = id => document.getElementById(id);
function prog(){ $('prog').textContent = `${Math.min(i+1, ITEMS.length)} / ${ITEMS.length}`; }
function show(){
  const it = ITEMS[i]; if(!it) return;
  const h = it.size, w = h * it.ratio;
  $('stage').innerHTML = it.svg.replace('<svg', `<svg width="${w}" height="${h}"`);
  $('show').disabled = true;
  setTimeout(() => {
    $('stage').innerHTML = '<span class=muted>?</span>';
    $('q').textContent = it.q; $('ans').disabled = false; $('ans').focus(); $('next').disabled = false;
  }, 2000);
}
function save(){
  const it = ITEMS[i];
  rows.push({who: $('who').value, n: i + 1, id: it.id, kind: it.kind, size: it.size, ans: $('ans').value});
  try { localStorage.setItem(KEY, JSON.stringify(rows)); } catch (e) {}
  i++; $('ans').value=''; $('ans').disabled = true; $('next').disabled = true; $('q').textContent='';
  if (i >= ITEMS.length) { $('stage').innerHTML = '<span class=muted>Finito per questa persona.</span>'; render(); }
  else { $('show').disabled = false; $('stage').innerHTML = '<span class=muted>Premi «Mostra»</span>'; }
  prog();
}
function md(){
  return '| Persona | Ordine | Concetto | Tipo | px | Risposta |\\n|---|---|---|---|---|---|\\n' +
    rows.map(r => `| ${r.who} | ${r.n ?? ''} | ${r.id} | ${r.kind} | ${r.size} | ${r.ans} |`).join('\\n');
}
function render(){
  $('out').innerHTML = '<table><tr><th>Persona</th><th>Concetto</th><th>Tipo</th><th>px</th><th>Risposta</th></tr>' +
    rows.map(r => `<tr><td>${r.who}</td><td>${r.id}</td><td>${r.kind}</td><td>${r.size}</td><td>${r.ans}</td></tr>`).join('') + '</table>';
}
$('show').onclick = show; $('next').onclick = save;
$('ans').addEventListener('keydown', e => { if (e.key === 'Enter' && !$('next').disabled) save(); });
$('copy').onclick = () => { navigator.clipboard.writeText(md()).then(() => alert('Copiato')); };
$('reset').onclick = () => { ITEMS = order(); i = 0; $('who').value=''; $('show').disabled=false; prog(); $('stage').innerHTML='<span class=muted>Premi «Mostra»</span>'; };
prog(); render();
</script></html>"""
    open(out, "w").write(page.replace("__ITEMS__", json.dumps(items)).replace("__KEY__", "soli-misreading-g3" if g3 else "soli-misreading"))
    print(len(items), "stimoli")


if __name__ == "__main__":
    main()
