/* Libreria condivisa degli oracoli.
   Uso di ogni oracolo:  node <oracolo>.js --bersaglio=<prototipo|baseline|build|plancia> --url=<base> [--out=<cartella>]
   --url      base della pagina (prototipo e baseline: .../genui-v2/ ; build e plancia: http://127.0.0.1:<porta>/)
              anche da ORACOLI_URL; --bersaglio anche da ORACOLI_BERSAGLIO.
   Esito di ogni riga: pass | fail | non_applicabile | informativo
     non_applicabile = l'oracolo non ha trovato i selettori che gli servono (elencati): NON e' un passaggio.
   Scrive <out>/<bersaglio>/<oracolo>.json  { oracolo, bersaglio, url, esiti:[riga per id], celle:[...] } */
'use strict';
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const { BERSAGLI, VP, VP6 } = require('./bersagli.js');

function argomenti() {
  const a = {};
  process.argv.slice(2).forEach(x => { const m = /^--([^=]+)(?:=(.*))?$/.exec(x); if (m) a[m[1]] = m[2] === undefined ? true : m[2]; });
  const bersaglio = a.bersaglio || process.env.ORACOLI_BERSAGLIO || 'prototipo';
  const base = (a.url || process.env.ORACOLI_URL || '').replace(/([^/])$/, '$1/');
  if (!BERSAGLI[bersaglio]) throw new Error('bersaglio sconosciuto: ' + bersaglio);
  if (!base) throw new Error('manca --url=<base> (o ORACOLI_URL)');
  return { bersaglio, base, out: a.out || path.join(__dirname, 'esiti'), stato: a.stato, r: a.r || '3', args: a };
}

class Oracolo {
  constructor(nome) {
    this.nome = nome;
    const A = argomenti();
    this.A = A; this.B = BERSAGLI[A.bersaglio]; this.S = this.B.sel; this.celle = [];
    this.pageerrors = [];
  }
  // elenco degli stati da iterare: quelli richiesti se lo stato viene dall'URL, altrimenti ['radice']
  statiDa(lista) { return this.B.statoDaUrl ? lista : ['radice']; }
  // TSK-1175: lo stato dei DATI di una cella. Nel prototipo e' quello dell'URL; sulla build `statiDa` da' 'radice'
  // e lo stato e' quello del server: lo dichiara --stato-dati=<nome> oppure la prima parola di --stato
  // (es. --stato=guasta-r1). Senza dichiarazione resta 'radice': un oracolo che decide per stato non deve
  // indovinarlo (prima G6 in guasta applicava la regola degli altri stati).
  statoDati(s) {
    if (s !== 'radice') return s;
    const d = this.A.args['stato-dati'] || String(this.A.stato || '').split('-')[0];
    return ['worst', 'riposo', 'wave', 'guasta'].includes(d) ? d : 'radice';
  }
  compartimenti(hashes) { return this.B.compartimenti[0] === null ? [null] : hashes; }
  url(s, hash, o = {}) {
    const B = this.B, base = this.A.base;
    const h = hash ? '#' + hash.replace(/^#/, '') : '';
    if (!B.statoDaUrl) return base + B.file + h;
    return base + B.file + '?r=' + this.A.r + (o.noPulito ? '' : '&pulito=1') + '&s=' + s + (o.t ? '&t=' + o.t : '') + (o.k ? '&k=' + o.k : '') + h;
  }
  async avvia() { this.br = await chromium.launch(); return this; }
  async apri(s, hash, vp, o = {}) {
    // il tema sulla plancia servita viene dalla preferenza del sistema: lo si emula, altrimenti `chiaro` e `scuro` sarebbero la stessa pagina
    const colorScheme = o.t === 'scuro' ? 'dark' : o.t === 'chiaro' ? 'light' : undefined;
    const ctx = await this.br.newContext({ viewport: { width: vp[0], height: vp[1] }, deviceScaleFactor: 1, hasTouch: !!o.touch, reducedMotion: 'reduce', ...(colorScheme ? { colorScheme } : {}) });
    // script del bersaglio da eseguire prima della pagina (es. build: riferimento alle EventSource, TSK-1175)
    if (this.B.initScript) await ctx.addInitScript(this.B.initScript);
    const page = await ctx.newPage(); page.errs = [];
    page.on('pageerror', e => { page.errs.push(String(e)); });
    await page.goto(this.url(s, hash, o), { waitUntil: 'load' }).catch(e => page.errs.push('goto: ' + e.message));
    await this.attendi(page, hash);
    await this.muta(page);
    return { ctx, page };
  }
  // Prova per mutazione (TSK-1175): --muta=<nome> inietta mutazioni/<nome>.css (foglio di stile) o
  // mutazioni/<nome>.js (script) dopo l'attesa della pagina, in ogni pagina aperta. Un oracolo e' valido se
  // e' verde sulla build e rosso con la mutazione del difetto che sorveglia. Nome sconosciuto: errore, non un
  // lancio senza mutazione (che passerebbe e sembrerebbe una mutazione non vista).
  async muta(page) {
    const nome = this.A.args.muta; if (!nome || nome === true) return;
    const dir = path.join(__dirname, 'mutazioni'), css = path.join(dir, nome + '.css'), js = path.join(dir, nome + '.js');
    if (fs.existsSync(css)) await page.addStyleTag({ content: fs.readFileSync(css, 'utf8') });
    else if (fs.existsSync(js)) await page.evaluate(fs.readFileSync(js, 'utf8'));
    else throw new Error('mutazione sconosciuta: ' + nome + ' (cercata in ' + dir + ')');
    await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  }
  // Attesa del segnale della pagina, non un tempo fisso. Sulla plancia servita: `data-pronto` sulla radice
  // (primo ciclo di lettura) e, per il grafo, lo stato del pannello diverso da `caricamento`. Nel prototipo
  // (nessun segnale) resta una breve attesa.
  async attendi(page, hash) {
    if (this.A.bersaglio !== 'build') { await page.waitForTimeout(500); return; }
    await page.waitForSelector('html[data-pronto]', { timeout: 15000 }).catch(() => page.errs.push('attesa: html[data-pronto] assente'));
    if (hash && /grafo/.test(hash)) {
      await page.waitForFunction(() => { const c = document.getElementById('pannello-grafo'); return !c || (c.dataset.stato && c.dataset.stato !== 'caricamento'); }, null, { timeout: 30000 })
        .catch(() => page.errs.push('attesa: #pannello-grafo ancora in caricamento'));
      // in forma vicinato i nodi arrivano dopo il pannello: si aspetta il layout del vicinato (`data-stato` oltre `disegno`).
      // Con il grafo «spento» o «non osservabile» il vicinato non si monta: non c'e' niente da aspettare (TSK-1128, attesa di TSK-1175).
      await page.waitForFunction(() => { if (document.documentElement.dataset.wmodo !== 'vicinato') return true; const g = document.getElementById('pannello-grafo'); if (g && ['spento', 'non-osservabile'].includes(g.dataset.stato)) return true; const v = document.querySelector('[data-vicinato]'); return !!(v && v.dataset.stato && !['caricamento', 'disegno'].includes(v.dataset.stato)); }, null, { timeout: 30000 })
        .catch(() => page.errs.push('attesa: vicinato non pronto'));
    }
    // TSK-1106: dopo il primo ciclo i riquadri si riempiono ancora, e finche' crescono le altezze dei
    // pannelli non sono quelle a regime (V4/V5 misurano lo scorrimento). Se il bersaglio dichiara
    // `pronto.stabili` (bersagli.js) si aspettano 400 ms di fotogrammi con le dimensioni invariate.
    if (this.B.pronto && this.B.pronto.stabili) {
      // tetto di 15 s: se non si stabilizza lo si scrive fra gli errori della pagina, non si aspetta per sempre
      const stabile = await page.evaluate(([sel, ms, tetto]) => new Promise(ok => {
        const firma = () => [...document.querySelectorAll(sel)].map(e => e.scrollHeight + 'x' + e.clientHeight + 'x' + e.scrollWidth).join('|');
        const t0 = performance.now(); let f = firma(), da = t0;
        const giro = () => { const n = firma(); if (n !== f) { f = n; da = performance.now(); }
          if (performance.now() - da >= ms) ok(true); else if (performance.now() - t0 >= tetto) ok(false); else requestAnimationFrame(giro); };
        requestAnimationFrame(giro);
      }), [this.B.pronto.stabili, 400, 15000]);
      if (!stabile) page.errs.push('attesa: dimensioni di ' + this.B.pronto.stabili + ' non stabili in 15 s');
    }
  }
  // selettori logici -> stringa CSS
  q(k, ...arg) { const v = this.S[k]; if (v === undefined) throw new Error('selettore non in mappa: ' + k); return typeof v === 'function' ? v(...arg) : v; }
  // chiavi (senza argomenti) il cui selettore non trova nulla nella pagina
  async mancanti(page, chiavi) {
    const sel = chiavi.map(k => [k, this.q(k)]);
    return page.evaluate(sel => sel.filter(([k, s]) => !document.querySelector(s)).map(([k, s]) => k + ' (' + s + ')'), sel);
  }
  riga(id, cella, esito, valori, soglia, nota) { this.celle.push({ id, cella, esito, valori, soglia, ...(nota ? { nota } : {}) }); }
  nonApplicabile(id, cella, mancanti, nota) { this.riga(id, cella, 'non_applicabile', { selettori_mancanti: mancanti }, null, nota); }
  async chiudi() {
    await this.br.close();
    const ids = [...new Set(this.celle.map(c => c.id))];
    const esiti = ids.map(id => {
      const r = this.celle.filter(c => c.id === id), conta = e => r.filter(c => c.esito === e).length;
      const agg = conta('fail') ? 'fail' : conta('pass') ? 'pass' : conta('informativo') ? 'informativo' : 'non_applicabile';
      return { id, esito: agg, celle: r.length, pass: conta('pass'), fail: conta('fail'), non_applicabile: conta('non_applicabile'), informativo: conta('informativo') };
    });
    const dir = path.join(this.A.out, this.A.bersaglio); fs.mkdirSync(dir, { recursive: true });
    const dest = path.join(dir, this.nome + (this.A.stato ? '-' + this.A.stato : '') + '.json');
    fs.writeFileSync(dest, JSON.stringify({ oracolo: this.nome, bersaglio: this.A.bersaglio, url: this.A.base, esiti, celle: this.celle }, null, 1));
    console.log(esiti.map(e => `${this.nome} ${e.id}: ${e.esito} (pass ${e.pass}, fail ${e.fail}, n/a ${e.non_applicabile}, info ${e.informativo})`).join('\n'));
    console.log('scritto', dest);
    return esiti;
  }
}

function esegui(nome, fn) {
  const o = new Oracolo(nome);
  o.avvia().then(() => fn(o)).then(() => o.chiudi()).catch(e => { console.error(e); process.exit(1); });
}

// utilita' comuni
const AXE = () => fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const lum = (r, g, b) => { const f = c => { c /= 255; return c <= .03928 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4); }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
const contrasto = (a, b) => { const x = Math.max(a, b), y = Math.min(a, b); return (x + .05) / (y + .05); };
// osservatore delle regioni live, da iniettare nella pagina (window.__ann)
const OSSERVA_LIVE = sel => `window.__ann=[];new MutationObserver(m=>m.forEach(x=>{const t=x.target.nodeType===3?x.target.parentElement:x.target;const lr=t&&t.closest&&t.closest(${JSON.stringify(sel)});if(lr)window.__ann.push((lr.id||lr.className)+': '+(lr.textContent||'').slice(0,90))})).observe(document.body,{subtree:true,childList:true,characterData:true})`;

module.exports = { esegui, Oracolo, argomenti, VP, VP6, AXE, lum, contrasto, OSSERVA_LIVE, chromium, path, fs };
