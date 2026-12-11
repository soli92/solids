// Elenco delle azioni disponibili in una pagina, ricavato dall'albero di accessibilita'.
//
// Serve al passo che trasforma una frase in un comando: al modello cloud vanno solo la frase e
// questo elenco (ruolo + nome accessibile + id), mai il contenuto della pagina. L'elenco non si
// legge dal sorgente della pagina: si chiede al browser, che e' l'unico a sapere che cosa e'
// davvero raggiungibile (display:none, <details> chiuso, parti inerti).
//
// Uso:
//   node voice/review/azioni_pagina.cjs --url <url> [--larghezza 1280 --altezza 800] [--prima <js>]
// Come modulo: const { apri, elenca } = require('./azioni_pagina.cjs');
//
// Forma dell'uscita: vedi azioni.schema.json.
//
// Gli id sono stabili per la sessione (la pagina aperta): derivano dalla posizione strutturale
// dell'elemento (id, data-nav, altrimenti il percorso fra i fratelli), mai dal testo, che puo'
// portare dati vivi e cambiare fra una lettura e l'altra.
//
// Menu dei settori chiuso (TSK-1248, TSK-1271): le voci dei settori non sono nell'albero di accessibilita'
// finche' il pulsante «Settori» non apre il menu. Si riportano lo stesso, subito dopo il pulsante, con
// `dove: "nel menu Settori"`: esegui_azione.cjs apre il menu prima di cliccarle, cosi' andare a un settore
// resta un comando solo. Vale per i controlli del menu che hanno una chiave strutturale (le voci dei
// settori, `data-nav`; i pulsanti con `id`), non per «Chiudi i settori», che a menu
// chiuso non ha senso. Un controllo nascosto per conto suo (display:none, [hidden]) non si riporta.
'use strict';
const path = require('path');

const RUOLI = new Set(['button', 'link', 'tab', 'switch', 'checkbox', 'radio', 'textbox', 'searchbox',
  'combobox', 'slider', 'spinbutton', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option',
  'DisclosureTriangle']);
const RUOLO_ESTERNO = { DisclosureTriangle: 'button' };

// Eseguita nella pagina sul nodo dell'albero di accessibilita': chiave strutturale e visibilita'.
function sulNodo() {
  const el = this;
  const percorso = (n) => {
    if (n.id) return '#' + n.id;
    if (n === document.documentElement) return 'html';
    const fratelli = Array.from(n.parentElement.children).filter((c) => c.tagName === n.tagName);
    return percorso(n.parentElement) + '>' + n.tagName.toLowerCase() + '[' + fratelli.indexOf(n) + ']';
  };
  const chiave = el.id ? '#' + el.id : (el.dataset && el.dataset.nav ? 'nav:' + el.dataset.nav : percorso(el));
  const visibile = el.checkVisibility({ checkVisibilityCSS: true }) && !el.closest('[inert]');
  return { chiave, visibile };
}

async function apri(browser, url, vista) {
  const page = await browser.newPage({ viewport: vista || { width: 1280, height: 800 } });
  await page.goto(url);
  // Segnale di pronto della pagina, non un tempo (contratto di misura §5).
  await page.waitForSelector('html[data-pronto]', { state: 'attached', timeout: 15000 });
  page.__azioni = new Map();   // chiave strutturale -> id di sessione
  return page;
}

async function elenca(page) {
  const cdp = await page.context().newCDPSession(page);
  try {
    await cdp.send('DOM.enable');
    const { nodes } = await cdp.send('Accessibility.getFullAXTree');
    const registro = page.__azioni || (page.__azioni = new Map());
    const azioni = [];
    for (const n of nodes) {
      const ruolo = n.role && n.role.value;
      if (n.ignored || !RUOLI.has(ruolo) || !n.backendDOMNodeId) continue;
      const nome = ((n.name && n.name.value) || '').replace(/\s+/g, ' ').trim();
      // The tree is a snapshot: the page can remove a node before it is resolved (a re-render, TSK-1346).
      // A node that is gone is not reachable now, so it is left out of the list, not retried.
      let r;
      try {
        const { object } = await cdp.send('DOM.resolveNode', { backendNodeId: n.backendDOMNodeId });
        r = await cdp.send('Runtime.callFunctionOn', {
          objectId: object.objectId, functionDeclaration: sulNodo.toString(), returnByValue: true });
      } catch (e) {
        if (/No node with given id|Could not find node|Cannot find context/.test(String(e.message))) continue;
        throw e;
      }
      if (!r.result.value || !r.result.value.visibile) continue;
      const { chiave } = r.result.value;
      if (!registro.has(chiave)) registro.set(chiave, 'az-' + (registro.size + 1));
      azioni.push({ id: registro.get(chiave), ruolo: RUOLO_ESTERNO[ruolo] || ruolo, nome });
    }
    // Voci del menu chiuso: dal DOM, perche' nell'albero di accessibilita' non ci sono.
    const nelMenu = await page.evaluate(() => {
      const btn = document.getElementById('nav-btn');
      const menu = btn && document.getElementById(btn.getAttribute('aria-controls') || '');
      if (!menu || btn.getAttribute('aria-expanded') === 'true' || btn.closest('[inert]')) return [];
      if (!btn.checkVisibility({ checkVisibilityCSS: true })) return [];
      return Array.from(menu.querySelectorAll('a[data-nav], button[id]'))
        .filter((c) => c.id !== 'nav-chiudi')
        .filter((c) => getComputedStyle(c).display !== 'none' && !c.closest('[hidden]'))
        .map((c) => ({ chiave: c.id ? '#' + c.id : 'nav:' + c.dataset.nav, ruolo: c.tagName === 'A' ? 'link' : 'button',
                       nome: (c.getAttribute('aria-label') || c.textContent).replace(/\s+/g, ' ').trim() }));
    });
    if (nelMenu.length) {
      const dopo = registro.get('#nav-btn');
      let i = azioni.findIndex((a) => a.id === dopo);
      for (const v of nelMenu) {
        if (!registro.has(v.chiave)) registro.set(v.chiave, 'az-' + (registro.size + 1));
        const id = registro.get(v.chiave);
        if (azioni.some((a) => a.id === id)) continue;
        const voce = { id, ruolo: v.ruolo, nome: v.nome, dove: 'nel menu Settori' };
        if (i >= 0) azioni.splice(++i, 0, voce); else azioni.push(voce);
      }
    }
    const ctx = await page.evaluate(() => {
      const s = document.querySelector('section[data-comp-id]:not([hidden])');
      return { compartimento: s ? s.getAttribute('data-comp-id') : null,
        vista: { larghezza: innerWidth, altezza: innerHeight } };
    });
    return { ...ctx, azioni };
  } finally { await cdp.detach().catch(() => {}); }
}

module.exports = { apri, elenca };

if (require.main === module) {
  const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
  (async () => {
    const { chromium } = require(path.join(process.cwd(), 'node_modules', 'playwright'));
    const url = arg('url');
    if (!url) { console.error('manca --url'); process.exit(2); }
    const browser = await chromium.launch({ headless: true });
    try {
      const page = await apri(browser, url, { width: +arg('larghezza', 1280), height: +arg('altezza', 800) });
      const prima = arg('prima');
      if (prima) await page.evaluate(prima);   // gancio per le prove per mutazione
      process.stdout.write(JSON.stringify(await elenca(page)) + '\n');
    } finally { await browser.close(); }
  })().catch((e) => { console.error(e); process.exit(1); });
}
