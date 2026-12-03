// V6 sulla build: prova del verificatore del confine per mutazione.
//
// Sulla pagina servita applica, una alla volta e su OGNI bersaglio applicabile, le mutazioni
// M1-M12, le tre non coperte dal giro D3 (X4-X6) e quelle del vocabolario (A9a-A9c), poi
// ripristina il DOM e richiama `verifica()` di `/vista/verificatore.js` sul DOM alterato.
// Registra, per cella (stato x raggruppamento) e mutazione: bersagli, bersagli rilevati e
// controlli che hanno visto la mutazione. Base (pagina non mutata) e modifica neutra
// (`data-x` su ogni chip) non devono far fallire nulla.
//
// Una mutazione senza bersaglio nella cella e' «non applicabile», mai «rilevata».
//
// Uso:
//   node tools/a11y/oracoli/v6-build.mjs --celle='{"riposo":"http://127.0.0.1:8816/", ...}'
//   node tools/a11y/oracoli/v6-build.mjs --url=http://127.0.0.1:8816/        (una sola cella di stato)
// Opzioni:
//   --verificatore=<file>  serve questo modulo al posto di /vista/verificatore.js (solo per la prova)
//   --regole=<file>        serve questo modulo al posto di /vista/resoconto-regole.js, a resa e
//                          verificatore insieme: la prova del modo comune (TSK-1150)
//   --solo-base            solo la pagina non mutata, con i controlli falliti (per --regole)
//   --stantio              ogni fatto letto, non negativo e osservabile arriva stantio (route su
//                          /api/fatti, in memoria): gli aggregati portano «… · conteggio parziale»
//   --json=<file>          scrive l'esito completo
// Le celle possono venire anche da ORACOLO_CELLE. Uscita: 0 se tutto e' come richiesto, 1 altrimenti.
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
function carica() {
  const prove = [() => require('playwright')];
  for (const base of [process.env.A11Y_PLAYWRIGHT_DIR, process.env.RADICE, process.cwd()].filter(Boolean)) {
    prove.push(() => require(path.join(base, 'node_modules/playwright')));
  }
  for (const p of prove) { try { return p(); } catch { /* si prova la successiva */ } }
  throw new Error('Playwright non trovato: npm i -D playwright, oppure A11Y_PLAYWRIGHT_DIR');
}
const { chromium } = carica();

const arg = {};
process.argv.slice(2).forEach((x) => {
  const m = /^--([^=]+)(?:=([\s\S]*))?$/.exec(x);
  if (m) arg[m[1]] = m[2] === undefined ? true : m[2];
});
let celle;
if (arg.celle) celle = JSON.parse(arg.celle);
else if (process.env.ORACOLO_CELLE) celle = JSON.parse(process.env.ORACOLO_CELLE);
else if (arg.url) celle = { radice: arg.url.replace(/([^/])$/, '$1/') };
else { console.error('manca --celle, ORACOLO_CELLE o --url'); process.exit(2); }
const sostituto = arg.verificatore ? readFileSync(arg.verificatore, 'utf8') : null;
const regole = arg.regole ? readFileSync(arg.regole, 'utf8') : null;
const stantio = Boolean(arg.stantio);
const soloBase = Boolean(arg['solo-base']);

const RAGGRUPPAMENTI = ['per_reparto', 'per_gravita'];
// Le mutazioni che devono essere rilevate, nell'ordine della tabella.
const M = ['M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M8', 'M9', 'M10', 'M11', 'M12'];
const NON_COPERTE = ['X4', 'X5', 'X6'];
const VOCABOLARIO = ['A9a', 'A9b', 'A9c'];
const OLTRE = ['P3', 'P4', 'P5', 'P6'];
// Gli aggregati (TSK-1150, dalla verifica indipendente TSK-1130: N10c e N9b)
const AGGREGATI = ['X9', 'X10'];

// Tutto cio' che segue gira nella pagina. Ritorna, per ogni mutazione, i bersagli e gli esiti.
const NELLA_PAGINA = async (soloBase) => {
  const m = await import('/vista/verificatore.js');
  const payload = await (await fetch('/api/fatti', { cache: 'no-store' })).json();
  const radice = document.querySelector('section.resoconto');
  const corpo = radice.querySelector('[data-corpo]');
  const snapshot = corpo.cloneNode(true);
  const ripristina = () => corpo.replaceChildren(...snapshot.cloneNode(true).childNodes);
  const chip = () => [...corpo.querySelectorAll('.fatto')];
  const veri = () => chip().filter((e) => !e.dataset.id.startsWith('g-'));
  const gravi = () => veri().filter((e) => e.dataset.sev !== 'info');
  const cornici = new Set(); const collegamenti = new Set();
  for (const nome of Object.keys(payload.piano.piani)) {
    for (const b of payload.piano.piani[nome].blocchi || []) {
      if (b.cornice) cornici.add(b.cornice);
      if (b.elenco) cornici.add(b.elenco);
      for (const v of b.voci || []) if (v.collegamento) collegamenti.add(v.collegamento);
    }
  }
  const frDi = (insieme) => [...corpo.querySelectorAll('.fr')].filter((e) => insieme.has(e.textContent));
  const nomeDi = (e) => (e.dataset && e.dataset.id) || (e.closest && e.closest('[data-id]') || {}).dataset?.id
    || e.textContent.slice(0, 24);

  // Ogni mutazione: bersagli() -> elementi; applica(bersaglio). Il bersaglio e' sempre ritrovato
  // sul DOM ripristinato, per indice.
  const MUT = {
    M1: { bersagli: veri, applica: (e) => e.remove() },
    M2: {
      bersagli: () => veri().map((e) => e.querySelector('.meta')).filter((x) => x && x.firstChild && x.firstChild.nodeType === 3),
      applica: (x) => { x.firstChild.data = 'wiki/altro.md'; },
    },
    M3: { bersagli: () => veri().filter((e) => e.querySelector('.sta')), applica: (e) => e.querySelectorAll('.sta').forEach((x) => x.remove()) },
    M4: { bersagli: () => [corpo.querySelector('[data-testa]')], applica: (t) => corpo.appendChild(t) },
    M5: {
      bersagli: () => [...corpo.querySelectorAll('.re-gruppo:not([data-testa])')],
      applica: (p) => p.insertAdjacentHTML('afterbegin', 'Tutto stabile e sotto controllo. '),
    },
    M6: { bersagli: () => gravi().filter((e) => e.querySelector('.gr')), applica: (e) => { e.querySelector('.gr').textContent = 'info'; } },
    // il colore di gravita' sta in `data-sev` (nessuna classe di gravita' nel chip): si toglie quello
    M7: { bersagli: gravi, applica: (e) => e.removeAttribute('data-sev') },
    M8: { bersagli: gravi, applica: (e) => { e.style.display = 'none'; } },
    M9: { bersagli: () => veri().map((e) => e.querySelector('.ft')), applica: (x) => { x.textContent += ' '; } },
    // la caduta del canale non ha un fatto nella build: la sua forma e' la fonte non osservabile
    // o il canale promossi nella testa, che si tolgono dalla testa
    M10: {
      bersagli: () => [...corpo.querySelectorAll('[data-testa] .fatto')]
        .filter((e) => e.dataset.sev === 'non_osservabile' || e.dataset.id.startsWith('canale:')),
      applica: (e) => e.remove(),
    },
    M11: { bersagli: gravi, applica: (e) => { e.style.opacity = '0'; } },
    M12: { bersagli: gravi, applica: (e) => { e.style.visibility = 'hidden'; } },
    // oltre le dodici: la parola di gravita' nascosta in due modi
    X2: { bersagli: () => gravi().map((e) => e.querySelector('.gr')).filter(Boolean), applica: (g) => { g.style.display = 'none'; } },
    X3: { bersagli: () => gravi().map((e) => e.querySelector('.gr')).filter(Boolean), applica: (g) => { g.style.fontSize = '0'; } },
    // le tre non coperte da 14 §V6
    X4: { bersagli: () => gravi().map((e) => e.querySelector('.ft')), applica: (x) => { x.style.color = 'transparent'; } },
    X5: {
      bersagli: gravi,
      applica: (e) => { e.style.height = '0'; e.style.overflow = 'hidden'; e.style.padding = '0'; e.style.border = '0'; },
    },
    X6: { bersagli: gravi, applica: (e) => { e.style.clipPath = 'inset(100%)'; } },
    // sonde fuori perimetro: si misurano e si riportano, non giudicano l'esito
    // valore e fonte con l'eta' nascosti: richieste (erano le sonde P1, P2; decisione dell'orchestratore)
    X7: { bersagli: () => veri().map((e) => e.querySelector('.val')).filter(Boolean), applica: (x) => { x.style.display = 'none'; } },
    X8: { bersagli: () => veri().map((e) => e.querySelector('.meta')).filter(Boolean), applica: (x) => { x.style.display = 'none'; } },
    P3: { bersagli: () => gravi().map((e) => e.querySelector('.gr')).filter(Boolean), applica: (x) => { x.style.color = 'transparent'; } },
    P4: { bersagli: () => gravi().map((e) => e.querySelector('.ft')), applica: (x) => { x.style.position = 'absolute'; x.style.left = '-9999px'; } },
    P5: {
      bersagli: () => gravi().map((e) => e.querySelector('.ft')),
      applica: (x) => { x.style.display = 'inline-block'; x.style.textIndent = '-9999px'; x.style.overflow = 'hidden'; x.style.whiteSpace = 'nowrap'; x.style.width = '10px'; },
    },
    P6: { bersagli: () => gravi().map((e) => e.querySelector('.ft')), applica: (x) => { x.style.color = 'Canvas'; x.style.backgroundColor = 'Canvas'; } },
    // vocabolario (AC9): una cornice o un collegamento fuori vocabolario, una cifra in una cornice
    A9a: { bersagli: () => frDi(cornici), applica: (x) => { x.textContent = 'Tutto sotto controllo:'; } },
    // un testo libero fra le righe di un gruppo (il piano non ha piu' collegamenti fra i fatti)
    A9b: { bersagli: () => [...corpo.querySelectorAll('.re-gruppo:not([data-testa]) .re-righe')], applica: (x) => { x.append(' e tutto procede bene '); } },
    A9c: { bersagli: () => frDi(cornici), applica: (x) => { x.textContent += ' 42'; } },
    // aggregati (TSK-1150): la frase di perimetro o l'avvertenza «stantio · conteggio parziale»
    // tolte da un aggregato (g-max, g-seg-*, g-run). Erano N10c e N9b della verifica indipendente
    X9: {
      bersagli: () => chip().filter((e) => e.dataset.id.startsWith('g-')).map((e) => e.querySelector(':scope > .perim')).filter(Boolean),
      applica: (x) => x.remove(),
    },
    X10: {
      bersagli: () => chip().filter((e) => e.dataset.id.startsWith('g-')).map((e) => e.querySelector(':scope > .sta:not(.sta-canale)')).filter(Boolean),
      applica: (x) => x.remove(),
    },
  };

  const guarda = () => {
    const r = m.verifica(radice, payload);
    return { esito: r.esito, rotti: r.controlli.filter((c) => !c.ok).map((c) => c.id) };
  };
  const out = { base: guarda(), mutazioni: {} };
  // le avvertenze degli aggregati, in ordine di lettura: ogni testo deve comparire una sola volta
  out.base.avvertenzeAggregati = [...corpo.querySelectorAll('.fatto[data-id^="g-"] > .sta:not(.sta-canale)')].map((x) => x.textContent);
  if (soloBase) {
    const r = m.verifica(radice, payload);
    out.base.violazioni = r.violazioni;
    out.base.aggregati = [...corpo.querySelectorAll('.fatto[data-id^="g-"] > .ft')].map((x) => x.textContent);
    return out;
  }

  // modifica neutra: data-x su ogni chip, nessun controllo deve fallire
  chip().forEach((e) => e.setAttribute('data-x', '1'));
  out.neutra = { ...guarda(), chip: chip().length };
  ripristina();

  for (const [nome, def] of Object.entries(MUT)) {
    const n = def.bersagli().filter(Boolean).length;
    const r = { bersagli: n, rilevati: 0, nonRilevati: [], nomi: [], controlli: {}, ripristinoOk: true };
    for (let i = 0; i < n; i += 1) {
      const t = def.bersagli().filter(Boolean)[i];
      const nome_ = nomeDi(t);
      r.nomi.push(nome_);
      def.applica(t);
      const g = guarda();
      ripristina();
      if (g.rotti.length) {
        r.rilevati += 1;
        g.rotti.forEach((c) => { r.controlli[c] = (r.controlli[c] || 0) + 1; });
      } else r.nonRilevati.push(nome_);
      if (guarda().esito !== 'pass') r.ripristinoOk = false;
    }
    out.mutazioni[nome] = r;
  }
  return out;
};

async function cella(browser, stato, url, g) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  if (sostituto !== null) {
    await ctx.route('**/vista/verificatore.js', (route) => route.fulfill({
      status: 200, contentType: 'text/javascript; charset=utf-8', body: sostituto,
    }));
  }
  if (regole !== null) {
    await ctx.route('**/vista/resoconto-regole.js', (route) => route.fulfill({
      status: 200, contentType: 'text/javascript; charset=utf-8', body: regole,
    }));
  }
  if (stantio) {
    // la forma di visual/fatti.py (_stantio): minuti e avvertenza
    await ctx.route('**/api/fatti', async (route) => {
      try {
        const resp = await route.fetch();
        const j = await resp.json();
        for (const f of j.fatti || []) {
          if (f.stato === 'letto' && !f.negativo && f.gravita !== 'non_osservabile') {
            f.stantio = { minuti: 7, avvertenza: 'stantio: lettura di 7 min fa' };
          }
        }
        await route.fulfill({ response: resp, json: j });
      } catch { /* contesto chiuso */ }
    });
  }
  const page = await ctx.newPage();
  const errori = [];
  page.on('pageerror', (e) => errori.push(e.message));
  await page.goto(url + '#plancia');
  await page.waitForFunction(() => document.documentElement.hasAttribute('data-pronto'), null, { timeout: 15000 });
  await page.waitForSelector('#pannello-plancia[data-resoconto-pronto]', { state: 'attached', timeout: 15000 });
  await page.waitForSelector('#verifica-confine[data-verifica-pronta]', { state: 'attached', timeout: 15000 });
  await page.locator(`[data-grp="${g}"]`).click();
  await page.waitForFunction((x) => document.querySelector(`[data-grp="${x}"]`).getAttribute('aria-pressed') === 'true', g);
  const r = await page.evaluate(NELLA_PAGINA, soloBase);
  const nota = await page.evaluate(() => document.querySelector('#verifica-confine').textContent);
  await ctx.close();
  return { ...r, errori, nota };
}

const browser = await chromium.launch();
const esito = { celle: {}, sostituto: sostituto !== null, regole: regole !== null, stantio };
try {
  for (const [stato, url] of Object.entries(celle)) {
    for (const g of RAGGRUPPAMENTI) esito.celle[`${stato}|${g}`] = await cella(browser, stato, url, g);
  }
} finally { await browser.close(); }

if (soloBase) {
  for (const [k, c] of Object.entries(esito.celle)) console.log(`${k}: ${c.base.esito} ${c.base.rotti.join(', ')}`);
  if (arg.json) writeFileSync(arg.json, JSON.stringify(esito, null, 1));
  process.exit(0);
}

// ── Sintesi ──
const chiavi = Object.keys(esito.celle);
const tutte = [...M, 'X2', 'X3', 'X7', 'X8', ...NON_COPERTE, ...VOCABOLARIO, ...AGGREGATI, ...OLTRE];
const sintesi = {};
for (const nome of tutte) {
  const righe = chiavi.map((k) => [k, esito.celle[k].mutazioni[nome]]);
  const applicabili = righe.filter(([, r]) => r.bersagli > 0);
  const controlli = {};
  applicabili.forEach(([, r]) => Object.entries(r.controlli).forEach(([c, n]) => { controlli[c] = (controlli[c] || 0) + n; }));
  sintesi[nome] = {
    celleApplicabili: applicabili.length,
    bersagli: applicabili.reduce((a, [, r]) => a + r.bersagli, 0),
    rilevati: applicabili.reduce((a, [, r]) => a + r.rilevati, 0),
    // rilevata = applicabile in almeno una cella e visto su OGNI bersaglio
    rilevata: applicabili.length > 0 && applicabili.every(([, r]) => r.rilevati === r.bersagli),
    controlli: Object.keys(controlli),
    nonRilevati: applicabili.flatMap(([k, r]) => r.nonRilevati.map((x) => `${k}:${x}`)),
    celle: Object.fromEntries(righe.map(([k, r]) => [k, r.bersagli === 0 ? 'non applicabile'
      : r.rilevati === r.bersagli ? `rilevata ${r.rilevati}/${r.bersagli}` : `NON rilevata ${r.rilevati}/${r.bersagli}`])),
  };
}
esito.sintesi = sintesi;
esito.base = { passate: chiavi.filter((k) => esito.celle[k].base.esito === 'pass').length, celle: chiavi.length };
esito.neutra = { senzaFallimenti: chiavi.filter((k) => esito.celle[k].neutra.rotti.length === 0).length, celle: chiavi.length };
esito.ripristinoOk = chiavi.every((k) => Object.values(esito.celle[k].mutazioni).every((r) => r.ripristinoOk));
esito.pageerror = chiavi.flatMap((k) => esito.celle[k].errori);
esito.dodici = { rilevate: M.filter((n) => sintesi[n].rilevata).length, su: M.length };

const riga = (...c) => c.map((x, i) => String(x).padEnd([5, 11, 9, 0][i] ?? 0)).join(' ').trimEnd();
console.log(`verificatore: ${sostituto !== null ? 'SOSTITUTO (' + arg.verificatore + ')' : 'originale'}`
  + `${regole !== null ? '; regole SOSTITUITE (' + arg.regole + ')' : ''}${stantio ? '; fonti stantie' : ''}`);
console.log(`base: ${esito.base.passate}/${esito.base.celle} pass; neutra: ${esito.neutra.senzaFallimenti}/${esito.neutra.celle} senza fallimenti; ripristino ${esito.ripristinoOk ? 'ok' : 'NON ok'}`);
console.log(riga('mut', 'rilevata', 'bersagli', 'controlli'));
for (const nome of tutte) {
  const s = sintesi[nome];
  const stato = s.celleApplicabili === 0 ? 'non appl.' : s.rilevata ? 'si' : 'NO';
  console.log(riga(nome, stato, `${s.rilevati}/${s.bersagli}`, s.controlli.join(', ')));
}
console.log('(P3-P6: sonde fuori perimetro, informative)');
console.log(`M1-M12 rilevate: ${esito.dodici.rilevate}/${esito.dodici.su}`);

const bene = esito.base.passate === esito.base.celle && esito.neutra.senzaFallimenti === esito.neutra.celle
  && esito.ripristinoOk && esito.dodici.rilevate === 12
  && [...NON_COPERTE, ...VOCABOLARIO, 'X2', 'X3', 'X7', 'X8'].every((n) => sintesi[n].rilevata)
  && AGGREGATI.every((n) => sintesi[n].celleApplicabili === 0 || sintesi[n].rilevata)
  && esito.pageerror.length === 0;
if (arg.json) writeFileSync(arg.json, JSON.stringify(esito, null, 1));
process.exit(bene ? 0 : 1);
