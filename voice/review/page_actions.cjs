// List of the actions available in a page, taken from the accessibility tree.
//
// It serves the step that turns a phrase into a command: only the phrase and this list (role +
// accessible name + id) go to the cloud model, never the page content. The list is not read from the
// page source: the browser is asked, because it is the only one that knows what is really reachable
// (display:none, closed <details>, inert parts).
//
// Usage:
//   node voice/review/page_actions.cjs --url <url> [--width 1280 --height 800] [--before <js>]
// As a module: const { open, list } = require('./page_actions.cjs');
//
// Shape of the output: see azioni.schema.json. The field names of the output (`compartimento`, `vista`,
// `azioni`, `ruolo`, `nome`, `dove`, `larghezza`, `altezza`) are the wire format shared with the model
// bridge, the navigator and the tests: they are written as quoted keys and stay as they are.
//
// The ids are stable for the session (the open page): they come from the structural position of the
// element (id, data-nav, otherwise the path among siblings), never from the text, which can carry live
// data and change between one reading and the next.
//
// Closed sectors menu (TSK-1248, TSK-1271): the entries of the sectors are not in the accessibility tree
// until the «Settori» button opens the menu. They are reported all the same, right after the button, with
// `dove: "nel menu Settori"`: run_action.cjs opens the menu before clicking them, so going to a sector
// stays one command. It holds for the menu controls that have a structural key (the sector entries,
// `data-nav`; the buttons with an `id`), not for «Chiudi i settori», which makes no sense with the menu
// closed. A control hidden on its own account (display:none, [hidden]) is not reported.
'use strict';
const path = require('path');

const ROLES = new Set(['button', 'link', 'tab', 'switch', 'checkbox', 'radio', 'textbox', 'searchbox',
  'combobox', 'slider', 'spinbutton', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option',
  'DisclosureTriangle']);
const EXTERNAL_ROLE = { DisclosureTriangle: 'button' };

// Run in the page on the accessibility tree node: structural key and visibility.
function onNode() {
  const el = this;
  const pathOf = (n) => {
    if (n.id) return '#' + n.id;
    if (n === document.documentElement) return 'html';
    const siblings = Array.from(n.parentElement.children).filter((c) => c.tagName === n.tagName);
    return pathOf(n.parentElement) + '>' + n.tagName.toLowerCase() + '[' + siblings.indexOf(n) + ']';
  };
  const key = el.id ? '#' + el.id : (el.dataset && el.dataset.nav ? 'nav:' + el.dataset.nav : pathOf(el));
  const visible = el.checkVisibility({ checkVisibilityCSS: true }) && !el.closest('[inert]');
  return { key, visible };
}

async function open(browser, url, view) {
  const page = await browser.newPage({ viewport: view || { width: 1280, height: 800 } });
  await page.goto(url);
  // Ready signal of the page, not a time (measurement contract §5).
  await page.waitForSelector('html[data-pronto]', { state: 'attached', timeout: 15000 });
  page.__actions = new Map();   // structural key -> session id
  return page;
}

async function list(page) {
  const cdp = await page.context().newCDPSession(page);
  try {
    await cdp.send('DOM.enable');
    const { nodes } = await cdp.send('Accessibility.getFullAXTree');
    const registry = page.__actions || (page.__actions = new Map());
    const actions = [];
    for (const n of nodes) {
      const role = n.role && n.role.value;
      if (n.ignored || !ROLES.has(role) || !n.backendDOMNodeId) continue;
      const name = ((n.name && n.name.value) || '').replace(/\s+/g, ' ').trim();
      // The tree is a snapshot: the page can remove a node before it is resolved (a re-render, TSK-1346).
      // A node that is gone is not reachable now, so it is left out of the list, not retried.
      let r;
      try {
        const { object } = await cdp.send('DOM.resolveNode', { backendNodeId: n.backendDOMNodeId });
        r = await cdp.send('Runtime.callFunctionOn', {
          objectId: object.objectId, functionDeclaration: onNode.toString(), returnByValue: true });
      } catch (e) {
        if (/No node with given id|Could not find node|Cannot find context/.test(String(e.message))) continue;
        throw e;
      }
      if (!r.result.value || !r.result.value.visible) continue;
      const { key } = r.result.value;
      if (!registry.has(key)) registry.set(key, 'az-' + (registry.size + 1));
      actions.push({ id: registry.get(key), 'ruolo': EXTERNAL_ROLE[role] || role, 'nome': name });
    }
    // Entries of the closed menu: from the DOM, because they are not in the accessibility tree.
    const inMenu = await page.evaluate(() => {
      const btn = document.getElementById('nav-btn');
      const menu = btn && document.getElementById(btn.getAttribute('aria-controls') || '');
      if (!menu || btn.getAttribute('aria-expanded') === 'true' || btn.closest('[inert]')) return [];
      if (!btn.checkVisibility({ checkVisibilityCSS: true })) return [];
      return Array.from(menu.querySelectorAll('a[data-nav], button[id]'))
        .filter((c) => c.id !== 'nav-chiudi')
        .filter((c) => getComputedStyle(c).display !== 'none' && !c.closest('[hidden]'))
        .map((c) => ({ key: c.id ? '#' + c.id : 'nav:' + c.dataset.nav, role: c.tagName === 'A' ? 'link' : 'button',
                       name: (c.getAttribute('aria-label') || c.textContent).replace(/\s+/g, ' ').trim() }));
    });
    if (inMenu.length) {
      const after = registry.get('#nav-btn');
      let i = actions.findIndex((a) => a.id === after);
      for (const v of inMenu) {
        if (!registry.has(v.key)) registry.set(v.key, 'az-' + (registry.size + 1));
        const id = registry.get(v.key);
        if (actions.some((a) => a.id === id)) continue;
        const entry = { id, 'ruolo': v.role, 'nome': v.name, 'dove': 'nel menu Settori' };
        if (i >= 0) actions.splice(++i, 0, entry); else actions.push(entry);
      }
    }
    const ctx = await page.evaluate(() => {
      const s = document.querySelector('section[data-comp-id]:not([hidden])');
      return { 'compartimento': s ? s.getAttribute('data-comp-id') : null,
        'vista': { 'larghezza': innerWidth, 'altezza': innerHeight } };
    });
    return { ...ctx, 'azioni': actions };
  } finally { await cdp.detach().catch(() => {}); }
}

module.exports = { open, list };

if (require.main === module) {
  const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
  (async () => {
    const { chromium } = require(path.join(process.cwd(), 'node_modules', 'playwright'));
    const url = arg('url');
    if (!url) { console.error('missing --url'); process.exit(2); }
    const browser = await chromium.launch({ headless: true });
    try {
      const page = await open(browser, url, { width: +arg('width', 1280), height: +arg('height', 800) });
      const before = arg('before');
      if (before) await page.evaluate(before);   // hook for the mutation tests
      process.stdout.write(JSON.stringify(await list(page)) + '\n');
    } finally { await browser.close(); }
  })().catch((e) => { console.error(e); process.exit(1); });
}
