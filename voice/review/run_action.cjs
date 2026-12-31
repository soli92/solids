// Generic runner of an action of the list produced by page_actions.cjs, with the effect observed.
//
// It decides nothing: it receives an action already chosen (id of the list) and runs it on the page.
// Every run returns { azione, effetto_osservato }, where the effect is MEASURED by comparing the page
// before and after, not deduced from the fact that the click started:
//   effetto: 'compartimento' | 'dettaglio' | 'stato' | 'nessuno' | 'non eseguita'
// «dettaglio» = the clicked control declares the region it governs (`aria-controls`) and the title of that
// region changed: the detail of another entry was opened (card of Reparti, TSK-1236).
// «nessuno» = the action started but the page is identical: it is not a success.
// «non eseguita» = there was no valid attempt (id outside the list, inert or hidden element...)
// and `perche` says why.
//
// The field names of the actions and of the results (`tipo`, `id`, `testo`, `verso`, `larghezza`,
// `altezza`, `azione`, `effetto_osservato`, `effetto`, `compartimento`, `da`, `titolo`, `cambiato`,
// `perche`) and the effect values are the wire format shared with the model bridge, the navigator and the
// tests: they are written as quoted keys and strings and stay as they are.
//
// As a module: const { openWindow, run } = require('./run_action.cjs');
// Actions: { tipo: 'attiva'|'vai-a', id } | { tipo: 'scrivi', id, testo } |
//          { tipo: 'scorri', verso: 'su'|'giu' } | { tipo: 'ridimensiona', larghezza, altezza }
'use strict';
const { open, list } = require('./page_actions.cjs');

const EFFECT_WAIT_MS = 1500;   // cap on the wait for a condition, not a fixed time
// Cap on Playwright's actionability wait (visible, stable, receives events), not a fixed time. The list only
// offers controls that are visible now, so the cap matters only for a control that never becomes clickable.
// At 1.5 s a slow page timed the click out and a reachable control came back «non eseguita» (TSK-1346).
const CLICK_WAIT_MS = 10000;

// Observable snapshot of the page, taken in the page. `controlled`: id of the region that the
// activated control declares in `aria-controls`; if there is one, its title is read.
function snapshot(controlled) {
  const s = document.querySelector('section[data-comp-id]:not([hidden])');
  const scroll = Math.round(Math.max(scrollY, ...Array.from(document.querySelectorAll('*')).map((e) => e.scrollTop)));
  const states = Array.from(document.querySelectorAll(
    '[aria-expanded],[aria-pressed],[aria-checked],[aria-selected],[aria-current],details,input,textarea,select'))
    // Only what can be seen: a hidden sector changes on its own when the data arrive (the «Valori
    // letti» of Stato dei dati appear when a slow source answers, TSK-1250) and it is not an effect
    // of the action.
    .filter((e) => !e.closest('[hidden]'))
    .map((e) => [e.id || e.tagName, e.getAttribute('aria-expanded'), e.getAttribute('aria-pressed'),
      e.getAttribute('aria-checked'), e.getAttribute('aria-selected'), e.getAttribute('aria-current'),
      e.tagName === 'DETAILS' ? e.open : null, 'value' in e ? e.value : null].join('|')).join('\n');
  // Title of the controlled region: aria-labelledby, otherwise the first heading. Not the whole text,
  // which has live data; a title changes only if the entry shown changes.
  let detail = null;
  const r = controlled ? document.getElementById(controlled) : null;
  if (r) {
    const titleId = (r.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean)[0];
    const t = (titleId && document.getElementById(titleId)) || r.querySelector('h1,h2,h3,h4,h5,h6');
    detail = t ? t.textContent.trim() : null;
  }
  return { hash: location.hash, section: s ? s.getAttribute('data-comp-id') : null,
    width: innerWidth, height: innerHeight, scroll, states, detail };
  // The text of the page does not enter: the dashboard has live data (times, counters) that change on
  // their own and would give an «effect» to any action.
}

// Page that follows the real window (no fixed viewport): needed to resize.
async function setWindow(page, width, height) {
  const cdp = await page.context().newCDPSession(page);
  try {
    const { windowId } = await cdp.send('Browser.getWindowForTarget');
    await cdp.send('Browser.setWindowBounds', { windowId, bounds: { windowState: 'normal' } });
    await cdp.send('Browser.setWindowBounds', { windowId, bounds: { width, height } });
  } finally { await cdp.detach().catch(() => {}); }
}

async function openWindow(browser, url, width = 1280, height = 800) {
  const page = await browser.newPage({ viewport: null });
  await setWindow(page, width, height);
  await page.goto(url);
  await page.waitForSelector('html[data-pronto]', { state: 'attached', timeout: 15000 });
  // The Resoconto arrives in waves after `data-pronto` (up to ~8 s): a wave of it inside the observation
  // window passed for the effect of the action. Its signal is awaited, with a cap; a page
  // without a Resoconto will never have it and the run goes on.
  await page.waitForSelector('[data-resoconto-pronto]', { state: 'attached', timeout: 15000 }).catch(() => {});
  page.__actions = new Map();
  await waitForStablePage(page);
  return page;
}

// The dashboard completes parts of itself after the ready signal: a snapshot taken right away
// contains that completion and would mistake it for the effect of the action. The condition is awaited
// (the snapshot does not change any more for a few consecutive rounds), with a cap.
async function waitForStablePage(page, rounds = 4, cap = 10000) {
  const end = Date.now() + cap;
  let last = null, same = 0;
  while (same < rounds && Date.now() < end) {
    const f = await page.evaluate(snapshot);
    const key = JSON.stringify([f.hash, f.section, f.states]);
    same = key === last ? same + 1 : 0;
    last = key;
    await page.waitForTimeout(100);
  }
}

// Resolves the structural key of the registry into the element.
function byKey(key) {
  if (key.startsWith('nav:')) return document.querySelector('[data-nav="' + key.slice(4) + '"]');
  const [head, ...rest] = key.split('>');
  let n = head === 'html' ? document.documentElement : document.getElementById(head.slice(1));
  for (const seg of rest) {
    if (!n) return null;
    const m = /^(.+)\[(\d+)\]$/.exec(seg);
    n = Array.from(n.children).filter((c) => c.tagName.toLowerCase() === m[1])[+m[2]] || null;
  }
  return n;
}

// Snapshot fields that count as a change of state, with the name they are reported under (`cambiato`).
const CHANGED_FIELDS = [['hash', 'hash'], ['width', 'larghezza'], ['height', 'altezza'], ['scroll', 'scroll'],
  ['states', 'stati']];

function diff(before, after) {
  if (before.section !== after.section) {
    return { 'effetto': 'compartimento', 'compartimento': after.section, 'da': before.section };
  }
  if (after.detail && after.detail !== before.detail) {
    return { 'effetto': 'dettaglio', 'titolo': after.detail, 'da': before.detail, 'compartimento': after.section };
  }
  const changed = CHANGED_FIELDS.filter(([k]) => before[k] !== after[k]).map(([, name]) => name);
  if (changed.length) return { 'effetto': 'stato', 'cambiato': changed, 'compartimento': after.section };
  return { 'effetto': 'nessuno', 'compartimento': after.section };
}

// Waits for the page to differ from the initial snapshot; if it does not within the cap, it is «nessuno».
async function observe(page, before, controlled) {
  const end = Date.now() + EFFECT_WAIT_MS;
  for (;;) {
    const after = await page.evaluate(snapshot, controlled);
    const d = diff(before, after);
    if (d['effetto'] !== 'nessuno' || Date.now() > end) return d;
    await page.waitForTimeout(50);
  }
}

// Closes again the sectors menu opened by the runner, if the choice has not already closed it (modal drawer).
async function closeMenuIfOpen(page) {
  await page.evaluate(() => {
    const btn = document.getElementById('nav-btn');
    if (btn && btn.getAttribute('aria-expanded') === 'true') btn.click();
  });
}

const notRun = (action, why) => ({ 'azione': action, 'effetto_osservato': { 'effetto': 'non eseguita', 'perche': why } });

async function run(page, action) {
  const registry = page.__actions || (page.__actions = new Map());
  const before = await page.evaluate(snapshot);
  const withEffect = (r) => ({ 'azione': action, 'effetto_osservato': r });
  const type = action['tipo'];

  if (type === 'ridimensiona') {
    const width = action['larghezza'], height = action['altezza'];
    if (!(width > 0 && height > 0)) return notRun(action, 'misure non valide');
    try { await setWindow(page, width, height); } catch (e) {
      return notRun(action, 'finestra non ridimensionabile: ' + e.message);
    }
    return withEffect(await observe(page, before));
  }

  if (type === 'scorri') {
    if (action['verso'] !== 'su' && action['verso'] !== 'giu') return notRun(action, 'verso non valido');
    await page.mouse.move(before.width / 2, before.height / 2);
    await page.mouse.wheel(0, action['verso'] === 'su' ? -600 : 600);
    return withEffect(await observe(page, before));
  }

  if (type === 'attiva' || type === 'vai-a' || type === 'scrivi') {
    // The list of the moment: an id that is not among the controls reachable now is not run.
    const actions = (await list(page))['azioni'];
    if (!actions.some((a) => a.id === action['id'])) return notRun(action, 'controllo non disponibile ora: ' + action['id']);
    const entry = [...registry.entries()].find(([, id]) => id === action['id']);
    const h = entry && await page.evaluateHandle(byKey, entry[0]);
    const el = h && h.asElement();
    if (!el) return notRun(action, 'controllo non trovato nella pagina: ' + action['id']);
    // Only for a click: typing in a field that controls a list (search) filters it, it does not open a detail.
    const controlled = type === 'scrivi' ? null
      : ((await el.getAttribute('aria-controls')) || '').split(/\s+/).filter(Boolean)[0] || null;
    let beforeControlled = controlled ? await page.evaluate(snapshot, controlled) : before;
    // Control of the closed sectors menu (TSK-1271): the menu is opened and the control is clicked. If the
    // choice changed sector and the menu stayed open (from 840 px it does not close by itself), it is
    // closed again: the page stays as it was, except the sector; so even if the click had no effect. If it
    // changed something else (for example it opened a panel that sits in the menu) the menu stays open,
    // because what opened must be seen. The effect measured is the control's, not the opening of the menu.
    const openedHere = type !== 'scrivi' && await el.evaluate((n) => {
      const btn = document.getElementById('nav-btn');
      if (!btn || !n.closest('#' + (btn.getAttribute('aria-controls') || '-'))) return false;
      if (btn.getAttribute('aria-expanded') === 'true') return false;
      btn.click();
      return true;
    });
    if (openedHere) {
      await page.waitForFunction((n) => n.checkVisibility({ checkVisibilityCSS: true }), el, { timeout: CLICK_WAIT_MS })
        .catch(() => {});
      // Opening the menu is a means, not the effect: the snapshot is taken again with the menu open and the
      // page still. From 840 px the menu pushes the content and the dashboard reacts to the new width after
      // a moment (details that open or close): without waiting, that reaction passed for an effect.
      await waitForStablePage(page, 4, 3000);
      beforeControlled = await page.evaluate(snapshot, controlled);
    }
    try {
      if (type === 'scrivi') {
        if (typeof action['testo'] !== 'string') return notRun(action, 'manca il testo');
        await el.fill(action['testo'], { timeout: CLICK_WAIT_MS });
      } else {
        await el.click({ timeout: CLICK_WAIT_MS });
      }
    } catch (e) {
      if (openedHere) await closeMenuIfOpen(page);
      return notRun(action, 'il controllo non e\' azionabile: ' + String(e.message).split('\n')[0]);
    }
    const effect = await observe(page, beforeControlled, controlled);
    // Sector changed, or no effect: the menu opened from here is closed again (never a menu left open for nothing).
    if (openedHere && (effect['effetto'] === 'compartimento' || effect['effetto'] === 'nessuno')) await closeMenuIfOpen(page);
    return withEffect(effect);
  }
  return notRun(action, 'tipo di azione sconosciuto: ' + type);
}

module.exports = { openWindow, open, list, run, snapshot };
