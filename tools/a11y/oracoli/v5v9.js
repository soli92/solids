/* V5 - pannelli scorrevoli senza controlli raggiungibili (axe: scrollable-region-focusable);
   V9 - landmark omonimi (axe: landmark-unique). Nessun selettore: axe gira sulla pagina intera.
   Matrice: 6 viewport x compartimenti x stati (60 celle sul prototipo; 6 sulla plancia a pagina unica).
   Passa se axe non segnala la regola in nessuna cella. Le altre regole axe (wcag2a/aa, 21a/aa, 22aa,
   best-practice) sono riportate come informative nella riga V5V9-axe-altre.
   Nota: il contatore fatto a mano di landmark omonimi (dupLandmark) e' un controllo ausiliario, ed e' cieco
   (0 anche su una pagina che ha il difetto): vale solo axe. */
const { esegui, VP, VP6, AXE } = require('./lib.js');
esegui('v5v9', async o => {
  const ax = AXE();
  for (const vpn of VP6) for (const comp of o.compartimenti(['plancia', 'grafo-wiki', 'flusso-agenti', 'stato-dati', 'reparti'])) for (const s of o.statiDa(['worst', 'guasta'])) {
    const cella = `${vpn}|${comp || 'pagina'}|${s}`;
    const { ctx, page } = await o.apri(s, comp, VP[vpn]);
    await page.evaluate(ax);
    const v = await page.evaluate(async () => { const res = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] }, resultTypes: ['violations'] });
      return res.violations.map(x => ({ id: x.id, n: x.nodes.length, t: x.nodes.slice(0, 3).map(n => n.target.join(' ')) })); });
    const dup = await page.evaluate(() => { const L = [...document.querySelectorAll('[role=region],[role=navigation],[role=main],main,nav,section[aria-label],section[aria-labelledby],aside,header,footer')].filter(e => e.offsetParent !== null && !e.closest('[hidden],[inert]'));
      const nm = e => e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') ? e.getAttribute('aria-labelledby').split(' ').map(i => (document.getElementById(i) || {}).textContent).join(' ') : '');
      const c = {}; L.forEach(e => { const k = (e.getAttribute('role') || e.tagName.toLowerCase()) + '|' + nm(e).trim(); c[k] = (c[k] || 0) + 1; });
      return Object.entries(c).filter(([k, n]) => n > 1 && !k.endsWith('|')).map(([k, n]) => k + 'x' + n); });
    const r5 = v.filter(x => x.id === 'scrollable-region-focusable'), r9 = v.filter(x => x.id === 'landmark-unique');
    o.riga('V5', cella, r5.length ? 'fail' : 'pass', { violazioni: r5 }, { 'scrollable-region-focusable': 0 });
    o.riga('V9', cella, r9.length ? 'fail' : 'pass', { violazioni: r9, dupLandmark_manuale: dup }, { 'landmark-unique': 0 });
    o.riga('V5V9-axe-altre', cella, 'informativo', { violazioni: v.filter(x => x.id !== 'scrollable-region-focusable' && x.id !== 'landmark-unique'), pageerrors: page.errs }, null);
    await ctx.close();
  }
});
