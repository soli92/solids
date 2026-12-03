// Riscontro immediato di «frase presa in carico» e latenza per stadio della review vocale.
//
// Il riscontro: appena un segmento compare (evento `segmento` nella pagina) il sottotitolo mostra
// «ricevuto», PRIMA della trascrizione e dell'esito. Senza, chi parla ripete il comando.
//
// La latenza e' riportata per stadio, mai come un numero solo:
//   trascrizione = t_trascritto - t_ricevuto
//   scelta       = t_scelto - t_trascritto      (solo se la riga porta t_scelto)
//   esecuzione   = t_eseguito - t_scelto        (idem)
// Senza t_scelto restano solo trascrizione e «scelta + esecuzione» insieme, dichiarato `non_separabile`.
// Accanto a ogni misura di tempo c'e' il carico della macchina (`uptime`): un tempo sotto carico alto
// non e' un difetto del codice.
//
// Come modulo: const { installa, segnalaRicevuto, latenze, caricoMacchina, misura } = require('./riscontro.cjs');
// Da riga di comando: node voice/review/riscontro.cjs --misura [--muta=ritardo|assente]
//   stampa un JSON { esito, ricevuto_ms, soglia_ms, carico, ... } con esito pass|fail|non_osservato.
//   node voice/review/riscontro.cjs --latenze '<riga JSON>'  stampa le latenze per stadio.
'use strict';
const os = require('os');
const path = require('path');
const { execSync } = require('child_process');

const SOGLIA_RICEVUTO_MS = 300;
const TETTO_ATTESA_MS = 3000;   // tetto dell'attesa del segnale, non un tempo fisso
const TESTO_RICEVUTO = 'ricevuto';

// Eseguito nella pagina: prepara il sottotitolo e ascolta la comparsa di un segmento.
function nellaPagina(opz) {
  let sub = document.getElementById('__voce-sub');
  if (!sub) {
    sub = document.createElement('div');
    sub.id = '__voce-sub';
    sub.setAttribute('aria-live', 'polite');
    document.documentElement.appendChild(sub);
  }
  sub.textContent = '\u{1F399} in ascolto…';
  window.addEventListener('segmento', (ev) => {
    const mostra = () => {
      sub.textContent = '\u{1F399} ' + (ev.detail && ev.detail.id ? ev.detail.id + ' · ' : '') + opz.testo;
    };
    if (opz.muta === 'assente') return;                  // difetto iniettato: nessun riscontro
    if (opz.muta === 'ritardo') setTimeout(mostra, 800); // difetto iniettato: riscontro tardivo
    else mostra();
  });
}

async function installa(page, muta) {
  await page.evaluate(nellaPagina, { testo: TESTO_RICEVUTO, muta: muta || null });
}

// Emette la comparsa del segmento e attende il SEGNALE (il sottotitolo che cambia), non un tempo.
// Ritorna { ricevuto_ms } = intervallo fra comparsa e riscontro, misurato nella pagina; null se non arriva
// entro il tetto (non osservato).
async function segnalaRicevuto(page, id, tetto = TETTO_ATTESA_MS) {
  return page.evaluate(([i, t, testo]) => new Promise((risolvi) => {
    const sub = document.getElementById('__voce-sub');
    const t0 = performance.now();
    let tm = null;
    const obs = new MutationObserver(() => {
      if (sub.textContent.includes(testo)) {
        obs.disconnect(); clearTimeout(tm);
        risolvi({ ricevuto_ms: performance.now() - t0 });
      }
    });
    obs.observe(sub, { childList: true, characterData: true, subtree: true });
    tm = setTimeout(() => { obs.disconnect(); risolvi(null); }, t);
    window.dispatchEvent(new CustomEvent('segmento', { detail: { id: i } }));
  }), [id, tetto, TESTO_RICEVUTO]);
}

// Riscontro nel percorso del navigatore: «ricevuto» sul sottotitolo e SOLO DOPO l'esito. `esegui` e' il passo
// che produce l'esito (agente + azione). Ritorna { ordine, esito }; `ordine` serve al test e al log.
async function conRiscontro(page, id, esegui) {
  const ordine = [];
  await page.evaluate(([i, testo]) => {
    const sub = document.getElementById('__voce-sub');
    if (sub) sub.textContent = '\u{1F399} ' + i + ' \u00b7 ' + testo;
  }, [id, TESTO_RICEVUTO]).catch(() => {});
  ordine.push('ricevuto');
  const esito = await esegui();
  ordine.push('esito');
  return { ordine, esito };
}

function caricoMacchina() {
  let uptime = null;
  try { uptime = execSync('uptime', { encoding: 'utf8' }).trim(); } catch { /* assente: si dichiara */ }
  const [l1, l5, l15] = os.loadavg().map((x) => Math.round(x * 100) / 100);
  return { uptime, loadavg: [l1, l5, l15], cpu: os.cpus().length };
}

// Latenze per stadio da una riga JSONL con t_ricevuto, t_trascritto, t_eseguito (secondi epoch) ed
// eventualmente t_scelto. Un campo mancante non diventa 0: lo stadio e' `null` e va dichiarato.
function latenze(riga, carico = caricoMacchina()) {
  const d = (a, b) => (typeof riga[a] === 'number' && typeof riga[b] === 'number'
    ? Math.round((riga[b] - riga[a]) * 1000) / 1000 : null);
  const o = { trascrizione_s: d('t_ricevuto', 't_trascritto'), carico };
  if (typeof riga.t_scelto === 'number') {
    o.scelta_s = d('t_trascritto', 't_scelto');
    o.esecuzione_s = d('t_scelto', 't_eseguito');
  } else {
    o.scelta_s = null;
    o.esecuzione_s = null;
    o.scelta_piu_esecuzione_s = d('t_trascritto', 't_eseguito');
    o.non_separabile = 'manca t_scelto: scelta ed esecuzione non si distinguono';
  }
  return o;
}

// Misura completa su una pagina di prova: esito pass | fail | non_osservato (mai un pass a vuoto).
async function misura(muta) {
  const { chromium } = require(path.join(process.cwd(), 'node_modules', 'playwright'));
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage();
    await page.setContent('<!doctype html><title>riscontro</title><body></body>');
    await installa(page, muta);
    const r = await segnalaRicevuto(page, 'S001');
    const base = { soglia_ms: SOGLIA_RICEVUTO_MS, carico: caricoMacchina(), muta: muta || null };
    if (!r) return { ...base, esito: 'non_osservato', ricevuto_ms: null };
    const ms = Math.round(r.ricevuto_ms * 10) / 10;
    return { ...base, esito: ms <= SOGLIA_RICEVUTO_MS ? 'pass' : 'fail', ricevuto_ms: ms };
  } finally { await browser.close(); }
}

module.exports = { conRiscontro, installa, segnalaRicevuto, latenze, caricoMacchina, misura, SOGLIA_RICEVUTO_MS };

if (require.main === module) {
  const m = process.argv.find((a) => a.startsWith('--muta='));
  const muta = m ? m.slice(7) : null;
  if (muta && !['ritardo', 'assente'].includes(muta)) {
    console.error('mutazione sconosciuta: ' + muta);
    process.exit(2);
  }
  const i = process.argv.indexOf('--latenze');
  if (i > 0) {
    console.log(JSON.stringify(latenze(JSON.parse(process.argv[i + 1]))));
  } else {
    misura(muta).then((r) => console.log(JSON.stringify(r)), (e) => { console.error(e.message); process.exit(1); });
  }
}
