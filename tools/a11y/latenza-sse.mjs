/**
 * latenza-sse.mjs — misura, in un browser vero, quanto passa da un evento scritto nell'event
 * store a quando compare nel DOM della plancia.
 *
 * Uso:  node tools/a11y/latenza-sse.mjs <porta> [opzioni]
 *   --codice=<cartella>   codice della plancia da servire (predefinito: questo repo). Serve a
 *                         misurare anche una versione precedente (polling a 5 s).
 *   --serie=N             numero di serie (predefinito 3)
 *   --eventi=N            eventi per serie (predefinito 20)
 *   --avvio=N             eventi di avvio, misurati e riportati come serie 0 ma fuori dalle serie
 *                         della soglia (predefinito 0). Dopo la connessione di un client i primi
 *                         eventi di tokens e cost_alert arrivano su una cadenza di ~1 s, non subito
 *   --pannelli=a,b,c      cosa si misura: eventi, tokens, cost (predefinito: tutti e tre)
 *   --passo-ms=N          distanza minima fra due scritture (predefinito 1200: il rilettore di
 *                         tokens e cost_alert non rilegge piu' di una volta al secondo)
 *   --scadenza-ms=N       dopo quanto un evento non arrivato conta come perso (predefinito 10000)
 *   --canale              attende anche html[data-canale="connesso"] (la build col canale SSE)
 *
 * Radice SINTETICA: la crea lo script in una cartella temporanea, con un marcatore, e la
 * rimuove alla fine. Rifiuta di scrivere in una cartella che sia (o contenga) la radice del repo
 * o che non porti il marcatore: l'event store reale non si tocca mai (mutarebbe lo stato della
 * factory). Nella radice stanno due strumenti finti (`show-session-tokens.py`, `cost_alert.py`)
 * che contano le righe dell'event store: i collettori `tokens` e `cost_alert` sono quelli veri,
 * con i loro `refresh_seconds` (30 e 60), e leggono il valore da questi.
 *
 * Misura: il tempo e' preso dall'orologio di sistema (Date.now() nel processo node e nella
 * pagina: stessa macchina, stesso orologio). Parte appena prima della scrittura sul file e si
 * ferma quando il valore compare nel DOM (`dom`) e due fotogrammi dopo (`schermo`, la cifra
 * usata). Nessuna attesa fissa come misura: si aspetta il segnale della pagina.
 *
 * Stampa un JSON {radice, codice, serie:[{serie, pannello, n, max, p95, mediana, minimo,
 * latenze, latenze_dom, persi, load_inizio, load_fine}]}; esce 0 se la misura e' stata fatta, 2 se manca
 * Playwright. La soglia (1000 ms) la giudica il test, non lo script.
 */
import { spawn } from 'node:child_process';
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir, loadavg } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

let chromium;
try { ({ chromium } = await import('playwright')); }
catch {
  const base = process.env.A11Y_PLAYWRIGHT_DIR;
  if (!base) { console.error('playwright non risolvibile: imposta A11Y_PLAYWRIGHT_DIR'); process.exit(2); }
  ({ chromium } = await import(pathToFileURL(resolve(base, 'node_modules/playwright/index.mjs')).href));
}

const args = process.argv.slice(2);
const porta = args.find((a) => /^\d+$/.test(a));
if (!porta) { console.error('uso: node latenza-sse.mjs <porta> [opzioni]'); process.exit(2); }
const opz = (nome, def) => {
  const a = args.find((x) => x.startsWith(`--${nome}=`));
  return a ? a.slice(nome.length + 3) : def;
};
const REPO = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const codice = resolve(opz('codice', REPO));
const SERIE = Number(opz('serie', 3));
const AVVIO = Number(opz('avvio', 0));
const EVENTI = Number(opz('eventi', 20));
const PANNELLI = opz('pannelli', 'eventi,tokens,cost').split(',');
const PASSO_MS = Number(opz('passo-ms', 1200));
const SCADENZA_MS = Number(opz('scadenza-ms', 10000));
const CON_CANALE = args.includes('--canale');
const MARCATORE = '.radice-sintetica';

// ── la radice sintetica ──────────────────────────────────────────────────────────────────
const radice = mkdtempSync(join(tmpdir(), 'latenza-sse-'));
if (radice === REPO || REPO.startsWith(radice + '/') || radice.startsWith(REPO + '/')) {
  console.error('la radice sintetica coincide con la radice del repo: rifiutata'); process.exit(2);
}
writeFileSync(join(radice, MARCATORE), 'radice sintetica per la misura della latenza\n');
writeFileSync(join(radice, 'factory.config.yaml'), "pattern_version: '2.48'\n");
mkdirSync(join(radice, 'analytics/events'), { recursive: true });
mkdirSync(join(radice, 'tools/analytics'), { recursive: true });
const STORE = join(radice, 'analytics/events/2026-11.jsonl');
const RIGHE = "import json,pathlib\nn=len(pathlib.Path(__file__).resolve().parents[2].joinpath('analytics/events/2026-11.jsonl').read_text().splitlines())\n";
writeFileSync(join(radice, 'tools/analytics/show-session-tokens.py'), RIGHE +
  'print(json.dumps({"disponibile":True,"input":n,"output":1,"cost_usd":0.5,"cache_savings_usd":0.1}))\n');
writeFileSync(join(radice, 'tools/analytics/cost_alert.py'), RIGHE +
  'print(json.dumps({"enabled":True,"results":[{"period":"session","cost_usd":n,"threshold_usd":1000,"ratio":n/1000,"breached":False,"action":"avvisa"}],"pending":0,"notes":[]}))\n');

let totale = 0;   // righe nell'event store
function scrivi() {
  if (!existsSync(join(radice, MARCATORE)) || !STORE.startsWith(radice)) throw new Error('radice non sintetica');
  totale += 1;
  const t = new Date(Date.UTC(2026, 10, 23, 10, Math.floor(totale / 60), totale % 60)).toISOString().replace('.000', '');
  const riga = JSON.stringify({ ts: t, task_id: `T-${totale}`, actor_id: 'prova', state: 'finished' }) + '\n';
  const t0 = Date.now();
  appendFileSync(STORE, riga);
  return { n: totale, t0 };
}
scrivi();  // il primo evento, presente all'avvio

// ── il server ────────────────────────────────────────────────────────────────────────────
const LANCIATORE = `
import sys
from dataclasses import replace
from pathlib import Path
codice = Path(sys.argv[1]); sys.path.insert(0, str(codice))
from visual.config import load
from visual.server import build
server, _ = build(Path(sys.argv[2]), replace(load(codice), enabled=True, port=int(sys.argv[3])))
print("pronto", flush=True)
server.serve_forever()
`;
let server = null;
function avviaServer() {
  server = spawn('python3', ['-c', LANCIATORE, codice, radice, porta], { cwd: codice, stdio: ['ignore', 'pipe', 'inherit'] });
  return new Promise((ok, ko) => {
    const t = setTimeout(() => ko(new Error('server non partito')), 30000);
    server.stdout.on('data', (d) => { if (String(d).includes('pronto')) { clearTimeout(t); ok(); } });
    server.on('exit', (c) => ko(new Error(`server uscito (${c})`)));
  });
}
function fermaServer() {
  return new Promise((ok) => {
    if (!server) return ok();
    const s = server; server = null;
    s.removeAllListeners('exit');
    s.once('exit', ok);
    s.kill('SIGKILL');
  });
}

// ── nella pagina: il primo istante in cui ogni valore e' nel DOM ──────────────────────────
function osservatore() {
  window.__visti = {};
  const tieni = (chiave) => {
    if (window.__visti[chiave]) return;
    const rec = { dom: Date.now(), schermo: null };
    window.__visti[chiave] = rec;
    requestAnimationFrame(() => requestAnimationFrame(() => { rec.schermo = Date.now(); }));
  };
  // Dal TSK-1250 i riquadri delle fonti non ci sono piu': gli eventi (una tabella) stanno nei «Valori
  // letti» della riga `events` del settore Stato dei dati; token e costo (scalari) nel settore Costi.
  // `textContent` e non `innerText`: il settore puo' essere nascosto, il valore e' comunque nel DOM.
  const scansiona = () => {
    const ev = document.querySelector('#pannello-stato .stato-riga[data-fonte="events"]');
    if (ev) for (const td of ev.querySelectorAll('td')) {
      const m = /^T-(\d+)$/.exec(td.textContent.trim());
      if (m) tieni(`eventi:${m[1]}`);
    }
    // Token e costo si leggono nel settore Costi, che li disegna dal canale. `textContent` e non `innerText`:
    // il settore puo' essere nascosto, il valore e' comunque nel DOM.
    const costi = (document.getElementById('pannello-costi') || {}).textContent || '';
    for (const m of costi.matchAll(/Token in ingresso\D{0,40}?(\d+)/g)) tieni(`tokens:${m[1]}`);
    for (const m of costi.matchAll(/(\d+)(?:[.,]\d+)?\s*USD/g)) tieni(`cost:${m[1]}`);
  };
  new MutationObserver(scansiona).observe(document, { subtree: true, childList: true, characterData: true, attributes: true });
  scansiona();
}

const p95 = (v) => v[Math.ceil(0.95 * v.length) - 1];
const mediana = (v) => (v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2);
const load = () => Number(loadavg()[0].toFixed(2));
const dorme = (ms) => new Promise((r) => setTimeout(r, ms));

const risultato = { radice, codice, canale: CON_CANALE, passo_ms: PASSO_MS, scadenza_ms: SCADENZA_MS, serie: [] };
let browser;
try {
  await avviaServer();
  browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  await page.addInitScript(osservatore);
  await page.goto(`http://127.0.0.1:${porta}/`);
  await page.waitForSelector('html[data-pronto]', { timeout: 30000 });
  if (CON_CANALE) await page.waitForSelector('html[data-canale="connesso"]', { timeout: 30000 });
  // I «Valori letti» sono <details> chiusi (TSK-1250): si aprono come farebbe chi li guarda; l'apertura la
  // ricorda il settore.
  await page.waitForSelector('#pannello-stato details.stato-valori', { state: 'attached', timeout: 30000 });
  await page.evaluate(() => document.querySelectorAll('#pannello-stato details.stato-valori').forEach((d) => { d.open = true; }));
  // il valore iniziale deve essere gia' a schermo: da qui in poi si misura solo il nuovo
  await page.waitForFunction((c) => !!window.__visti['eventi:1'] && !!window.__visti['tokens:1'] && !!window.__visti['cost:1'], null, { timeout: 30000 });

  // `ultima` vive fra le serie: la prima scrittura di una serie rispetta il passo dall'ultima della
  // precedente (e dalla lettura iniziale), altrimenti si misura la coda a raffica e non l'evento singolo.
  let ultima = Date.now();
  const chiavi = { eventi: 'eventi', tokens: 'tokens', cost: 'cost' };
  for (let s = AVVIO ? 0 : 1; s <= SERIE; s += 1) {
    const latenze = Object.fromEntries(PANNELLI.map((p) => [p, []]));
    const latenzeDom = Object.fromEntries(PANNELLI.map((p) => [p, []]));
    const persi = Object.fromEntries(PANNELLI.map((p) => [p, 0]));
    const loadInizio = load();
    const quanti = s === 0 ? AVVIO : EVENTI;
    for (let i = 0; i < quanti; i += 1) {
      const attesa = ultima + PASSO_MS - Date.now();
      if (attesa > 0) await dorme(attesa);
      const { n, t0 } = scrivi();
      ultima = t0;
      for (const pann of PANNELLI) {
        const chiave = `${chiavi[pann]}:${n}`;
        try {
          await page.waitForFunction(([k]) => !!window.__visti[k] && window.__visti[k].schermo !== null, [chiave], { timeout: SCADENZA_MS, polling: 'raf' });
          const rec = await page.evaluate((k) => window.__visti[k], chiave);
          latenze[pann].push(rec.schermo - t0);
          latenzeDom[pann].push(rec.dom - t0);
        } catch { persi[pann] += 1; latenze[pann].push(Infinity); }
      }
    }
    const loadFine = load();
    for (const pann of PANNELLI) {
      const v = [...latenze[pann]].sort((a, b) => a - b);
      risultato.serie.push({ serie: s, pannello: pann, n: v.length, max: v[v.length - 1], p95: p95(v),
        mediana: mediana(v), minimo: v[0], persi: persi[pann], latenze: latenze[pann], latenze_dom: latenzeDom[pann],
        load_inizio: loadInizio, load_fine: loadFine });
    }
  }
} finally {
  if (browser) await browser.close();
  await fermaServer();
  rmSync(radice, { recursive: true, force: true });
}
console.log(JSON.stringify(risultato, (k, v) => (v === Infinity ? 'perso' : v)));
