/**
 * difetti-simulazione.mjs — riproduce, in un browser vero, le difficolta' emerse dalla
 * simulazione con tecnologie assistive e dice per ciascuna se si presenta ancora.
 *
 * Una simulazione non e' una validazione: questo script verifica che le difficolta'
 * trovate non si ripresentino, non che la plancia sia accessibile.
 *
 * Premere i comandi avvia un lavoro: l'URL DEVE essere quello di una plancia con il
 * runtime finto (`python tests/visual/lanciatore_finto.py <porta>`), mai una col runtime vero.
 *
 * Uso:  node tools/a11y/difetti-simulazione.mjs <url>
 *       (Playwright: modulo `playwright` risolvibile, oppure A11Y_PLAYWRIGHT_DIR =
 *        cartella che contiene node_modules/playwright)
 * Stampa un JSON {esiti:[{id, tsk, passed, detail}]}; esce 0 sempre.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

let chromium;
try { ({ chromium } = await import('playwright')); }
catch {
  const base = process.env.A11Y_PLAYWRIGHT_DIR;
  if (!base) { console.error('playwright non risolvibile: imposta A11Y_PLAYWRIGHT_DIR'); process.exit(2); }
  ({ chromium } = await import(pathToFileURL(resolve(base, 'node_modules/playwright/index.mjs')).href));
}

const url = process.argv[2];
if (!url) { console.error('uso: node difetti-simulazione.mjs <url>'); process.exit(2); }

const esiti = [];
const prova = (tsk, id, passed, detail) => esiti.push({ tsk, id, passed: !!passed, detail });
// Una guardia che non ha trovato nulla da verificare lo dichiara: passa, ma con il motivo in
// `non_applicabile`. La suite lo riporta e in modalita' rigorosa lo fa fallire.
const vuota = (tsk, id, motivo, detail) => esiti.push({ tsk, id, passed: true, non_applicabile: motivo, detail });
// DIFETTI_SOLO=TSK-963,TSK-970 esegue solo quei blocchi (prove mirate); vuoto = tutti.
const SOLO = (process.env.DIFETTI_SOLO || '').split(',').map((x) => x.trim()).filter(Boolean);
const tocca = (tsk) => !SOLO.length || SOLO.includes(tsk);
const attendi = (ms) => new Promise((r) => setTimeout(r, ms));
// Il menu dei settori e' chiuso finche' non lo apre il pulsante (TSK-1248).
async function apriMenu(pg) {
  if ((await pg.locator('#nav-btn').getAttribute('aria-expanded')) !== 'true') await pg.locator('#nav-btn').click();
}
// Le Impostazioni (canale vocale, mascotte, tema) si aprono dall'icona sulla barra (TSK-1252). Un click arrivato
// prima del gestore del modulo non fa nulla: si aspetta aria-expanded="true"; un secondo click, se serve, e'
// riportato da chi chiama.
async function apriImpostazioni(pg) {
  if ((await pg.locator('#impostazioni-btn').getAttribute('aria-expanded')) === 'true') return false;
  await pg.locator('#impostazioni-btn').click();
  const aperto = () => pg.waitForSelector('#impostazioni-btn[aria-expanded="true"]', { timeout: 5000 }).then(() => true).catch(() => false);
  if (await aperto()) return false;
  await pg.locator('#impostazioni-btn').click();
  await aperto();
  return true;
}

const browser = await chromium.launch();

// `senzaCanale`: la pagina parte con il canale degli aggiornamenti irraggiungibile, cioe' sul
// ripiego (lettura periodica). Serve ai controlli che guastano `/api/state`: con il canale
// connesso lo stato arriva da li' e un guasto della lettura periodica non invecchia nulla.
async function nuovaPagina({ senzaCanale = false, ...opzioni } = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, ...opzioni });
  const page = await ctx.newPage();
  if (senzaCanale) await page.route('**/api/eventi', (r) => r.abort());
  // Registra ogni testo che compare in una regione live, con l'istante.
  await page.addInitScript(() => {
    window.__annunci = [];
    const t0 = performance.now();
    const viva = (n) => n && n.closest && n.closest('[aria-live],[role=status],[role=log],[role=alert]');
    new MutationObserver((muts) => {
      for (const m of muts) {
        const regione = viva(m.target.nodeType === 3 ? m.target.parentElement : m.target);
        if (!regione) continue;
        const testo = (regione.textContent || '').trim();
        if (testo) window.__annunci.push({ t: Math.round(performance.now() - t0), id: regione.id, testo });
      }
    }).observe(document, { subtree: true, childList: true, characterData: true });
  });
  await page.goto(url, { waitUntil: 'load' });
  // `attached`, non visibile: si aspetta che i dati siano arrivati, non come si mostrano. Dal TSK-1250
  // le fonti stanno nel settore Stato dei dati; la Panoramica ne dice solo la frase.
  await page.waitForSelector('#fonti-sintesi[data-letto]', { state: 'attached', timeout: 15000 });
  await page.waitForSelector('#pannello-stato[data-letto]', { state: 'attached', timeout: 15000 });
  await page.waitForSelector('#azioni button');
  return page;
}

// I valori delle fonti (tabelle comprese) stanno nei «Valori letti» del settore Stato dei dati (TSK-1250),
// <details> chiusi: dentro non c'e' nulla da mettere a fuoco ne' da far scorrere. Le guardie che lavorano
// li dentro aprono il settore e i «Valori letti» come farebbe una persona, cosi' misurano lo stesso
// contenuto dei vecchi riquadri e non passano a vuoto. L'apertura la ricorda il settore.
async function apriFonti(page) {
  await page.evaluate(() => { location.hash = '#stato-dati'; });
  await page.waitForSelector('#cp-stato-dati:not([hidden])', { timeout: 15000 });
  const aperti = await page.evaluate(() => {
    const g = [...document.querySelectorAll('#pannello-stato details.stato-valori')];
    g.forEach((d) => { d.open = true; });
    return g.length;
  });
  await attendi(200);
  return aperti;
}

async function turnoLibero() {
  for (let i = 0; i < 40; i++) {
    const s = await (await fetch(new URL('/api/state', url))).json();
    if (!s.scrittura.turno_in_corso) return;
    await attendi(500);
  }
}

// «Pronti» per la pagina, non per il server: la pagina lo sa al prossimo aggiornamento.
// `aria-disabled` e `disabled` sono entrambi «non premibile». Da EP-121 TSK-1240 un lavoro in
// corso non blocca piu' i pulsanti (le azioni vanno in coda): «pronti» aspetta anche che la nota
// non dica piu' «in corso», cosi' ogni prova parte da una plancia senza lavori, come prima.
const pronti = (page) => page.waitForFunction(() =>
  [...document.querySelectorAll('#azioni button')].every((b) =>
    !b.disabled && b.getAttribute('aria-disabled') !== 'true')
  && !/in corso/.test(document.getElementById('scrittura-stato')?.textContent ?? ''), null, { timeout: 12000 });

const attivo = (page) => page.evaluate(() => {
  const a = document.activeElement;
  return { tag: a.tagName, id: a.id, testo: (a.textContent || '').trim().slice(0, 40), body: a === document.body };
});
const bottone = (page, nome) => page.locator('#azioni button', { hasText: nome }).first();
const regioniVisibili = (page) => page.evaluate(() =>
  [...document.querySelectorAll('[aria-live],[role=status],[role=log],[role=alert]')]
    .filter((e) => { const r = e.getBoundingClientRect(); return r.width > 20 && r.height > 8 && !e.closest('[hidden]'); })
    .map((e) => ({ id: e.id, testo: e.textContent.trim() })));

// I pannelli del compartimento aperto: se scorrono, se hanno il segnale ai bordi, la loro sosta.
const FOCALIZZABILI = 'a[href], button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])';
const descriviPannelli = (page) => page.evaluate((FOC) =>
  [...document.querySelectorAll('.cmpt:not([hidden]) .pannello')].map((e, i) => {
    const st = getComputedStyle(e);
    const visibile = (n) => { const r = n.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
    return {
      i, nome: e.getAttribute('aria-label') || e.dataset.p || `pannello ${i}`,
      scorre: /(auto|scroll)/.test(st.overflowY) && e.scrollHeight > e.clientHeight + 1,
      tabindex: e.getAttribute('tabindex'),
      controlli: [...e.querySelectorAll(FOC)].filter(visibile).length,
      segnale: (st.backgroundImage.match(/gradient/g) || []).length >= 4 &&
               /local/.test(st.backgroundAttachment) && /scroll/.test(st.backgroundAttachment),
    };
  }), FOCALIZZABILI);

// ── TSK-962 — fine del turno ed esito visibili accanto al comando ───────────
if (tocca('TSK-962')) {
  const page = await nuovaPagina();
  // Criterio (decisione del coordinamento EP-118, 2026-11-23): la persona vede quale comando e' partito, in
  // qualunque ordine arrivino la risposta della POST e lo stato dal canale; non serve la parola «Avviato».
  // Niente attesa fissa (regola 8): si aspetta il nome del comando in una regione live visibile, tetto 10 s.
  // Se il turno si e' gia' concluso, vale la storia delle regioni live, ma solo DOPO il click: l'esito del
  // turno precedente non conta come nuovo. Il dettaglio dice dove l'ha visto e che cosa c'era scritto.
  const COMANDO = 'Controllo di salute';
  const t0 = await page.evaluate(() => (window.__annunci.length ? window.__annunci[window.__annunci.length - 1].t : 0) + 1);
  await bottone(page, COMANDO).click();
  const vivo = (c) => [...document.querySelectorAll('[aria-live],[role=status],[role=log],[role=alert]')]
    .some((e) => e.getClientRects().length && e.textContent.includes(c));
  const inPagina = await page.waitForFunction(vivo, COMANDO, { timeout: 10000 }).then(() => true).catch(() => false);
  const dopoAvvio = await regioniVisibili(page);
  const storia = (await page.evaluate(() => window.__annunci)).filter((a) => a.t >= t0);
  const nellaStoria = storia.find((a) => a.testo.includes(COMANDO));
  prova('TSK-962', 'avvio-visibile-dopo-2s', inPagina || !!nellaStoria,
    { comando: COMANDO, visto: inPagina ? 'in pagina' : (nellaStoria ? 'nella storia delle regioni live' : 'mai'),
      primo_annuncio_col_comando: nellaStoria || null, annunci_dopo_il_click: storia.map((a) => a.testo).slice(0, 6),
      regioni_visibili: dopoAvvio });
  await page.waitForFunction(() => window.__annunci.some((a) => /concluso/i.test(a.testo)), null, { timeout: 9000 }).catch(() => {});
  await attendi(500);
  const fine = await regioniVisibili(page);
  const annunci = await page.evaluate(() => window.__annunci);
  prova('TSK-962', 'fine-turno-visibile', fine.some((r) => /conclus/i.test(r.testo)), { regioni_visibili: fine });
  prova('TSK-962', 'nessun-valore-interno-negli-annunci',
    !annunci.some((a) => /Stato della factory: (concluso|in-lavorazione|inattivo)/.test(a.testo)),
    { annunci: annunci.map((a) => a.testo).slice(-6) });
  prova('TSK-962', 'fine-turno-nel-contesto-del-comando',
    await page.evaluate(() => {
      const regione = [...document.querySelectorAll('[aria-live],[role=status],[role=log]')]
        .find((e) => /conclus/i.test(e.textContent));
      const sezione = document.getElementById('t-comandi')?.closest('section');
      return !!(regione && sezione && sezione.contains(regione));
    }), {});
  await page.context().close();
  await turnoLibero();
}

// ── TSK-963 — il poll non ricrea pulsanti e regioni ─────────────────────────
if (tocca('TSK-963')) {
  const page = await nuovaPagina();
  await bottone(page, 'Stato del progetto').focus();
  await page.evaluate(() => { window.__nodo = document.activeElement; });
  await attendi(6500);
  const dopo = await page.evaluate(() => ({ stessa: document.activeElement === window.__nodo,
                                            body: document.activeElement === document.body }));
  prova('TSK-963', 'focus-sul-comando-dopo-un-poll', dopo.stessa && !dopo.body, dopo);

  await page.context().close();
}
if (tocca('TSK-963')) {
  // A pannelli la regione che scorre e' il pannello dell'applicazione a schermo intero: il
  // fuoco dentro un pannello che scorre (il pannello stesso se e' una sosta, altrimenti un suo
  // controllo) e la posizione di scorrimento sopravvivono al rinfresco. Un pannello che non
  // scorre e' dichiarato non applicabile, uno per uno.
  const page = await nuovaPagina({ viewport: { width: 1280, height: 800 } });
  // Da TSK-1253 i comandi in evidenza sono 5 e «Tutti i comandi» e' un accordion chiuso: a pagina appena
  // aperta nessun pannello scorre. Si apre l'elenco lungo per avere un pannello che scorre da misurare.
  await page.evaluate(() => { const d = document.getElementById('tutti-comandi'); if (d) d.open = true; });
  await attendi(1500);
  const pannelli = await descriviPannelli(page);
  const casi = [];
  for (const p of pannelli.filter((x) => x.scorre)) {
    const prima = await page.evaluate(([i, FOC]) => {
      const e = [...document.querySelectorAll('.cmpt:not([hidden]) .pannello')][i];
      const visibile = (n) => { const r = n.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
      // dentro un <details> chiuso il rettangolo c'e' ma l'elemento non e' focalizzabile (solo il suo
      // sommario lo e'): non e' un bersaglio, altrimenti il fuoco non si posa e la prova misura il vuoto
      const inChiuso = (n) => { for (let d = n.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) { if (!d.open && !(n.tagName === 'SUMMARY' && n.parentElement === d)) return true; } return false; };
      const bersaglio = e.getAttribute('tabindex') === '0' ? e : [...e.querySelectorAll(FOC)].filter((n) => visibile(n) && !inChiuso(n)).pop();
      if (!bersaglio) return null;
      bersaglio.focus({ preventScroll: true });
      e.scrollTop = Math.round((e.scrollHeight - e.clientHeight) / 2);
      window.__pannello = e; window.__fuoco = bersaglio;
      return { bersaglio: `${bersaglio.tagName}#${bersaglio.id}`, scrollTop: Math.round(e.scrollTop) };
    }, [p.i, FOCALIZZABILI]);
    if (!prima) { casi.push({ pannello: p.nome, senza_sosta: true }); continue; }
    await attendi(6500);
    const dopo = await page.evaluate(() => ({ stessa: document.activeElement === window.__fuoco,
                                              scrollTop_dopo: Math.round(window.__pannello.scrollTop) }));
    casi.push({ pannello: p.nome, ...prima, ...dopo,
                ok: dopo.stessa && Math.abs(dopo.scrollTop_dopo - prima.scrollTop) <= 2 });
  }
  const nonApplicabili = pannelli.filter((x) => !x.scorre).map((x) => `${x.nome}: non scorre`);
  if (!casi.length) {
    vuota('TSK-963', 'focus-su-pannello-che-scorre-dopo-un-poll', 'nessun pannello scorre a 1280x800',
      { pannelli: nonApplicabili });
  } else {
    prova('TSK-963', 'focus-su-pannello-che-scorre-dopo-un-poll', casi.every((c) => c.ok),
      { casi, non_applicabili: nonApplicabili });
  }
  await page.context().close();
}
if (tocca('TSK-963')) {
  // Le tabelle troppo larghe restano regioni che scorrono dentro il loro riquadro: se ce n'e' una,
  // il fuoco su di essa sopravvive al rinfresco. Da TSK-1135 a 480 px le tabelle vanno a capo e non
  // scorrono piu'; scorrono nelle colonne strette dei pannelli a 1920 e 2560. La guardia cerca il
  // primo viewport in cui una tabella scorre davvero, e dichiara dove l'ha trovata.
  const provati = [];
  let trovata = false;
  for (const [larghezza, altezza] of [[480, 900], [1920, 1080], [2560, 1440]]) {
    const pg = await nuovaPagina({ viewport: { width: larghezza, height: altezza } });
    await apriFonti(pg);
    await pg.locator('.scorrevole[tabindex="0"]').first().waitFor({ timeout: 15000 }).catch(() => {});
    const nome = await pg.evaluate(() => {
      const visibile = (n) => { const r = n.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
      const e = [...document.querySelectorAll('.scorrevole[tabindex="0"]')]
        .find((x) => visibile(x) && x.scrollWidth > x.clientWidth + 1);
      if (!e) return null;
      e.focus(); window.__reg = e;
      return e.getAttribute('aria-label') || e.id || 'tabella';
    });
    provati.push(`${larghezza}x${altezza}: ${nome ? 'scorre ' + nome : 'nessuna tabella scorre'}`);
    if (nome) {
      await attendi(6500);
      const r = await pg.evaluate(() => ({ stessa: document.activeElement === window.__reg }));
      prova('TSK-963', 'focus-su-tabella-che-scorre-dopo-un-poll', r.stessa,
        { ...r, viewport: `${larghezza}x${altezza}`, tabella: nome, provati });
      trovata = true;
    }
    await pg.context().close();
    if (trovata) break;
  }
  if (!trovata) {
    // Nessuna tabella scorre con i dati di adesso (dipende da quante righe e colonne ha il kanban): si CREA il
    // caso a 1920 px restringendo in pagina il riquadro di una tabella, e lo si dichiara. Il ridisegno resta
    // quello vero: si misura se il fuoco sopravvive al rinfresco su una regione che scorre davvero.
    const pg = await nuovaPagina({ viewport: { width: 1920, height: 1080 } });
    await apriFonti(pg);
    await pg.locator('.scorrevole').first().waitFor({ timeout: 15000 }).catch(() => {});
    await pg.addStyleTag({ content: '.scorrevole { max-width: 12rem !important; }' });
    await pg.evaluate(() => window.dispatchEvent(new Event('resize')));
    const nome = await pg.waitForFunction(() => {
      const e = [...document.querySelectorAll('.scorrevole[tabindex="0"]')].find((x) => x.getClientRects().length && x.scrollWidth > x.clientWidth + 1);
      if (!e) return null; e.focus(); window.__reg = e; return e.getAttribute('aria-label') || 'tabella';
    }, null, { timeout: 10000 }).then((h) => h.jsonValue()).catch(() => null);
    if (nome) {
      await attendi(6500);
      const r = await pg.evaluate(() => ({ stessa: document.activeElement === window.__reg }));
      prova('TSK-963', 'focus-su-tabella-che-scorre-dopo-un-poll', r.stessa,
        { ...r, viewport: '1920x1080', tabella: nome, caso_creato: 'riquadro ristretto a 12rem in pagina', provati });
    } else {
      vuota('TSK-963', 'focus-su-tabella-che-scorre-dopo-un-poll', 'nessuna tabella scorre, nemmeno con il riquadro ristretto', { provati });
    }
    await pg.context().close();
  }
}

// ── TSK-964 — focus definito dopo Avvia, Annulla, Invia, skip link ──────────
if (tocca('TSK-964')) {
  const page = await nuovaPagina();
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  const salta = await attivo(page);
  prova('TSK-964', 'dopo-skip-link', !salta.body, salta);

  await bottone(page, 'Controllo di salute').focus();
  await page.keyboard.press('Enter');
  await attendi(700);
  const avvia = await attivo(page);
  prova('TSK-964', 'dopo-avvia', !avvia.body, avvia);
  await page.waitForSelector('#risposta:not([hidden])', { timeout: 12000 });
  await turnoLibero();
  await pronti(page);

  // «Promuovi» vuole la pagina (argomento obbligatorio, TSK-1266/1253): senza, il dialogo non si apre.
  await page.fill('#ev-promote-arg', 'wiki/index.md');
  await bottone(page, 'Promuovi una pagina').focus();
  await page.keyboard.press('Enter');
  await page.waitForSelector('#conferma:not([hidden])');
  await page.locator('#conferma-no').click();
  await attendi(300);
  const annulla = await attivo(page);
  prova('TSK-964', 'dopo-annulla-torna-al-comando', /Promuovi/.test(annulla.testo), annulla);

  await page.fill('#risposta-testo', 'si');
  await page.locator('#risposta button[type=submit]').focus();
  await page.keyboard.press('Enter');
  await attendi(500);
  const invia = await attivo(page);
  prova('TSK-964', 'dopo-invia', !invia.body, invia);
  await turnoLibero();
  await page.context().close();
}

// ── TSK-965 — dialogo di conferma ───────────────────────────────────────────
if (tocca('TSK-965')) {
  const page = await nuovaPagina();
  // «Promuovi» vuole la pagina (argomento obbligatorio, TSK-1266/1253): senza, il dialogo non si apre.
  await page.fill('#ev-promote-arg', 'wiki/index.md');
  await bottone(page, 'Promuovi una pagina').click();           // aperto col CLICK
  await page.waitForSelector('#conferma:not([hidden])');
  await attendi(300);
  const dlg = await page.evaluate(() => {
    const d = document.getElementById('conferma');
    const a = document.activeElement;
    const stile = getComputedStyle(a);
    return {
      modale: d.getAttribute('aria-modal'),
      focus: (a.textContent || '').trim(),
      anello: stile.outlineStyle !== 'none' && parseFloat(stile.outlineWidth) > 0,
      sfondo_inert: ['main', 'header', 'footer'].every((s) => document.querySelector(s)?.inert === true),
      testo: document.getElementById('conferma-testo').textContent,
      titolo: document.getElementById('conferma-titolo').textContent,
      nomi: [...d.querySelectorAll('button')].map((b) => b.getAttribute('aria-label') || b.textContent.trim()),
    };
  });
  prova('TSK-965', 'aria-modal-true', dlg.modale === 'true', dlg);
  prova('TSK-965', 'sfondo-inert', dlg.sfondo_inert, dlg);
  prova('TSK-965', 'focus-iniziale-su-annulla', /^Annulla/.test(dlg.focus), dlg);
  prova('TSK-965', 'anello-visibile-aperto-col-click', dlg.anello, dlg);
  prova('TSK-965', 'conseguenza-nomina-lo-oggetto', /Promuovi una pagina/.test(dlg.testo + ' ' + dlg.titolo), dlg);
  prova('TSK-965', 'pulsanti-con-oggetto', dlg.nomi.every((n) => /Promuovi una pagina/.test(n)), dlg);

  const lette = await page.evaluate(() => window.__annunci.filter((a) => /status/.test(a.testo)).length);
  prova('TSK-965', 'conseguenza-non-ripetuta-in-regione-live', lette === 0, { annunci_con_conseguenza: lette });

  const dentro = [];
  for (let i = 0; i < 5; i++) {
    await page.keyboard.press('Tab');
    dentro.push(await page.evaluate(() => !!document.activeElement.closest('#conferma')));
  }
  prova('TSK-965', 'tab-resta-nel-dialogo', dentro.every(Boolean), { dentro });
  await page.keyboard.press('Shift+Tab');
  prova('TSK-965', 'shift-tab-resta-nel-dialogo',
    await page.evaluate(() => !!document.activeElement.closest('#conferma')), {});

  await page.keyboard.press('Escape');
  await attendi(300);
  const esc = await page.evaluate(() => ({ chiuso: document.getElementById('conferma').hidden,
                                           focus: (document.activeElement.textContent || '').trim(),
                                           inert: document.querySelector('main').inert }));
  prova('TSK-965', 'escape-chiude-e-riporta-al-comando',
    esc.chiuso && /Promuovi/.test(esc.focus) && !esc.inert, esc);
  await page.context().close();

  // zoom 400%: 1280 px -> 320 px di larghezza CSS, 900 -> 225 di altezza
  const z = await nuovaPagina({ viewport: { width: 320, height: 225 } });
  // «Promuovi» vuole la pagina (argomento obbligatorio, TSK-1266/1253): senza, il dialogo non si apre.
  await z.fill('#ev-promote-arg', 'wiki/index.md');
  await bottone(z, 'Promuovi una pagina').click();
  await z.waitForSelector('#conferma:not([hidden])');
  await attendi(300);
  const r = await z.evaluate(() => {
    const dentro = (el) => { const b = el.getBoundingClientRect();
      return b.top >= 0 && b.left >= 0 && b.bottom <= innerHeight && b.right <= innerWidth; };
    return { titolo: dentro(document.getElementById('conferma-titolo')),
             testo: dentro(document.getElementById('conferma-testo')) &&
             document.getElementById('conferma-testo').scrollHeight <= document.getElementById('conferma-testo').clientHeight,
             annulla: dentro(document.getElementById('conferma-no')),
             pagina_scorre_oltre: document.documentElement.scrollWidth > innerWidth };
  });
  prova('TSK-965', 'zoom-400-titolo-e-conseguenza-visibili', r.titolo && r.testo && r.annulla, r);
  await z.context().close();
}

// ── TSK-966 — rete caduta ed errori del servizio ────────────────────────────
if (tocca('TSK-966')) {
  const page = await nuovaPagina();
  await page.route('**/api/invia', (r) => r.abort());
  await bottone(page, 'Controllo di salute').click();
  await attendi(800);
  const vis = await regioniVisibili(page);
  const corpo = await page.evaluate(() => document.body.innerText);
  prova('TSK-966', 'rete-caduta-su-comando-messaggio',
    vis.some((r) => /raggiung|connession|rete/i.test(r.testo)) && /non (e'|è) partit|potrebbe non|non avviat/i.test(corpo),
    { regioni_visibili: vis });
  await page.unroute('**/api/invia');
  await page.context().close();
}
if (tocca('TSK-966')) {
  const page = await nuovaPagina({ senzaCanale: true });
  await page.route('**/api/state', (r) => r.fulfill({ status: 500, body: 'boom' }));
  await page.locator('#ricarica').click();
  await attendi(800);
  const t = await page.evaluate(() => ({
    agg: document.getElementById('dati-stantii')?.textContent ?? document.getElementById('aggiornamento').textContent,
    corpo: document.body.innerText,
    // senza riquadri (TSK-1250) la sezione Fonti e' marcata stantia per intero
    stantia: document.getElementById('fonti-sintesi')?.getAttribute('data-stantio') ?? null,
  }));
  prova('TSK-966', 'errore-servizio-messaggio-comprensibile',
    !/Error:|TypeError|SyntaxError/.test(t.agg) && /servizio/i.test(t.agg), t);
  prova('TSK-966', 'dati-marcati-stantii',
    /non aggiornat|stantii|potrebbero non/i.test(t.corpo) && t.stantia === 'true', t);
  await page.unroute('**/api/state');
  await page.locator('#ricarica').click();
  // La lettura dello stato interroga i collettori e puo' durare piu' di un secondo.
  await page.waitForFunction(() => window.__annunci.some((a) => /ripristinat/i.test(a.testo)),
    null, { timeout: 10000 }).catch(() => {});
  const annunci = await page.evaluate(() => window.__annunci.map((a) => a.testo));
  prova('TSK-966', 'recupero-annunciato', annunci.some((x) => /ripristinat|di nuovo|tornat/i.test(x)), { annunci: annunci.slice(-4) });
  await page.context().close();
}

// ── TSK-967 — risposta vuota ────────────────────────────────────────────────
if (tocca('TSK-967')) {
  const page = await nuovaPagina();
  await bottone(page, 'Controllo di salute').click();
  await page.waitForSelector('#risposta:not([hidden])', { timeout: 12000 });
  await turnoLibero();
  const richieste = [];
  page.on('request', (r) => { if (r.url().includes('/api/rispondi')) richieste.push(r.url()); });
  await page.fill('#risposta-testo', '   ');
  await page.locator('#risposta button[type=submit]').click();
  await attendi(500);
  const s = await page.evaluate(() => {
    const c = document.getElementById('risposta-testo');
    const regioni = [...document.querySelectorAll('[role=alert],[aria-live],[role=status],[role=log]')]
      .map((e) => e.textContent.trim()).join(' | ');
    return { invalid: c.getAttribute('aria-invalid'), fuoco_sul_campo: document.activeElement === c, regioni };
  });
  prova('TSK-967', 'vuota-non-parte', richieste.length === 0, { richieste: richieste.length });
  prova('TSK-967', 'vuota-aria-invalid', s.invalid === 'true', s);
  prova('TSK-967', 'vuota-messaggio-annunciato', /scrivi|vuota|obbligator/i.test(s.regioni), s);
  prova('TSK-967', 'vuota-focus-sul-campo', s.fuoco_sul_campo, s);
  await page.context().close();
}

// ════════ Seconda ondata ════════════════════════════════════════════════════

const ETA = /\b\d+ (s|min|h) fa\b/;

// ── TSK-968 — stato ed eta' leggibili ───────────────────────────────────────
if (tocca('TSK-968')) {
  const page = await nuovaPagina();
  await attendi(1500);          // i collettori lenti hanno risposto: le righe sono assestate
  // L'annuncio dello stato delle fonti e' riassunto (al piu' uno ogni 15 s): si aspetta che
  // raggiunga la riga, senza un tempo fisso. Se non la raggiunge mai, il controllo sotto fallisce.
  await page.waitForFunction(() => {
    const riga = Number((document.getElementById('stato-fonti')?.textContent.match(/(\d+) non osservabil/) || [])[1] ?? 0);
    const ultimo = [...window.__annunci].reverse().find((a) => a.id === 'annuncio-fonti' && /non osservabil/.test(a.testo))?.testo ?? '';
    return riga === Number((ultimo.match(/\((\d+)\)/) || [])[1] ?? 0);
  }, null, { timeout: 20000 }).catch(() => {});
  const t = await page.evaluate(() => ({
    turno: document.getElementById('turno').innerText,
    agg: document.getElementById('aggiornamento').textContent,
    frase: document.getElementById('stato-frase').textContent,
    fonti: document.getElementById('stato-fonti')?.textContent ?? '',
    // TSK-1250: una riga per fonte nel settore Stato dei dati, con UNA riga di eta' (letta, e il dato
    // solo se vecchio: «letta: 2 s fa · dato di 15 min fa», il disegno approvato)
    riquadri: [...document.querySelectorAll('#pannello-stato .stato-riga')].map((r) => ({
      titolo: r.querySelector('.stato-titolo').textContent,
      osservabile: ['letta', 'stantia'].includes(r.dataset.stato),
      eta: [...r.querySelectorAll('.stato-eta-riga')].map((e) => e.textContent).filter((x) => /\bfa\b/.test(x)),
    })),
    assenti: document.querySelectorAll('#pannello-stato .stato-riga[data-stato="guasta"]').length,
    annuncio: [...window.__annunci].reverse().find((a) => a.id === 'annuncio-fonti' && /non osservabil/.test(a.testo))?.testo ?? '',
  }));
  prova('TSK-968', 'eta-accanto-allo-stato-del-turno', ETA.test(t.turno), { turno: t.turno });
  prova('TSK-968', 'ultima-lettura-e-un-eta-non-un-orologio',
    ETA.test(t.agg) && !/\d{1,2}:\d{2}/.test(t.agg), { aggiornamento: t.agg });
  const male = t.riquadri.filter((r) => r.eta.length !== 1);
  prova('TSK-968', 'una-sola-eta-per-riquadro', t.riquadri.length > 0 && male.length === 0, { righe_fuori_regola: male });
  prova('TSK-968', 'frase-di-testata-parla-della-factory',
    t.frase.length > 8 && !/\bfont[ei]\b/i.test(t.frase), { frase: t.frase });
  const n = Number((t.fonti.match(/(\d+) non osservabil/) || [])[1] ?? 0);
  const nAnnuncio = Number((t.annuncio.match(/\((\d+)\)/) || [])[1] ?? 0);
  prova('TSK-968', 'fonti-contate-come-lo-status',
    /Fonti:/.test(t.fonti) && n === t.assenti && n === nAnnuncio,
    { riga: t.fonti, marcatori_assenti: t.assenti, annuncio: t.annuncio });
  await page.context().close();
}

// ── TSK-969 — riquadro Sprint ───────────────────────────────────────────────
if (tocca('TSK-969')) {
  const page = await nuovaPagina();
  const file = readFileSync(resolve(import.meta.dirname, '../../management/kanban/sprint.md'), 'utf8');
  const atteso = (file.match(/^sprint_current:\s*(\d+)/m) || [])[1];
  // TSK-1250: lo stato e la provenienza dello sprint stanno nella sua riga del settore Stato dei dati;
  // il numero (scalare) sta nel Resoconto, i valori non scalari nei «Valori letti».
  await apriFonti(page);
  // Lo sprint e' una fonte lenta: il suo numero arriva nel Resoconto dopo la prima resa. Si aspetta la
  // condizione, con un tetto; se non arriva mai, il controllo sotto fallisce e lo dice.
  await page.waitForFunction(() => /Numero sprint\D{0,40}?\d+/.test((document.getElementById('pannello-plancia') || {}).textContent || ''),
    null, { timeout: 30000 }).catch(() => {});
  const r = await page.evaluate(() => {
    const riga = document.querySelector('#pannello-stato .stato-riga[data-fonte="sprint"]');
    const fonte = riga && riga.querySelector('.stato-fonte');
    const valori = riga && riga.querySelector('.stato-valori');
    const resoconto = (document.getElementById('pannello-plancia') || {}).textContent || '';
    return {
      valore: (resoconto.match(/Numero sprint\D{0,40}?(\d+)/) || [])[1] ?? null,
      fonte: fonte?.textContent ?? '',
      fonte_prima_delle_misure: !!(fonte && (!valori || (fonte.compareDocumentPosition(valori) & Node.DOCUMENT_POSITION_FOLLOWING))),
      letture_senza_dl: [...document.querySelectorAll('#pannello-stato .stato-misure > div')].filter((l) => !l.matches('div:has(> dt + dd)')).length,
    };
  });
  prova('TSK-969', 'valore-associato-all-etichetta-dt-dd', r.valore !== null && r.valore.startsWith(atteso ?? '?'),
    { dd: r.valore, atteso_da_sprint_md: atteso });
  prova('TSK-969', 'ogni-lettura-ha-dt-dd', r.letture_senza_dl === 0, { senza: r.letture_senza_dl });
  prova('TSK-969', 'fonte-cita-il-file', /management\/kanban\/sprint\.md/.test(r.fonte), { fonte: r.fonte });
  prova('TSK-969', 'fonte-vicina-al-titolo', r.fonte_prima_delle_misure ?? r.fonte_prima_delle_misure, r);
  await page.context().close();
}

// ── TSK-970 — navigazione per compartimenti e sezioni, pannelli e tabelle che scorrono ──
if (tocca('TSK-970')) {
  const page = await nuovaPagina();
  const nav = await page.evaluate(() => {
    const compartimenti = document.querySelector('nav[aria-label="Settori"]');
    const indice = document.querySelector('nav[aria-label="Sezioni della Panoramica"]');
    const link = (n) => (n ? [...n.querySelectorAll('a[href^="#"]')].map((a) => a.getAttribute('href')) : []);
    const plancia = document.querySelector('.cmpt[data-comp-id="panoramica"]');
    return {
      compartimenti: link(compartimenti), indice: link(indice),
      attesi: [...document.querySelectorAll('.cmpt[data-comp-id]')].map((c) => '#' + c.dataset.compId),
      h2: plancia ? [...plancia.querySelectorAll('.sezione h2')].map((h) => '#' + h.id) : [],
    };
  });
  prova('TSK-970', 'navigazione-per-compartimenti',
    nav.attesi.length === 6 && nav.attesi.every((id) => nav.compartimenti.includes(id)), nav);
  prova('TSK-970', 'navigazione-per-sezioni',
    nav.h2.length > 0 && nav.h2.every((id) => nav.indice.includes(id) || /glossario/.test(id)), nav);
  // Il link si cerca per destinazione, non per testo: la sezione puo' cambiare nome, l'`id` resta.
  const fonti = page.locator('nav[aria-label="Sezioni della Panoramica"] a[href="#t-fonti"]');
  if (await fonti.count()) {
    await fonti.click();
    const posizione = () => {
      const a = document.activeElement, r = a.getBoundingClientRect();
      const pannello = a.closest('.pannello'), rp = pannello ? pannello.getBoundingClientRect() : null;
      return { id: a.id, visibile: r.top >= 0 && r.top < innerHeight && (!rp || (r.top >= rp.top - 1 && r.top < rp.bottom)) };
    };
    // La sezione sta in fondo al pannello flessibile: lo scorrimento e' lungo e il Resoconto sopra puo'
    // ancora crescere. Si aspetta che la sezione sia in vista (con un tetto) invece di un tempo fisso.
    await page.waitForFunction((f) => { const d = (new Function(`return (${f})()`))(); return d.id === 't-fonti' && d.visibile; },
      posizione.toString(), { timeout: 4000 }).catch(() => {});
    const dove = await page.evaluate(posizione);
    prova('TSK-970', 'il-link-porta-il-fuoco-sulla-sezione', dove.id === 't-fonti' && dove.visibile, dove);
  } else {
    prova('TSK-970', 'il-link-porta-il-fuoco-sulla-sezione', false, { errore: 'nessun link a #t-fonti nell\'indice' });
  }
  await page.context().close();

  // Pannelli e tabelle: a pagina che scorre (480 px) e nell'applicazione a schermo intero
  // (1280x800, 1920x1080, 2560x1440: dal 1920 i pannelli della Plancia possono non scorrere).
  //
  // Sosta Tab su una regione che non scorre: e' inutile, salvo che la regione si comandi da tastiera.
  // Criterio DICHIARATO (non una lista di id): la regione dichiara i suoi tasti con `aria-keyshortcuts`
  // e almeno uno dei tasti dichiarati, premuto con il fuoco sulla regione, cambia il pannello che la
  // contiene. Dichiarare i tasti senza effetto non basta; avere un effetto senza dichiararlo neanche,
  // perche' chi arriva con il Tab non ha modo di saperlo. Contano solo gli elementi visibili.
  const scorrono = [], fermi = [], tagliate = [];
  // 2560x2880 (TSK-1248): con la colonna del contenuto a 60 rem i pannelli della Panoramica scorrono tutti fino a
  // 2560x1440; serve una vista alta perche' la guardia dei pannelli fermi abbia un pannello fermo da provare.
  for (const [larghezza, altezza] of [[480, 900], [1280, 800], [1920, 1080], [2560, 1440], [2560, 2880]]) {
    const p = await nuovaPagina({ viewport: { width: larghezza, height: altezza } });
    // Da TSK-1253 i comandi in evidenza sono 5 e «Tutti i comandi» e' un accordion chiuso: a pagina appena
    // aperta nessun pannello scorre. Si apre l'elenco lungo per avere un pannello che scorre da misurare.
    await p.evaluate(() => { const d = document.getElementById('tutti-comandi'); if (d) d.open = true; });
    await apriFonti(p);
    await attendi(1500);
    // ogni compartimento, non solo quello aperto: una sosta nel Grafo non si vede dalla Panoramica
    const inutili = [], comandate = [];
    for (const comp of ['panoramica', 'grafo-wiki', 'flusso-agenti', 'stato-dati', 'reparti', 'costi']) {
    await p.evaluate((c) => { location.hash = c; }, comp);
    await p.waitForFunction(() => document.documentElement.hasAttribute('data-pronto'), null, { timeout: 15000 }).catch(() => {});
    await attendi(400);
    const candidate = await p.evaluate(() => [...document.querySelectorAll('[tabindex="0"]')]
      .map((e, i) => ({ e, i }))
      .filter(({ e }) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
      .filter(({ e }) => !/^(A|BUTTON|INPUT|SELECT|TEXTAREA)$/.test(e.tagName))
      .filter(({ e }) => !(e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1))
      .map(({ e, i }) => ({ i, nome: e.getAttribute('aria-label') || e.tagName,
                            tasti: (e.getAttribute('aria-keyshortcuts') || '').trim() })));
    for (const c of candidate) {
      let risponde = false;
      for (const tasto of c.tasti ? c.tasti.split(/\s+/) : []) {  // tutti: a vista intera le frecce possono essere al limite
        const prima = await p.evaluate((i) => { const e = document.querySelectorAll('[tabindex="0"]')[i];
          e.focus(); const pan = e.closest('.pannello') || e.parentElement; return pan.innerHTML; }, c.i);
        await p.keyboard.press(tasto);
        await attendi(150);
        const dopo = await p.evaluate((i) => { const e = document.querySelectorAll('[tabindex="0"]')[i];
          const pan = e.closest('.pannello') || e.parentElement; return pan.innerHTML; }, c.i);
        if (dopo !== prima) { risponde = true; break; }
      }
      (risponde ? comandate : inutili).push(`${comp}: ` + (c.tasti && !risponde ? `${c.nome} (tasti dichiarati senza effetto: ${c.tasti})` : c.nome));
    }
    }
    await p.evaluate(() => { location.hash = 'panoramica'; });
    await attendi(400);
    prova('TSK-970', `regioni-che-non-scorrono-non-sono-tab-stop:${larghezza}`, inutili.length === 0,
      { inutili, comandate_da_tastiera: comandate,
        criterio: 'esclusa solo una regione con aria-keyshortcuts in cui un tasto dichiarato cambia il pannello' });
    if (larghezza > 480) {
      for (const x of await descriviPannelli(p)) (x.scorre ? scorrono : fermi).push({ vp: `${larghezza}x${altezza}`, ...x });
    }
    // Tabelle tagliate: in ogni viewport. Da TSK-1135 a 480 px vanno a capo; si tagliano nelle
    // colonne strette dei pannelli a 1920 e 2560. Dal TSK-1250 le tabelle delle fonti stanno nei
    // «Valori letti» del settore Stato dei dati (aperti da `apriFonti`): si misurano li'.
    await p.evaluate(() => { location.hash = 'stato-dati'; });
    await attendi(400);
    await p.locator('.scorrevole[data-scorre="true"]').first().waitFor({ timeout: 4000 }).catch(() => {});
    for (const x of await p.evaluate(() => [...document.querySelectorAll('.scorrevole')]
      .filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
      .filter((e) => e.scrollWidth > e.clientWidth + 1)
      .map((e) => { const st = getComputedStyle(e);
        return { nome: e.getAttribute('aria-label'), tabindex: e.getAttribute('tabindex'),
                 segnale: e.dataset.scorre === 'true' && st.borderTopStyle === 'dashed' &&
                          st.backgroundImage !== 'none' }; }))) tagliate.push({ vp: `${larghezza}x${altezza}`, ...x });
    await p.context().close();
  }
  if (!tagliate.length) {
    vuota('TSK-970', 'tabelle-tagliate-hanno-segnale-e-sono-raggiungibili', 'nessuna tabella tagliata a 480, 1280, 1920 ne\' 2560 px', {});
  } else {
    prova('TSK-970', 'tabelle-tagliate-hanno-segnale-e-sono-raggiungibili',
      tagliate.every((x) => x.segnale && x.tabindex === '0'), { tabelle: tagliate });
  }
  // Un pannello che scorre ha il segnale ai bordi (sfondi `local` + `scroll`) e una sosta: e'
  // esso stesso un punto di Tab o contiene un controllo. Uno che non scorre non ha `tabindex`.
  if (!scorrono.length) {
    vuota('TSK-970', 'pannelli-che-scorrono-hanno-segnale-e-sosta', 'nessun pannello scorre a 1280x800, 1920x1080 ne\' 2560x1440', { fermi });
  } else {
    prova('TSK-970', 'pannelli-che-scorrono-hanno-segnale-e-sosta',
      scorrono.every((x) => x.segnale && (x.tabindex === '0' || x.controlli > 0)), { scorrono });
  }
  if (!fermi.length) {
    vuota('TSK-970', 'pannelli-che-non-scorrono-non-hanno-tabindex', 'ogni pannello scorre a 1280x800, 1920x1080, 2560x1440 e 2560x2880', { scorrono });
  } else {
    prova('TSK-970', 'pannelli-che-non-scorrono-non-hanno-tabindex', fermi.every((x) => x.tabindex === null), { fermi });
  }
}

// ── TSK-971 — testo dell'interfaccia ────────────────────────────────────────
if (tocca('TSK-971')) {
  const page = await nuovaPagina();
  await bottone(page, 'Controllo di salute').click();
  await page.waitForFunction(() => window.__annunci.some((a) => /concluso/i.test(a.testo)), null, { timeout: 12000 }).catch(() => {});
  // I fatti del Resoconto arrivano dopo data-pronto, a ondate (0 subito, 14 dopo 3 s, 18 dopo 8 s nella
  // misura del 2026-11-23): leggere in un istante qualsiasi rendeva l'esito dipendente dal momento.
  // Si legge quando il Resoconto e' pronto e il numero dei fatti e' fermo (3 letture a 500 ms, tetto 15 s).
  await page.waitForSelector('[data-resoconto-pronto]', { timeout: 15000 }).catch(() => {});
  for (let i = 0, prec = -1, uguali = 0; i < 30 && uguali < 2; i++) {
    const n = await page.evaluate(() => document.querySelectorAll('.fatto').length);
    uguali = n === prec && n > 0 ? uguali + 1 : 0; prec = n;
    await attendi(500);
  }
  const t = await page.evaluate(async () => {
    // Citazioni (TSK-1115, 2026-11-23, riscrittura con motivo per 02 §6.4): un testo riportato
    // parola per parola da una fonte (report, log, skill) e' un dato, come `.coppie`, e
    // l'invariante «testo verbatim» vieta di correggerlo. Si salta SOLO se dichiara la fonte
    // (`data-verbatim` + `data-fonte`) e se il testo coincide con una stringa letta da
    // /api/state: senza fonte, o con un testo che la fonte non contiene, la guardia lo controlla.
    const letti = new Set();
    const raccogli = (v) => { if (typeof v === 'string') letti.add(v.trim());
      else if (v && typeof v === 'object') Object.values(v).forEach(raccogli); };
    try { raccogli(await (await fetch('/api/state', { cache: 'no-store' })).json()); } catch (e) { /* nessuna esclusione */ }
    const copia = document.body.cloneNode(true);
    const citate = [];   // dichiarate nell'esito (accenti e gergo), mai in silenzio
    copia.querySelectorAll('[data-verbatim][data-fonte]').forEach((n) => {
      if (n.dataset.fonte && letti.has(n.textContent.trim())) {
        citate.push(`${n.dataset.fonte}: ${n.textContent.trim().slice(0, 60)}`);
        n.remove();
      }
    });
    copia.querySelectorAll('script,.scorrevole,.coppie,.azioni-turno,.glossario,#turno .valore + *').forEach((n) => n.remove());
    // PROVENIENZA DEL DATO (decisione del coordinamento EP-118, 2026-11-23): il percorso della fonte di
    // un fatto (es. management/kanban/**/TSK-*.md) e' la provenienza che l'invariante «ogni dato porta
    // fonte ed eta'» impone di mostrare, non testo da riscrivere. Criterio: si esclude SOLO il nodo di
    // testo diretto di `.fatto > .meta`, che fonteEdEta() (vista/pannelli/plancia.js) scrive con
    // nodo.fonte prima dell'eta'; l'eta' e il resto del fatto restano controllati. Conteggio e campione
    // nel dettaglio: non e' un passaggio pulito.
    const fonti = [];
    copia.querySelectorAll('.fatto > .meta').forEach((m) => {
      const n = [...m.childNodes].find((x) => x.nodeType === 3 && x.textContent.trim() && x.textContent.trim() !== '·');
      if (n) { fonti.push(n.textContent.trim()); n.remove(); }
    });
    const testo = copia.textContent.replace(/\s+/g, ' ');
    // DEROGA DICHIARATA (TSK-1108, concordata con la chat E): le descrizioni del catalogo dei comandi
    // sono il testo di CAPABILITIES.md reso com'e' e contengono gergo che una persona legge davvero.
    // Il controllo sul gergo le esclude, ma il dettaglio riporta parole e occorrenze escluse nel campo
    // `deroga`: non e' un passaggio pulito. Correzione vera alla fonte, fuori da EP-118 (gap di chiusura).
    // Gli aiuti degli argomenti (TSK-1253) sono la sintassi del comando, come le descrizioni: esclusi allo stesso modo.
    const esclusi = [...copia.querySelectorAll('#elenco-comandi .cmd-descrizione, #azioni .comando-descrizione, .argomento label, .argomento-aiuto')];
    const testoEscluso = esclusi.map((n) => n.textContent).join(' ').replace(/\s+/g, ' ');
    esclusi.forEach((n) => n.remove());
    const testoPlancia = copia.textContent.replace(/\s+/g, ' ');
    const h = (sel) => [...document.querySelectorAll(sel)].map((x) => x.textContent.trim());
    const nomi = [...document.querySelectorAll('#azioni button')].map((b) => {
      const c = b.cloneNode(true); c.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove());
      return { nome: (b.getAttribute('aria-label') || c.textContent).trim(), visibile: c.textContent.trim(),
               descritto_da: (b.getAttribute('aria-describedby') || '').split(' ').filter(Boolean)
                 .map((id) => document.getElementById(id)?.textContent ?? '').join(' ') };
    });
    return { testo, testoPlancia, testoEscluso, fonti, annunci: window.__annunci.map((a) => a.testo), titoli: h('h2,h3'),
             glossario: h('.glossario dt'), nomi, citate };
  });
  const citazioni = { citazioni_escluse: t.citate.length, campione: t.citate.slice(0, 5),
    criterio: 'data-verbatim + data-fonte + testo identico a una stringa di /api/state' };
  const apostrofi = (x) => x.match(/[A-Za-z]'(?=[\s.,;:)»]|$)/g) || [];
  prova('TSK-971', 'accenti-veri-nel-testo-della-pagina', apostrofi(t.testo).length === 0,
    { trovati: apostrofi(t.testo).slice(0, 6), contesto: (t.testo.match(/.{20}[A-Za-z]'(?=[\s.,;:)»]|$)/g) || []).slice(0, 4),
      ...citazioni });
  prova('TSK-971', 'accenti-veri-negli-annunci', t.annunci.every((a) => apostrofi(a).length === 0),
    { annunci: t.annunci.filter((a) => apostrofi(a).length) });
  const PAROLE_GERGO = ['turno', 'direttiva', 'runtime', 'transcript', 'claim', 'ciclo di push', 'dev-protocol', 'TSK'];
  const reGergo = (g, globale) => new RegExp(`\\b${g}\\b`, (g === 'TSK' ? '' : 'i') + (globale ? 'g' : ''));
  const gergo = PAROLE_GERGO.filter((g) => reGergo(g).test(t.testoPlancia));
  const escluse = Object.fromEntries(PAROLE_GERGO
    .map((g) => [g, (t.testoEscluso.match(reGergo(g, true)) || []).length]).filter(([, n]) => n > 0));
  prova('TSK-971', 'gergo-non-definito-fuori-dal-glossario', gergo.length === 0, { termini: gergo, ...citazioni,
    provenienza_esclusa: { fonti: t.fonti.length, campione: t.fonti.slice(0, 3),
      criterio: 'solo il testo diretto di .fatto > .meta (la fonte scritta da fonteEdEta), non l\'eta\' ne\' il fatto' },
    ...(Object.keys(escluse).length ? { deroga: { motivo: 'descrizioni dei comandi rese da CAPABILITIES.md con gergo (TSK-1108; correzione alla fonte fuori da EP-118)',
      parole: escluse, occorrenze: Object.values(escluse).reduce((a, b) => a + b, 0) } } : {}) });
  prova('TSK-971', 'glossario-presente', t.glossario.length >= 5, { voci: t.glossario });
  prova('TSK-971', 'un-solo-nome-per-i-comandi',
    t.titoli.filter((x) => /^Comandi$/.test(x)).length === 1 && !t.titoli.some((x) => /Avvia lavoro|direttiv/i.test(x)),
    { titoli: t.titoli });
  prova('TSK-971', 'nomi-accessibili-brevi-e-uguali-al-visibile',
    t.nomi.every((n) => n.nome === n.visibile && n.nome.length <= 40) && t.nomi.every((n) => n.descritto_da.length > 10),
    { nomi: t.nomi });
  const stato = await (await fetch(new URL('/api/state', url))).json();
  const sessione = stato.panels.find((p) => p.key === 'sessione');
  const percorsi = [];
  for (const l of (sessione?.readings ?? [])) {
    if (Array.isArray(l.value)) l.value.forEach((v) => v && v.su && percorsi.push(v.su));
    else if (l.value && typeof l.value === 'object') percorsi.push(...Object.keys(l.value));
  }
  // Il vecchio taglio cadeva a 54 e a 70 caratteri, in mezzo a una parola; il nuovo accorcia ai separatori e lo dichiara con «…».
  const tagliati = percorsi.filter((x) => (x.length === 54 || x.length === 70) && !x.startsWith('…') && !x.endsWith('…'));
  prova('TSK-971', 'percorsi-non-tagliati-a-meta-parola', tagliati.length === 0, { tagliati: tagliati.slice(0, 3), esaminati: percorsi.length });
  await page.context().close();
  await turnoLibero();
}

// ── TSK-972 — comando disabilitato ──────────────────────────────────────────
if (tocca('TSK-972')) {
  const page = await nuovaPagina();
  const v = await page.evaluate(() => {
    const b = document.getElementById('voce-toggle');
    const contrasto = (el) => {
      // `color(srgb r g b)` (da un color-mix) ha i canali 0-1, `rgb()` 0-255 (TSK-1258)
      const lum = (c) => { const scala = /^color\(srgb\b/.test(c) ? 1 : 255;
        const [r, g, bl] = c.replace(/^color\(srgb\b/, '').match(/[\d.]+/g).slice(0, 3).map(Number)
        .map((x) => { x /= scala; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl; };
      let bg = getComputedStyle(el).backgroundColor, n = el;
      while ((bg === 'rgba(0, 0, 0, 0)' || !bg) && n.parentElement) { n = n.parentElement; bg = getComputedStyle(n).backgroundColor; }
      const [a, c] = [lum(getComputedStyle(el).color), lum(bg)].sort((x, y) => y - x);
      return (a + 0.05) / (c + 0.05);
    };
    const pastiglia = b.querySelector('.pastiglia');
    const motivo = (b.getAttribute('aria-describedby') || '').split(' ').filter(Boolean)
      .map((id) => document.getElementById(id)?.textContent ?? '').join(' ');
    return { bloccato: b.getAttribute('aria-disabled') === 'true' || b.disabled, disabled_html: b.disabled, tabindex: b.tabIndex,
             motivo, opacita: getComputedStyle(b).opacity, contrasto_testo: contrasto(b),
             contrasto_pastiglia: pastiglia ? contrasto(pastiglia) : null,
             corpo_pastiglia: pastiglia ? parseFloat(getComputedStyle(pastiglia).fontSize) : null };
  });
  if (!v.bloccato) {
    prova('TSK-972', 'canale-vocale-non-bloccato-nell-ambiente', true, { nota: 'canale disponibile: controllo non applicabile', ...v });
  } else {
    prova('TSK-972', 'voce-aria-disabled-e-non-disabled', !v.disabled_html && v.tabindex === 0, v);
    prova('TSK-972', 'voce-motivo-collegato-e-comprensibile',
      v.motivo.length > 10 && !/piper|dipendenza/i.test(v.motivo), { motivo: v.motivo });
    prova('TSK-972', 'voce-testo-leggibile',
      v.opacita === '1' && v.contrasto_testo >= 4.5 && v.contrasto_pastiglia >= 4.5 && v.corpo_pastiglia >= 12, v);
    // Il canale vocale sta nelle Impostazioni (TSK-1252): l'icona della barra apre il foglio e porta il fuoco
    // sul titolo; il Tab dal titolo deve arrivare al canale vocale bloccato, che resta nell'ordine del Tab.
    const secondoClick = await apriImpostazioni(page);
    await page.locator('#voce-toggle').waitFor({ state: 'visible', timeout: 10000 }).catch(() => {});
    const aperto = await page.evaluate(() => document.querySelector('#impostazioni-btn')?.getAttribute('aria-expanded'));
    const partenza = await page.evaluate(() => document.activeElement.id);
    let raggiunto = false;
    const passi = [];
    let premuti = 0;
    const TETTO = 4;   // titolo -> «Chiudi» -> canale vocale: due soste, con margine
    for (let i = 0; i < TETTO && !raggiunto; i++) {
      await page.keyboard.press('Tab'); premuti++;
      const dove = await page.evaluate(() => document.activeElement.id || document.activeElement.tagName);
      passi.push(dove); raggiunto = dove === 'voce-toggle';
    }
    prova('TSK-972', 'voce-raggiungibile-da-tab', raggiunto && partenza === 'impostazioni-titolo',
      { aria_expanded: aperto, secondo_click: secondoClick, partenza, tab_premuti: premuti, tetto: TETTO, passi });
    await page.keyboard.press('Escape');
  }
  // Con un lavoro in corso i comandi NON si bloccano piu' (EP-121 TSK-1240): restano attivi e la
  // nota dice che le nuove azioni vanno in coda. Era «comando-bloccato-dal-lavoro-dice-perche».
  await bottone(page, 'Controllo di salute').click();
  // Il lavoro dura poco: si rilegge lo stato con «Ricarica» finche' la nota dice «in corso».
  let nota = '';
  for (let i = 0; i < 6; i++) {
    await attendi(200);
    await page.locator('#ricarica').click();
    await attendi(150);
    nota = await page.evaluate(() => document.getElementById('scrittura-stato')?.textContent ?? '');
    if (/in corso/.test(nota)) break;
  }
  const c = await page.evaluate(() => [...document.querySelectorAll('#azioni button')].map((b) => ({
    bloccato: b.getAttribute('aria-disabled') === 'true', opacita: getComputedStyle(b).opacity })));
  prova('TSK-972', 'comando-col-lavoro-in-corso-va-in-coda-e-lo-dice',
    /in corso/.test(nota) && /vanno in coda/.test(nota) && c.length > 0 && c.every((x) => !x.bloccato && x.opacita === '1'),
    { nota, comandi: c });
  await page.context().close();
  await turnoLibero();
}

// ── TSK-973 — regioni live distinte, alto contrasto ─────────────────────────
if (tocca('TSK-973')) {
  const page = await nuovaPagina();
  await attendi(1500);
  const live = await page.evaluate(() => ({
    azioni: document.getElementById('annuncio')?.getAttribute('aria-live'),
    fonti: document.getElementById('annuncio-fonti')?.getAttribute('aria-live'),
    fonti_testo: document.getElementById('annuncio-fonti')?.textContent ?? '',
    azioni_testo: document.getElementById('annuncio')?.textContent ?? '' }));
  prova('TSK-973', 'due-regioni-live-distinte', live.azioni === 'polite' && live.fonti === 'polite', live);
  prova('TSK-973', 'stato-fonti-solo-nella-sua-regione',
    /non osservabil/.test(live.fonti_testo) && !/non osservabil/.test(live.azioni_testo), live);
  await apriImpostazioni(page);
  await page.locator('#mascotte-toggle').click();
  await attendi(400);
  const dopo = await page.evaluate(() => ({ azioni: document.getElementById('annuncio').textContent,
                                            fonti: (document.getElementById('annuncio-fonti')?.textContent ?? '') }));
  prova('TSK-973', 'azione-non-sovrascrive-lo-stato-delle-fonti',
    /Mascotte/.test(dopo.azioni) && dopo.fonti === live.fonti_testo, { dopo, prima: live.fonti_testo });
  await page.route('**/api/state', (r) => r.fulfill({ status: 500, body: 'boom' }));
  await page.locator('#ricarica').click();
  await attendi(600);
  // Un aggiornamento gia' in volo puo' chiudersi dopo e annunciare il ripristino: si guarda
  // la storia degli annunci, non l'ultimo.
  const guasto = await page.evaluate(() => ({
    nelle_fonti: window.__annunci.some((a) => a.id === 'annuncio-fonti' && /servizio/i.test(a.testo)),
    nelle_azioni: window.__annunci.some((a) => a.id === 'annuncio' && /servizio/i.test(a.testo)) }));
  prova('TSK-973', 'guasto-di-lettura-nella-regione-delle-fonti', guasto.nelle_fonti && !guasto.nelle_azioni, guasto);
  await page.unroute('**/api/state');
  await page.context().close();

  const hc = await nuovaPagina({ forcedColors: 'active' });
  const firma = (id) => hc.evaluate((i) => { const s = getComputedStyle(document.getElementById(i));
    return [s.borderTopWidth, s.borderTopStyle, s.color, s.backgroundColor].join('|'); }, id);
  // Lo STESSO pulsante premuto e non premuto: confrontarne due diversi mescolerebbe lo stato
  // premuto con altre differenze (per esempio un canale non disponibile).
  const premuto = await hc.evaluate(() => document.getElementById('mascotte-toggle').getAttribute('aria-checked'));
  const acceso = await firma('mascotte-toggle');
  await apriImpostazioni(hc);
  await hc.locator('#mascotte-toggle').click();
  await attendi(300);
  const spento = await firma('mascotte-toggle');
  prova('TSK-973', 'forced-colors-premuto-si-distingue',
    premuto === 'true' && acceso !== spento, { premuto: acceso, non_premuto: spento });
  // «Promuovi» vuole la pagina (argomento obbligatorio, TSK-1266/1253): senza, il dialogo non si apre.
  await hc.fill('#ev-promote-arg', 'wiki/index.md');
  await bottone(hc, 'Promuovi una pagina').click();
  await hc.waitForSelector('#conferma:not([hidden])');
  const [si, no] = [await firma('conferma-si'), await firma('conferma-no')];
  prova('TSK-973', 'forced-colors-procedi-e-annulla-si-distinguono', si !== no, { procedi: si, annulla: no });
  await hc.context().close();
}

// ── TSK-1099 — guscio a compartimenti: navigazione e cassetto ──────────────
if (tocca('TSK-1099')) {
  const statoGuscio = (page) => page.evaluate(() => ({
    hash: location.hash, fuoco: document.activeElement.id,
    aperti: [...document.querySelectorAll('.cmpt[data-comp-id]')].filter((c) => !c.hidden).map((c) => c.dataset.compId),
    correnti: [...document.querySelectorAll('[aria-current="page"]')].map((a) => a.dataset.nav),
    annuncio: document.getElementById('annuncio-compartimento')?.textContent ?? '',
    espanso: document.getElementById('nav-btn')?.getAttribute('aria-expanded'),
    inerti: document.querySelectorAll('[inert]').length,
  }));
  const page = await nuovaPagina({ viewport: { width: 1280, height: 800 } });
  const visti = [];
  for (const id of ['grafo-wiki', 'flusso-agenti', 'stato-dati', 'reparti', 'costi', 'panoramica']) {
    await apriMenu(page);
    await page.locator(`nav[aria-label="Settori"] a[href="#${id}"]`).click();
    await attendi(150);
    const s = await statoGuscio(page);
    visti.push({ id, ok: s.hash === `#${id}` && s.fuoco === `h-${id}` && s.aperti.join() === id &&
                         s.correnti.join() === id && s.annuncio.length > 0, ...s });
  }
  prova('TSK-1099', 'la-voce-apre-il-compartimento-e-porta-il-fuoco-sul-titolo', visti.every((v) => v.ok), { visti });
  await page.context().close();

  const tel = await nuovaPagina({ viewport: { width: 375, height: 812 }, hasTouch: true });
  await tel.locator('#nav-btn').click();
  await attendi(200);
  const aperto = await tel.evaluate(() => ({ espanso: document.getElementById('nav-btn').getAttribute('aria-expanded'),
    fuoco_dentro: !!document.activeElement.closest('#nav'), main_inerte: document.querySelector('main').inert,
    velo: !document.getElementById('scrim').hidden }));
  const soste = [];
  for (let i = 0; i < 8; i++) {
    await tel.keyboard.press('Tab');
    soste.push(await tel.evaluate(() => !!document.activeElement.closest('#nav')));
  }
  await tel.keyboard.press('Escape');
  await attendi(150);
  const esc = await statoGuscio(tel);
  prova('TSK-1099', 'cassetto-modale-sotto-64-rem',
    aperto.espanso === 'true' && aperto.fuoco_dentro && aperto.main_inerte && aperto.velo && soste.every(Boolean) &&
    esc.espanso === 'false' && esc.fuoco === 'nav-btn' && esc.inerti === 0, { aperto, soste, esc });
  // La voce del compartimento gia' aperto chiude il cassetto come le altre.
  await tel.locator('#nav-btn').click();
  await attendi(150);
  await tel.locator('#nav-ul a[aria-current="page"]').tap();
  await attendi(200);
  const corrente = await statoGuscio(tel);
  prova('TSK-1099', 'la-voce-corrente-chiude-il-cassetto',
    corrente.espanso === 'false' && corrente.inerti === 0 && /^h-/.test(corrente.fuoco), corrente);
  await tel.context().close();
}

await browser.close();
console.log(JSON.stringify({ esiti }, null, 1));
