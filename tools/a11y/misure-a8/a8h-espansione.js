/* A8h dopo l'espansione (US-456 AC11): altezza del pannello piu' alto e della pagina dopo aver aperto gruppi e liste.
   Uso: node a8h-espansione.js --url=<base> [--stato=<nome>] [--out=<file.json>]
   Per Flusso degli agenti, Stato dei dati e Reparti, a 1280x800 e a 375x812: misura nello stato iniziale, poi apre
   ogni <details> del compartimento e preme ogni controllo con aria-expanded="false" (fuori dal cassetto), finche'
   non ne restano o per 5 giri; nei Reparti sceglie anche ogni reparto dell'elenco e tiene il dettaglio piu' alto.
   Soglie A8h (US-451 AC11-AC12): pannello piu' alto <= 2000 a 1280x800; pagina <= 3000 a 375x812.
   --mut=gruppo (prova che la sonda vede un'espansione): a pagina pronta aggiunge nel primo pannello un <details>
   chiuso con 3000 px di contenuto; «dopo» deve superare «prima» di circa 3000 px, «prima» no. */
'use strict';
const fs = require('fs');
const { chromium } = require('playwright');
const arg = {}; process.argv.slice(2).forEach(x => { const m = /^--([^=]+)=(.*)$/.exec(x); if (m) arg[m[1]] = m[2]; });
if (!arg.url) throw new Error('manca --url=<base>');
const BASE = arg.url.replace(/([^/])$/, '$1/');
const COMP = ['flusso-agenti', 'stato-dati', 'reparti'];
const VP = [[1280, 800], [375, 812]];
const out = { url: BASE, stato: arg.stato || null, mut: arg.mut || null, celle: [] };

async function fermo(p) {
  let prec = null, uguali = 0;
  for (let i = 0; i < 50 && uguali < 2; i++) {
    const f = await p.evaluate(() => { const c = document.querySelector('.cmpt:not([hidden])'); return c ? c.innerHTML.length : 0; });
    uguali = f === prec ? uguali + 1 : 0; prec = f; await p.waitForTimeout(300);
  }
  return uguali >= 2;
}
const altezze = p => p.evaluate(() => {
  const pn = [...document.querySelectorAll('.cmpt:not([hidden]) .pannello')].filter(e => e.getBoundingClientRect().height > 0);
  return { pannelli: pn.map(e => e.scrollHeight), pagina: document.documentElement.scrollHeight };
});
// Apre gruppi e liste e legge l'altezza subito dopo (prima di un ridisegno) e a compartimento fermo: vale il massimo.
let picco = { pannelli: [], pagina: 0 };
const unisci = (a, b) => ({ pannelli: a.pannelli.map((v, j) => Math.max(v, b.pannelli[j] || 0)).concat(b.pannelli.slice(a.pannelli.length)), pagina: Math.max(a.pagina, b.pagina) });
async function espandi(p) {
  let premuti = 0;
  for (let giro = 0; giro < 5; giro++) {
    const r = await p.evaluate(() => {
      const c = document.querySelector('.cmpt:not([hidden])'); if (!c) return { k: 0 }; let k = 0;
      c.querySelectorAll('details:not([open])').forEach(d => { d.open = true; k++; });
      c.querySelectorAll('[aria-expanded="false"]').forEach(b => { if (!b.closest('#nav, dialog')) { b.click(); k++; } });
      const pn = [...c.querySelectorAll('.pannello')].filter(e => e.getBoundingClientRect().height > 0);
      return { k, a: { pannelli: pn.map(e => e.scrollHeight), pagina: document.documentElement.scrollHeight } };
    });
    if (r.a) picco = unisci(picco, r.a);
    premuti += r.k; if (!r.k) break; await fermo(p); picco = unisci(picco, await altezze(p));
  }
  return premuti;
}
(async () => {
  const b = await chromium.launch();
  for (const [w, h] of VP) for (const comp of COMP) {
    const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 }); const p = await c.newPage();
    await p.goto(BASE + '#' + comp);
    await p.waitForFunction(() => document.documentElement.hasAttribute('data-pronto'), null, { timeout: 8000 }).catch(() => {});
    const fermoIniz = await fermo(p);
    if (arg.mut === 'gruppo') await p.evaluate(() => { const pn = document.querySelector('.cmpt:not([hidden]) .pannello');
      if (pn) pn.insertAdjacentHTML('beforeend', '<details data-mut><summary>mut</summary><div style="height:3000px"></div></details>'); });
    const prima = await altezze(p);
    picco = { pannelli: [], pagina: 0 };
    const premuti = await espandi(p);
    let dopo = unisci(picco, await altezze(p)), reparti = null;
    if (comp === 'reparti') {
      const n = await p.locator('.cmpt:not([hidden]) button.rc-it').count();
      reparti = { scelti: 0 };
      for (let i = 0; i < n; i++) {
        await p.locator('.cmpt:not([hidden]) button.rc-it').nth(i).click().catch(() => {});
        await fermo(p); picco = { pannelli: [], pagina: 0 }; await espandi(p); reparti.scelti++;
        const a = unisci(picco, await altezze(p));
        if (Math.max(0, ...a.pannelli) > Math.max(0, ...dopo.pannelli) || a.pagina > dopo.pagina)
          dopo = { pannelli: a.pannelli.map((v, j) => Math.max(v, dopo.pannelli[j] || 0)), pagina: Math.max(a.pagina, dopo.pagina) };
      }
    }
    const misura = w >= 1024 ? 'pannello piu\' alto' : 'pagina', soglia = w >= 1024 ? 2000 : 3000;
    const val = x => (w >= 1024 ? Math.max(0, ...x.pannelli) : x.pagina);
    out.celle.push({ vp: `${w}x${h}`, comp, misura, soglia, prima: val(prima), dopo: val(dopo), margine: soglia - val(dopo),
      esito: val(dopo) <= soglia ? 'pass' : 'fail', premuti, reparti, fermoIniz, grezzi: { prima, dopo } });
    await c.close();
  }
  await b.close();
  const txt = out.celle.map(r => `${r.vp}\t${r.comp}\t${r.misura}\tprima ${r.prima}\tdopo ${r.dopo}\tsoglia ${r.soglia}\tmargine ${r.margine}\t${r.esito}\tespansi ${r.premuti}${r.reparti ? ' reparti ' + r.reparti.scelti : ''}`).join('\n');
  console.log(txt);
  if (arg.out) fs.writeFileSync(arg.out, JSON.stringify(out, null, 1));
})();
