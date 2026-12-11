// Esecutore generico di una azione dell'elenco prodotto da azioni_pagina.cjs, con effetto osservato.
//
// Non decide nulla: riceve un'azione gia' scelta (id dell'elenco) e la esegue sulla pagina.
// Ogni esecuzione restituisce { azione, effetto_osservato }, dove l'effetto e' MISURATO confrontando
// la pagina prima e dopo, non dedotto dal fatto che il clic sia partito:
//   effetto: 'compartimento' | 'dettaglio' | 'stato' | 'nessuno' | 'non eseguita'
// «dettaglio» = il controllo cliccato dichiara la regione che governa (`aria-controls`) e il titolo di quella
// regione e' cambiato: si e' aperto il dettaglio di un'altra voce (card di Reparti, TSK-1236).
// «nessuno» = l'azione e' partita ma la pagina e' identica: non e' un successo.
// «non eseguita» = non c'e' stato un tentativo valido (id fuori elenco, elemento inerte o nascosto...)
// e `perche` lo dice.
//
// Come modulo: const { apriFinestra, esegui } = require('./esegui_azione.cjs');
// Azioni: { tipo: 'attiva'|'vai-a', id } | { tipo: 'scrivi', id, testo } |
//         { tipo: 'scorri', verso: 'su'|'giu' } | { tipo: 'ridimensiona', larghezza, altezza }
'use strict';
const { apri, elenca } = require('./azioni_pagina.cjs');

const ATTESA_EFFETTO_MS = 1500;   // tetto dell'attesa di una condizione, non un tempo fisso
// Cap on Playwright's actionability wait (visible, stable, receives events), not a fixed time. The list only
// offers controls that are visible now, so the cap matters only for a control that never becomes clickable.
// At 1.5 s a slow page timed the click out and a reachable control came back «non eseguita» (TSK-1346).
const ATTESA_CLIC_MS = 10000;

// Fotografia osservabile della pagina, eseguita nella pagina. `controllata`: id della regione che il
// controllo azionato dichiara in `aria-controls`; se c'e', se ne legge il titolo.
function fotografia(controllata) {
  const s = document.querySelector('section[data-comp-id]:not([hidden])');
  const scroll = Math.round(Math.max(scrollY, ...Array.from(document.querySelectorAll('*')).map((e) => e.scrollTop)));
  const stati = Array.from(document.querySelectorAll(
    '[aria-expanded],[aria-pressed],[aria-checked],[aria-selected],[aria-current],details,input,textarea,select'))
    // Solo cio' che si puo' vedere: un settore nascosto cambia da solo quando arrivano i dati (i «Valori
    // letti» di Stato dei dati compaiono quando una fonte lenta risponde, TSK-1250) e non e' un effetto
    // dell'azione.
    .filter((e) => !e.closest('[hidden]'))
    .map((e) => [e.id || e.tagName, e.getAttribute('aria-expanded'), e.getAttribute('aria-pressed'),
      e.getAttribute('aria-checked'), e.getAttribute('aria-selected'), e.getAttribute('aria-current'),
      e.tagName === 'DETAILS' ? e.open : null, 'value' in e ? e.value : null].join('|')).join('\n');
  // Titolo della regione controllata: aria-labelledby, altrimenti la prima intestazione. Non il testo
  // intero, che ha dati vivi; un titolo cambia solo se cambia la voce mostrata.
  let dettaglio = null;
  const r = controllata ? document.getElementById(controllata) : null;
  if (r) {
    const idT = (r.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean)[0];
    const t = (idT && document.getElementById(idT)) || r.querySelector('h1,h2,h3,h4,h5,h6');
    dettaglio = t ? t.textContent.trim() : null;
  }
  return { hash: location.hash, compartimento: s ? s.getAttribute('data-comp-id') : null,
    larghezza: innerWidth, altezza: innerHeight, scroll, stati, dettaglio };
  // Il testo della pagina non entra: la plancia ha dati vivi (orari, contatori) che cambiano da soli
  // e darebbero un «effetto» a qualunque azione.
}

// Pagina che segue la finestra vera (niente viewport fisso): serve a ridimensionare.
async function impostaFinestra(page, larghezza, altezza) {
  const cdp = await page.context().newCDPSession(page);
  try {
    const { windowId } = await cdp.send('Browser.getWindowForTarget');
    await cdp.send('Browser.setWindowBounds', { windowId, bounds: { windowState: 'normal' } });
    await cdp.send('Browser.setWindowBounds', { windowId, bounds: { width: larghezza, height: altezza } });
  } finally { await cdp.detach().catch(() => {}); }
}

async function apriFinestra(browser, url, larghezza = 1280, altezza = 800) {
  const page = await browser.newPage({ viewport: null });
  await impostaFinestra(page, larghezza, altezza);
  await page.goto(url);
  await page.waitForSelector('html[data-pronto]', { state: 'attached', timeout: 15000 });
  // Il Resoconto arriva a ondate dopo `data-pronto` (fino a ~8 s): una sua ondata dentro la finestra di
  // osservazione passava per l'effetto dell'azione. Si attende il suo segnale, con un tetto; una pagina
  // senza Resoconto non lo avra' mai e si prosegue.
  await page.waitForSelector('[data-resoconto-pronto]', { state: 'attached', timeout: 15000 }).catch(() => {});
  page.__azioni = new Map();
  await attendiPaginaStabile(page);
  return page;
}

// La plancia completa parti di se' dopo il segnale di pronto: una fotografia presa subito
// contiene quel completamento e lo scambierebbe per l'effetto dell'azione. Si attende la condizione
// (la fotografia non cambia piu' per alcuni giri consecutivi), con un tetto.
async function attendiPaginaStabile(page, giri = 4, tetto = 10000) {
  const fine = Date.now() + tetto;
  let ultima = null, uguali = 0;
  while (uguali < giri && Date.now() < fine) {
    const f = await page.evaluate(fotografia);
    const chiave = JSON.stringify([f.hash, f.compartimento, f.stati]);
    uguali = chiave === ultima ? uguali + 1 : 0;
    ultima = chiave;
    await page.waitForTimeout(100);
  }
}

// Risolve la chiave strutturale del registro nell'elemento.
function perChiave(chiave) {
  if (chiave.startsWith('nav:')) return document.querySelector('[data-nav="' + chiave.slice(4) + '"]');
  const [testa, ...resto] = chiave.split('>');
  let n = testa === 'html' ? document.documentElement : document.getElementById(testa.slice(1));
  for (const seg of resto) {
    if (!n) return null;
    const m = /^(.+)\[(\d+)\]$/.exec(seg);
    n = Array.from(n.children).filter((c) => c.tagName.toLowerCase() === m[1])[+m[2]] || null;
  }
  return n;
}

function diff(prima, dopo) {
  if (prima.compartimento !== dopo.compartimento) {
    return { effetto: 'compartimento', compartimento: dopo.compartimento, da: prima.compartimento };
  }
  if (dopo.dettaglio && dopo.dettaglio !== prima.dettaglio) {
    return { effetto: 'dettaglio', titolo: dopo.dettaglio, da: prima.dettaglio, compartimento: dopo.compartimento };
  }
  const cambiati = ['hash', 'larghezza', 'altezza', 'scroll', 'stati'].filter((k) => prima[k] !== dopo[k]);
  if (cambiati.length) return { effetto: 'stato', cambiato: cambiati, compartimento: dopo.compartimento };
  return { effetto: 'nessuno', compartimento: dopo.compartimento };
}

// Attende che la pagina differisca dalla fotografia iniziale; se non succede entro il tetto, e' «nessuno».
async function osserva(page, prima, controllata) {
  const fine = Date.now() + ATTESA_EFFETTO_MS;
  for (;;) {
    const dopo = await page.evaluate(fotografia, controllata);
    const d = diff(prima, dopo);
    if (d.effetto !== 'nessuno' || Date.now() > fine) return d;
    await page.waitForTimeout(50);
  }
}

// Richiude il menu dei settori aperto dall'esecutore, se la scelta non l'ha gia' chiuso (cassetto modale).
async function chiudiMenuSeAperto(page) {
  await page.evaluate(() => {
    const btn = document.getElementById('nav-btn');
    if (btn && btn.getAttribute('aria-expanded') === 'true') btn.click();
  });
}

const nonEseguita = (azione, perche) => ({ azione, effetto_osservato: { effetto: 'non eseguita', perche } });

async function esegui(page, azione) {
  const registro = page.__azioni || (page.__azioni = new Map());
  const prima = await page.evaluate(fotografia);
  const con = (r) => ({ azione, effetto_osservato: r });

  if (azione.tipo === 'ridimensiona') {
    const { larghezza, altezza } = azione;
    if (!(larghezza > 0 && altezza > 0)) return nonEseguita(azione, 'misure non valide');
    try { await impostaFinestra(page, larghezza, altezza); } catch (e) {
      return nonEseguita(azione, 'finestra non ridimensionabile: ' + e.message);
    }
    return con(await osserva(page, prima));
  }

  if (azione.tipo === 'scorri') {
    if (azione.verso !== 'su' && azione.verso !== 'giu') return nonEseguita(azione, 'verso non valido');
    await page.mouse.move(prima.larghezza / 2, prima.altezza / 2);
    await page.mouse.wheel(0, azione.verso === 'su' ? -600 : 600);
    return con(await osserva(page, prima));
  }

  if (azione.tipo === 'attiva' || azione.tipo === 'vai-a' || azione.tipo === 'scrivi') {
    // L'elenco del momento: un id che non e' fra i controlli raggiungibili ora non si esegue.
    const { azioni } = await elenca(page);
    if (!azioni.some((a) => a.id === azione.id)) return nonEseguita(azione, 'controllo non disponibile ora: ' + azione.id);
    const voce = [...registro.entries()].find(([, id]) => id === azione.id);
    const h = voce && await page.evaluateHandle(perChiave, voce[0]);
    const el = h && h.asElement();
    if (!el) return nonEseguita(azione, 'controllo non trovato nella pagina: ' + azione.id);
    // Solo per un clic: scrivere in un campo che controlla un elenco (ricerca) lo filtra, non apre un dettaglio.
    const controllata = azione.tipo === 'scrivi' ? null
      : ((await el.getAttribute('aria-controls')) || '').split(/\s+/).filter(Boolean)[0] || null;
    let primaC = controllata ? await page.evaluate(fotografia, controllata) : prima;
    // Controllo del menu dei settori chiuso (TSK-1271): si apre il menu e si clicca il controllo. Se la
    // scelta ha cambiato settore e il menu e' rimasto aperto (da 840 px non si chiude da solo), lo si
    // richiude: la pagina resta come era, salvo il settore; cosi' anche se il clic non ha avuto effetto. Se ha
    // cambiato altro (per esempio ha
    // aperto un pannello che sta nel menu) il menu resta aperto, perche' quello che si e' aperto
    // deve vedersi. L'effetto misurato e' quello del controllo, non dell'apertura del menu.
    const apertoDaQui = azione.tipo !== 'scrivi' && await el.evaluate((n) => {
      const btn = document.getElementById('nav-btn');
      if (!btn || !n.closest('#' + (btn.getAttribute('aria-controls') || '-'))) return false;
      if (btn.getAttribute('aria-expanded') === 'true') return false;
      btn.click();
      return true;
    });
    if (apertoDaQui) {
      await page.waitForFunction((n) => n.checkVisibility({ checkVisibilityCSS: true }), el, { timeout: ATTESA_CLIC_MS })
        .catch(() => {});
      // L'apertura del menu e' un mezzo, non l'effetto: la fotografia si riprende a menu aperto e a pagina
      // ferma. Da 840 px il menu spinge il contenuto e la plancia reagisce alla larghezza nuova dopo un
      // momento (dettagli che si aprono o chiudono): senza attendere, quella reazione passava per effetto.
      await attendiPaginaStabile(page, 4, 3000);
      primaC = await page.evaluate(fotografia, controllata);
    }
    try {
      if (azione.tipo === 'scrivi') {
        if (typeof azione.testo !== 'string') return nonEseguita(azione, 'manca il testo');
        await el.fill(azione.testo, { timeout: ATTESA_CLIC_MS });
      } else {
        await el.click({ timeout: ATTESA_CLIC_MS });
      }
    } catch (e) {
      if (apertoDaQui) await chiudiMenuSeAperto(page);
      return nonEseguita(azione, 'il controllo non e\' azionabile: ' + String(e.message).split('\n')[0]);
    }
    const effetto = await osserva(page, primaC, controllata);
    // Settore cambiato, o nessun effetto: il menu aperto da qui si richiude (mai un menu lasciato aperto per niente).
    if (apertoDaQui && (effetto.effetto === 'compartimento' || effetto.effetto === 'nessuno')) await chiudiMenuSeAperto(page);
    return con(effetto);
  }
  return nonEseguita(azione, 'tipo di azione sconosciuto: ' + azione.tipo);
}

module.exports = { apriFinestra, apri, elenca, esegui, fotografia };
