/* Riassume gli esiti di misura-a8.js in una tabella A8a-A8j, con i numeri che la sostengono e la distanza dalla soglia.
   Uso: node riepilogo-a8.js <esiti/a8-<bersaglio>-<stato>.json>
   A8i secondo C9 (US-455 AC14): sotto 768 px di lato corto (320x568, 375x812, 844x390) il vicinato e non la mappa;
   da 768 px in su la mappa visibile e nessun vicinato. In ogni caso il tocco su un nodo deve funzionare. */
const fs = require('fs');
const R = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const raw = R.raw, A = R.A;
const COMP = [...new Set(Object.keys(R.raw).map(k => k.split('|')[2]))];
const VP = ['320x568','375x812','844x390','768x1024','1024x768','1280x800','1440x900','1920x1080','2560x1440'];
const dirs = Object.keys(A.A8e || {}).sort();
const TELEFONO = ['320x568', '375x812', '844x390'];
const get = (r, vp, comp, k) => raw[`r${r}|${vp}|${comp}|${k}`];
const vh = vp => +vp.split('x')[1], vw = vp => +vp.split('x')[0];
const rows = [], det = {};
for (const r of dirs) {
  const d = {}; det[r] = d;
  // A8a
  let n = 0, ok = 0; const ko = [];
  for (const k of ['fine', 'coarse']) for (const vp of VP) for (const c of COMP) { const m = get(r, vp, c, k); n++; if (m.sw <= m.iw && m.bsw <= m.iw) ok++; else ko.push(`${vp} ${c} ${k} sw=${m.sw}`); }
  d.A8a = { ok: ok === n, txt: `${ok}/${n}`, ko: ko.slice(0, 6) };
  // A8b
  n = 0; ok = 0; const kb = [];
  for (const k of ['fine', 'coarse']) for (const vp of VP) for (const c of COMP) { const m = get(r, vp, c, k); n++; if (m.nscroll === 0) ok++; else kb.push(`${vp} ${c} ${k} ${m.scrollers.join(',')}`); }
  d.A8b = { ok: ok === n, txt: `${ok}/${n}`, ko: kb.slice(0, 6) };
  // A8c
  const ch = {}; let okc = true;
  for (const vp of ['320x568', '375x812', '844x390']) for (const k of ['fine', 'coarse']) {
    const mx = Math.max(...COMP.map(c => get(r, vp, c, k).chrome)); ch[`${vp}/${k}`] = `${mx}px=${(100 * mx / vh(vp)).toFixed(1)}%`; if (mx > 0.15 * vh(vp)) okc = false;
  }
  d.A8c = { ok: okc, txt: Object.entries(ch).filter(([k]) => k.endsWith('fine')).map(([k, v]) => k.split('/')[0] + ' ' + v).join('; ') };
  // A8d
  n = 0; ok = 0; const kd = [];
  for (const k of ['fine']) for (const vp of VP) for (const c of COMP) { const m = get(r, vp, c, k); n++; if (m.primoTop !== null && m.primoTop < vh(vp)) ok++; else kd.push(`${vp} ${c} top=${m.primoTop}`); }
  d.A8d = { ok: ok === n, txt: `${ok}/${n}`, ko: kd.slice(0, 8) };
  // A8e
  const e = A.A8e[r]; const ev = Object.entries(e).map(([w, m]) => `${w}:${m.mediana}(${m.min}-${m.max})`);
  d.A8e = { ok: Object.values(e).every(m => m.mediana >= 45 && m.mediana <= 85), txt: ev.join(' '), ko: [] };
  // A8f
  const f = []; let okf = true;
  for (const vp of ['1920x1080', '2560x1440']) for (const c of COMP) { const m = get(r, vp, c, 'fine'); const cols = c === 'reparti' ? Math.max(m.repCols || 0, m.cols || 0) : m.cols; /* build: Reparti = elenco + dettaglio affiancati, le colonne sono i pannelli (TSK-1125) */ const pass = (m.union >= 0.7) && (cols >= 2 || c === 'reparti' && cols >= 2); f.push(`${vp} ${c}: ${(m.union * 100).toFixed(0)}% col=${cols}${pass ? '' : ' X'}`); if (!pass) okf = false; }
  d.A8f = { ok: okf, txt: f.filter(x => x.startsWith('1920')).join('; '), ko: f.filter(x => x.endsWith('X')) };
  // A8g
  n = 0; ok = 0; const kg = [];
  for (const vp of VP) for (const c of COMP) { const m = get(r, vp, c, 'coarse'); n++; if (m.nsmall === 0) ok++; else kg.push(`${vp} ${c} ${m.small.slice(0, 2).join('|')}`); }
  d.A8g = { ok: ok === n, txt: `${ok}/${n} celle senza bersagli <44`, ko: kg.slice(0, 8) };
  // A8h
  const h = []; let okh = true;
  for (const c of COMP) {
    for (const [vp, lim] of [['1280x800', 2000], ['375x812', 3000]]) {
      const m = get(r, vp, c, 'fine'); const hh = m.paneScroll ? Math.max(...m.paneH) : m.sh; const pass = hh <= lim; if (!pass) okh = false;
      h.push(`${vp} ${c}: ${hh}${m.paneScroll ? '(pannello max)' : ''}${pass ? '' : ' X'}`);
    }
  }
  d.A8h = { ok: okh, txt: h.filter(x => /^(1280x800|375x812)/.test(x)).join('; '), ko: h.filter(x => x.endsWith('X')) };
  // A8i (C9)
  const I = A.A8i[r]; const ii = []; let oki = true;
  for (const vp of VP) {
    const x = I[vp]; const tel = TELEFONO.includes(vp);
    const forma = x.info.assente ? 'assente' : (x.info.vicinatoVisibile && !x.info.mappaVisibile) ? 'vicinato' : (x.info.mappaVisibile && !x.info.vicinatoVisibile) ? 'mappa' : (x.info.mappaVisibile ? 'entrambi' : 'nessuno');
    let pass = forma === (tel ? 'vicinato' : 'mappa') && !!(x.tap && x.tap.ok);
    if (vw(vp) > vh(vp) && vh(vp) < 500 && x.info.vh) { const rat = x.info.vis / x.info.vh; if (rat < 0.5) pass = false; ii.push(`${vp} ${forma} vis=${(rat * 100).toFixed(0)}% tap=${x.tap && x.tap.ok}${pass ? '' : ' X'}`); }
    else ii.push(`${vp} ${forma} (atteso ${tel ? 'vicinato' : 'mappa'}) tap=${x.tap && x.tap.ok}${x.tap && x.tap.tipo === 'mappa' ? `(${x.tap.selezioneDiretta}+${x.tap.viaElencoCandidati}/${x.tap.nodiProvati})` : ''}${pass ? '' : ' X'}`);
    if (!pass) oki = false;
  }
  d.A8i = { ok: oki, txt: ii.join('; '), ko: ii.filter(x => x.endsWith(' X')) };
  // A8j
  let okj = true; const jj = [];
  for (const lab of ['200%', '400%']) {
    const z = A.A8j[r][lab]; const bad = z.rows.filter(m => m.hscroll || m.clip > 0 || !m.navLink || m.primo === 0);
    jj.push(`${lab}: h-scroll/clip/mancanze ${bad.length}/5; fuoco coperto ${z.fuocoTab.coperte}/${z.fuocoTab.soste}`);
    if (bad.length || z.fuocoTab.coperte) { okj = false; jj.push('  ' + JSON.stringify(bad.map(b => [b.comp, b.sw, b.iw, b.clip])) + JSON.stringify(z.fuocoTab.dettagli)); }
  }
  const t = A.A8j[r]['testo200%@375']; const badt = t.rows.filter(m => m.hscroll); jj.push(`testo 200% @375: h-scroll ${badt.length}/5 ${JSON.stringify(t.rows.map(m => m.sw))}`); if (badt.length) okj = false;
  d.A8j = { ok: okj, txt: jj.join(' | '), ko: [] };
}
const r0 = dirs[0];
if (r0) {
  const e = A.A8e[r0]['1280'], gr = raw[`r${r0}|375x812|grafo-wiki|fine`];
  const hg = gr ? (gr.paneScroll ? Math.max(...gr.paneH) : gr.sh) : null;
  const d4 = get(r0, '320x568', 'plancia', 'fine');
  const nd = v => (v === null || v === undefined || Number.isNaN(v)) ? 'n/d' : v;
  det[r0].margini = `A8e a 1280: mediana ${nd(e && e.mediana)} (soglia 45-85; distanza dal limite alto ${e && e.mediana != null ? 85 - e.mediana : 'n/d'}, dal basso ${e && e.mediana != null ? e.mediana - 45 : 'n/d'}); A8h Grafo 375x812: ${nd(hg)} su 3000 (distanza ${hg != null ? 3000 - hg : 'n/d'}); A8d Plancia 320x568: primo contenuto a top=${nd(d4 && d4.primoTop)} su 568 (accettato)`;
}
const crit = ['A8a','A8b','A8c','A8d','A8e','A8f','A8g','A8h','A8i','A8j'];
console.log(`bersaglio ${R.bersaglio} · stato ${R.stato} · ${R.url}`);
console.log('| criterio | esito |');
for (const k of crit) console.log(`| ${k} | ` + dirs.map(r => (det[r][k].ok ? 'OK ' : 'NO ') + det[r][k].txt.slice(0, 110)).join(' | ') + ' |');
console.log('\nDETTAGLI');
for (const k of crit) for (const r of dirs) { const x = det[r][k]; console.log(`${k} ${x.ok ? 'OK' : 'NO'}: ${x.txt}`); if (x.ko && x.ko.length) console.log('   ko:', JSON.stringify(x.ko)); }
if (r0) console.log('\nMARGINI ' + det[r0].margini);
if (R.senzaDataPronto) console.log('NOTA: la pagina non espone data-pronto (attesa saltata)');
if (R.nomiNodiNonLeggibili) console.log('NOTA: nomi dei nodi non leggibili: il tocco sulla mappa non e verificabile');
if (R.erroriPagina) console.log('ERRORI PAGINA', R.erroriPagina.slice(0, 5));
