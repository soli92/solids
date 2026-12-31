// Navigatore vocale del prototipo (EP-117, spike 2026-11-20).
//
// Apre il prototipo in un Chromium VISIBILE e segue la trascrizione JSONL scritta da
// ascolto_spike.py: ogni segmento con il campo `navigazione` diventa un'azione sulla pagina.
// In sovrimpressione: sottotitolo dell'ultimo segmento e il comando eseguito (o perche' no).
// Il navigatore non interpreta il parlato: per un comando di navigazione chiede l'azione all'agente
// (voice/review/scegli_agente.py: modello + validazione di choose_action) sull'elenco dei controlli
// raggiungibili ORA nella pagina, e la esegue con l'esecutore generico, che misura l'effetto.
// Se l'agente non e' disponibile (chiamata reale spenta, claude assente, risposta inutilizzabile) o con
// --senza-agente, ripiego DICHIARATO a schermo e nel log: la grammatica fissa di voice/review/logica.py,
// gia' letta dall'ascolto nel campo `navigazione` della riga.
//
// Uso, dalla radice della factory, con il prototipo servito in locale:
//   node voice/review/naviga_prototipo.cjs --trascrizione <file.jsonl> \
//        [--base http://127.0.0.1:8800/genui-v2/index.html] [--r 3] [--senza-agente] [--headless] \
//        [--python python3] [--claude <eseguibile>] [--modello <nome>]
'use strict';
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');
const { list: listActions } = require('./page_actions.cjs');
const { run: runAction } = require('./run_action.cjs');
const { conRiscontro } = require('./riscontro.cjs');
const { chromium } = require(path.join(process.cwd(), 'node_modules', 'playwright'));

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const FILE = arg('trascrizione');
const BASE = arg('base', 'http://127.0.0.1:8800/genui-v2/index.html');
const SENZA_AGENTE = process.argv.includes('--senza-agente');
const PYTHON = arg('python', 'python3');
const OPZ_AGENTE = ['claude', 'modello'].flatMap((o) => (arg(o) ? ['--' + o, arg(o)] : []));
if (!FILE) { console.error('manca --trascrizione'); process.exit(2); }

const stato = { params: { r: arg('r', '3'), pulito: '1', s: 'worst', t: 'chiaro', k: 'ok' }, hash: 'panoramica' };
const url = () => BASE + '?' + new URLSearchParams(stato.params) + '#' + stato.hash;
const NOMI = { panoramica: 'Panoramica', 'grafo-wiki': 'Grafo della wiki', 'flusso-agenti': 'Flusso degli agenti',
  'stato-dati': 'Stato dei dati', reparti: 'Reparti' };

const OVERLAY = () => {
  if (document.getElementById('__voce')) return;
  const box = document.createElement('div');
  box.id = '__voce';
  box.setAttribute('aria-hidden', 'true');   // demo: fuori dall'albero di accessibilita'
  box.style.cssText = 'position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:2147483647;' +
    'max-width:min(92vw,900px);font:500 15px/1.4 system-ui,sans-serif;pointer-events:none;';
  box.innerHTML = '<div id="__voce-az" style="display:none;margin:0 auto 6px;width:max-content;max-width:100%;' +
    'padding:6px 12px;border-radius:999px;background:#0A4EA8;color:#fff"></div>' +
    '<div id="__voce-sub" style="padding:8px 14px;border-radius:10px;background:rgba(22,24,29,.88);color:#fff">' +
    '🎙 in ascolto…</div>';
  document.documentElement.appendChild(box);
};

async function mostra(page, sub, azione) {
  await page.evaluate(OVERLAY).catch(() => {});
  await page.evaluate(([s, a]) => {
    if (s !== null) document.getElementById('__voce-sub').textContent = s;
    const el = document.getElementById('__voce-az');
    if (a) { el.textContent = a; el.style.display = 'block'; clearTimeout(window.__voceT);
      window.__voceT = setTimeout(() => { el.style.display = 'none'; }, 3500); }
  }, [sub, azione]).catch(() => {});
}

// L'agente sceglie fra i controlli raggiungibili ora; il ponte Python valida la scelta.
// Ritorna { id, motivo } oppure null se l'agente non e' disponibile (da dichiarare, poi ripiego).
// `giaEseguita` (secondo passo, TSK-1235): nome dell'azione che ha appena cambiato settore per la stessa frase.
function chiediAgente(frase, elenco, giaEseguita) {
  const entrata = giaEseguita ? { frase, elenco, gia_eseguita: giaEseguita } : { frase, elenco };
  const r = spawnSync(PYTHON, ['-m', 'voice.review.scegli_agente', ...OPZ_AGENTE], {
    input: JSON.stringify(entrata), encoding: 'utf8', cwd: process.cwd(), timeout: 90000 });
  if (r.error || r.status !== 0) { console.log('   agente non disponibile: ' + ((r.error && r.error.message) || r.stderr || '').trim().slice(0, 200)); return null; }
  try { const v = JSON.parse(r.stdout); return v && typeof v === 'object' ? v : null; } catch { return null; }
}

// All'avvio: l'agente partirebbe? Senza chiamare il modello (scegli_agente --verifica). Va nella riga
// «navigatore pronto» e a schermo, non solo alla prima frase (TSK-1234).
function verificaAgente() {
  if (SENZA_AGENTE) return 'agente: no (--senza-agente) — solo grammatica fissa';
  const r = spawnSync(PYTHON, ['-m', 'voice.review.scegli_agente', '--verifica', ...OPZ_AGENTE], {
    encoding: 'utf8', cwd: process.cwd(), timeout: 30000 });
  let v = null; try { v = JSON.parse(r.stdout); } catch { /* uscita non leggibile */ }
  if (r.status === 0 && v && v.agente) return 'agente: sì' + (v.modello ? ' (' + v.modello + ')' : '');
  const motivo = (v && v.motivo) || ((r.error && r.error.message) || r.stderr || 'verifica fallita').trim().slice(0, 200);
  return 'agente: NON DISPONIBILE (' + motivo + ') — ripiego sulla grammatica fissa';
}

// Esito della navigazione per l'ascolto (TSK-1237): una riga per comando in <trascrizione>.esiti.jsonl, nella
// cartella della sessione, senza rete. Solo l'id del segmento e una CATEGORIA, mai il testo della richiesta:
// l'ascolto pronuncia con il suo Annunciatore solo «nessuna_azione» e «agente_non_disponibile».
const ESITI = FILE + '.esiti.jsonl';
function scriviEsito(id, esito) {
  try { fs.appendFileSync(ESITI, JSON.stringify({ id, esito, t: Date.now() / 1000 }) + '\n'); }
  catch (e) { console.log('   esito non scritto: ' + e.message); }
}

// Un comando di navigazione: prima l'agente, poi (dichiarato) la grammatica fissa.
// Ritorna { testo, esito }: testo per il sottotitolo, esito (categoria) per l'ascolto.
async function navigaConAgente(page, s) {
  if (!SENZA_AGENTE) {
    const el = await listActions(page);
    // All'agente solo il testo dopo la parola chiave (US-458 AC9): il motore lo scrive in `frase_comando`.
    // Una riga senza il campo (trascrizioni precedenti a TSK-1232) manda il testo intero, come prima.
    const frase = typeof s.frase_comando === 'string' ? s.frase_comando : s.testo;
    const sc = chiediAgente(frase, el);
    if (sc) {
      if (!sc.id) return { testo: 'Agente: nessuna azione (' + (sc.motivo || '') + ')', esito: 'nessuna_azione' };
      const p1 = await attivaScelta(page, el, sc, 'agente');
      // Secondo passo (TSK-1235): dopo un cambio di settore si rileggono le azioni della pagina nuova e si
      // chiede di nuovo, con il nome dell'azione appena eseguita: la cosa chiesta puo' stare dentro il settore
      // (un pannello chiuso). Se il settore era la cosa chiesta l'agente risponde null. Mai un terzo passo.
      if (p1.effetto.effetto !== 'compartimento') return { testo: 'Agente: ' + p1.testo, esito: 'eseguita' };
      const el2 = await listActions(page);
      const sc2 = chiediAgente(frase, el2, p1.nome);
      // Il primo passo ha gia' un effetto visibile: l'esito e' «eseguita» anche se il secondo non c'e'.
      if (!sc2) return { testo: 'Agente: ' + p1.testo + ' · poi: agente non disponibile', esito: 'eseguita' };
      if (!sc2.id) return { testo: 'Agente: ' + p1.testo + ' · poi nessuna azione (' + (sc2.motivo || '') + ')', esito: 'eseguita' };
      const p2 = await attivaScelta(page, el2, sc2, 'agente, secondo passo');
      return { testo: 'Agente: ' + p1.testo + ' · poi ' + p2.testo, esito: 'eseguita' };
    }
  }
  if (!s.navigazione) return { testo: 'Agente non disponibile e nessun ripiego per questa frase', esito: 'agente_non_disponibile' };
  return { testo: '[ripiego: grammatica fissa] ' + await esegui(page, s.navigazione), esito: 'ripiego' };
}

// Esegue l'azione scelta e ne riporta l'effetto osservato (riga di log per la misura, testo per il sottotitolo).
async function attivaScelta(page, el, sc, etichetta) {
  const r = await runAction(page, { tipo: 'attiva', id: sc.id });
  const nome = (el.azioni.find((a) => a.id === sc.id) || {}).nome || sc.id;
  const e = r.effetto_osservato;
  console.log('   ' + etichetta + ': ' + JSON.stringify({ id: sc.id, nome, effetto: e }));
  return { nome, effetto: e,
    testo: nome + ' → ' + e.effetto + (e.titolo ? ': ' + e.titolo : '') + (e.perche ? ' (' + e.perche + ')' : '') };
}

async function esegui(page, nav) {
  // Lo stato vero e' quello della pagina, non quello del navigatore: chi guarda puo' aver
  // cliccato, e «indietro» cambia il compartimento senza passare di qui.
  const h = await page.evaluate(() => location.hash.slice(1)).catch(() => '');
  if (h) stato.hash = h;
  // Un menu aperto (cassetto modale) rende inerte il resto: si chiude prima di ogni comando,
  // tranne quando il comando e' proprio aprirlo.
  const aperto = await page.getByRole('button', { name: /Settori/ }).first()
    .getAttribute('aria-expanded', { timeout: 300 }).catch(() => null);
  if (aperto === 'true' && !nav.cassetto) await page.keyboard.press('Escape');
  if (nav.vai) { stato.hash = nav.vai; await page.evaluate(h => { location.hash = h; }, nav.vai);
    return '→ ' + (NOMI[nav.vai] || nav.vai); }
  if (nav.tema) { stato.params.t = nav.tema; await page.goto(url()); return 'Tema ' + nav.tema; }
  if (nav.stato) { stato.params.s = nav.stato; await page.goto(url()); return 'Stato: ' + nav.stato; }
  if (nav.canale) { stato.params.k = nav.canale; await page.goto(url()); return 'Canale: ' + nav.canale; }
  if (nav.schermo) {
    // Si ridimensiona la FINESTRA vera (CDP), non si emula una vista fissa: con una vista fissa
    // la pagina non segue piu' la finestra, e il committente ha scambiato questo per un difetto
    // del prototipo (K5, prova 13:47). La misura e' della finestra: la pagina e' un po' piu' bassa.
    const cdp = await page.context().newCDPSession(page);
    const { windowId } = await cdp.send('Browser.getWindowForTarget');
    await cdp.send('Browser.setWindowBounds', { windowId, bounds: { windowState: 'normal' } });
    await cdp.send('Browser.setWindowBounds', { windowId, bounds: { width: nav.schermo[0], height: nav.schermo[1] } });
    await page.waitForTimeout(300);
    const v = await page.evaluate(() => [innerWidth, innerHeight]);
    return 'Finestra ' + nav.schermo.join('×') + ' (pagina ' + v.join('×') + ')'; }
  if (nav.scorri) { const v = await page.evaluate(() => ({ width: innerWidth, height: innerHeight }));
    await page.mouse.move(v.width / 2, v.height / 2);
    await page.mouse.wheel(0, nav.scorri === 'su' ? -600 : 600); return nav.scorri === 'su' ? 'Scorro su' : 'Scorro giù'; }
  if (nav.indietro) { await page.goBack().catch(() => {}); return '← Indietro'; }
  if (nav.cassetto) {
    const b = page.getByRole('button', { name: /Settori/ }).first();
    if (await b.isVisible({ timeout: 300 }).catch(() => false)) { await b.click({ timeout: 2000 }); return 'Menu dei compartimenti'; }
    return 'Menu non presente a questa larghezza (la navigazione è già visibile)';
  }
  return 'Comando non eseguibile';
}

(async () => {
  const browser = await chromium.launch({ headless: process.argv.includes('--headless'), args: ['--window-size=1280,880'] });
  // viewport: null -> la pagina segue la finestra vera (ridimensionarla a mano funziona)
  const page = await browser.newPage({ viewport: null });
  page.__azioni = new Map();   // registro degli id dell'elenco, per l'esecutore generico
  page.on('load', () => page.evaluate(OVERLAY).catch(() => {}));
  await page.goto(url());
  // segnale di pronto della pagina (la plancia locale lo emette; il prototipo statico puo' non averlo)
  await page.waitForSelector('html[data-pronto]', { state: 'attached', timeout: 15000 }).catch(() => {});
  const agente = verificaAgente();
  // Il sottotitolo resta fino al primo segmento: l'avviso non sparisce dopo 3,5 s come un'azione.
  await mostra(page, agente.startsWith('agente: sì') ? '🎙 Pronto. Di\' «prometeus, inizia la review».'
    : '🎙 Pronto, ma ⚠ ' + agente, null);
  let letti = fs.existsSync(FILE) ? fs.readFileSync(FILE, 'utf8').split('\n').filter(Boolean).length : 0;
  console.log(`navigatore pronto: ${url()} (salto ${letti} segmenti gia' presenti) · ${agente}`);
  let occupato = false;
  // Comandi dati fuori sessione: il loro testo non si scrive, ma l'esito si', nello stato.
  const STATO = FILE + '.stato.json';
  let fuoriVisti = -1;
  let ricevutoVisto = null;   // `ricevuto_t` dello stato: la sessione lo scrive appena prende in carico il segmento
  setInterval(async () => {
    try {
      const st = JSON.parse(fs.readFileSync(STATO, 'utf8'));
      const rt = typeof st.ricevuto_t === 'number' ? st.ricevuto_t : 0;
      if (ricevutoVisto === null) ricevutoVisto = rt;          // primo stato letto: non e' un segmento nuovo
      else if (rt !== ricevutoVisto) { ricevutoVisto = rt; if (!occupato) await mostra(page, '🎙 ricevuto', null); }
      const c = st.comandi_fuori_sessione || [], tot = st.comandi_fuori_totale || 0;   // totale: la lista e' tagliata a 10
      if (fuoriVisti < 0) { fuoriVisti = tot; return; }
      if (tot > fuoriVisti && c.length) { const u = c[c.length - 1]; fuoriVisti = tot;
        console.log('fuori sessione', JSON.stringify(u));
        await mostra(page, '🎙 (fuori sessione: il testo non viene scritto)', 'Ignorato: ' + u.comando + ' — ' + u.effetto); }
    } catch { /* stato non ancora scritto */ }
  }, 500);
  setInterval(async () => {
    if (occupato || !fs.existsSync(FILE)) return;
    const righe = fs.readFileSync(FILE, 'utf8').split('\n').filter(Boolean);
    if (righe.length <= letti) return;
    occupato = true;
    try {
      for (const r of righe.slice(letti)) {
        letti++;
        let s; try { s = JSON.parse(r); } catch { continue; }
        const sub = `🎙 ${s.id} · ${s.testo || '(scartato: ' + (s.motivo || '') + ')'}`;
        let az = null;
        // Si mostra l'EFFETTO scritto dall'ascolto, non il comando: un comando ignorato non e' un'azione.
        // Un comando di navigazione in sessione (effetto «navigazione») si esegue; ogni altro effetto si mostra e basta.
        if (s.comando === 'naviga' && s.effetto === 'navigazione') {
          // «ricevuto» sul sottotitolo PRIMA di agente e azione (riscontro.cjs), poi l'esito.
          let r; try { r = (await conRiscontro(page, s.id, () => navigaConAgente(page, s))).esito; } catch (e) { r = { testo: 'Errore: ' + e.message, esito: 'errore' }; }
          az = r.testo;
          scriviEsito(s.id, r.esito);
        }
        else if (s.effetto) az = s.effetto.charAt(0).toUpperCase() + s.effetto.slice(1) + (s.interruttore ? ' (interruttore)' : '');
        console.log(`${s.id} ${s.comando || '-'} ${JSON.stringify(s.navigazione || null)} → ${az || ''}`);
        if (s.navigazione && s.navigazione.scorri) await page.waitForTimeout(900);   // lo scroll e' animato: misurato subito vale 0
        if (s.comando === 'naviga') try { console.log(`   url ${page.url()} pagina ${JSON.stringify(await page.evaluate(() => [innerWidth, innerHeight]))} scrollY ${await page.evaluate(() => Math.round(Math.max(scrollY, ...[...document.querySelectorAll('*')].map(e => e.scrollTop))))}`); } catch (e) { console.log('   (stato non leggibile: ' + e.message + ')'); }
        await mostra(page, sub, az);
      }
    } finally { occupato = false; }
  }, 250);
  browser.on('disconnected', () => process.exit(0));
})();
