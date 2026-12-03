/* Regressioni cercate dalla verifica mirata, una riga per ipotesi (id REG-*).
   REG-tabindex   i pannelli con tabindex="0" scorrono davvero e non hanno controlli: nessuna sosta di Tab inutile.
                  Selettore richiesto: pannello. Passa se ogni pannello tabindex=0 e' scorrevole e senza figli focalizzabili.
                  (Un pannello che scorre di pochi px resta una sosta quasi inutile: riportato in `soste_quasi_inutili`.)
   REG-overflowX  0 celle con scroll orizzontale e 0 pageerror (6 viewport x compartimenti x stati).
   REG-annunci    25 s fermo con il fuoco nel campo di ricerca: 0 cambi nelle regioni live e il fuoco non si muove
                  (riposo e worst). Selettori richiesti: campoCerca.
   REG-cassetto-* a cassetto aperto a 375x812 con tocco: axe senza violazioni; il tocco sullo sfondo chiude e riporta il fuoco
                  al pulsante; la scelta di una voce lascia overflow visibile, 0 inert, velo nascosto; N Shift+Tab e N Tab
                  (N = focalizzabili del cassetto + 2) restano dentro. Un errore o un timeout e' `fail`, mai un'uscita muta. Selettori richiesti: navBtn, navLista, contenuto, scrim.
   REG-raggruppa  un click reale su un pulsante di raggruppamento lascia il fuoco sul pulsante premuto (aria-pressed=true). */
const { esegui, VP, VP6, AXE } = require('./lib.js');
esegui('regress', async o => {
  const st0 = o.statiDa(['worst'])[0];
  // TSK-1175: --solo=tabindex,annunci,cassetto,raggruppa esegue solo le sezioni nominate; senza, tutte
  const solo = typeof o.A.args.solo === 'string' ? o.A.args.solo.split(',') : null, vuole = x => !solo || solo.includes(x);
  if (vuole('tabindex')) {
  // a) tabindex e overflow orizzontale
  const ti = [], ox = [], pe = []; let celle = 0, pannelli = 0;
  for (const vpn of VP6) for (const comp of o.compartimenti(['plancia', 'grafo-wiki', 'flusso-agenti', 'stato-dati', 'reparti'])) for (const s of o.statiDa(['worst', 'guasta'])) {
    const { ctx, page } = await o.apri(s, comp, VP[vpn]); celle++;
    pannelli += await page.evaluate(sel => document.querySelectorAll(sel).length, o.q('pannello'));
    const r = await page.evaluate(sel => ({ ti: [...document.querySelectorAll(sel + '[tabindex="0"]')].map(p => ({ n: p.dataset.p, kids: [...p.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex]:not([tabindex="-1"])')].filter(n => n.offsetParent && !n.closest('[inert]') && n.getAttribute('aria-disabled') !== 'true').length, sc: p.scrollHeight > p.clientHeight + 1, px: p.scrollHeight - p.clientHeight })), ox: document.documentElement.scrollWidth > innerWidth + 1 }), o.q('pannello'));
    const cell = [vpn, comp || 'pagina', s].join('|');
    r.ti.forEach(x => ti.push({ cella: cell, ...x })); if (r.ox) ox.push(cell); page.errs.forEach(e => pe.push(cell + ': ' + e)); await ctx.close();
  }
  const tiMale = ti.filter(x => x.kids > 0 || !x.sc);
  if (pannelli === 0) o.nonApplicabile('REG-tabindex', 'tutte', ['pannello (' + o.q('pannello') + ')'], 'nessun pannello nella pagina');
  else o.riga('REG-tabindex', 'tutte', tiMale.length === 0 ? 'pass' : 'fail', { pannelli_tabindex: ti.length, con_controlli_o_non_scorrevoli: tiMale, soste_quasi_inutili: ti.filter(x => x.sc && x.px < 16).map(x => x.cella + ' ' + x.n + ' ' + x.px + 'px') }, { con_controlli_o_non_scorrevoli: 0 });
  o.riga('REG-overflowX', 'tutte', ox.length === 0 && pe.length === 0 ? 'pass' : 'fail', { celle, overflowX: ox, pageerrors: pe.slice(0, 5) }, { overflowX: 0, pageerrors: 0 });
  }
  if (vuole('annunci')) {
  // b) annunci a riposo
  for (const s of o.statiDa(['riposo', 'worst'])) {
    const { ctx, page } = await o.apri(s, 'plancia', VP['1280x800']);
    const mc = await o.mancanti(page, ['campoCerca']);
    if (mc.length) { o.nonApplicabile('REG-annunci', s, mc); await ctx.close(); continue; }
    await page.evaluate(sel => { window.__a = []; new MutationObserver(m => m.forEach(x => { const t = x.target.nodeType === 3 ? x.target.parentElement : x.target; const lr = t && t.closest && t.closest('[aria-live],[role=status],[role=alert]'); if (lr) window.__a.push(lr.id); })).observe(document.body, { subtree: true, childList: true, characterData: true }); }, o.q('livePerAnnunci'));
    // Il campo puo' stare in un accordion chiuso («Tutti i comandi», TSK-1253): si aprono i <details> che lo contengono.
    await page.evaluate((sel) => { for (let d = document.querySelector(sel)?.closest('details'); d; d = d.parentElement?.closest('details')) d.open = true; }, o.q('campoCerca'));
    await page.focus(o.q('campoCerca')); await page.waitForTimeout(25000);
    const r = { cambi_live: await page.evaluate(() => window.__a), fuoco_dopo_25s: await page.evaluate(() => document.activeElement.id) };
    o.riga('REG-annunci', s, r.cambi_live.length === 0 && r.fuoco_dopo_25s === o.q('campoCerca').replace('#', '') ? 'pass' : 'fail', r, { cambi_live: 0 }); await ctx.close();
  }
  }
  if (vuole('cassetto')) {
  // c) cassetto con tocco
  // TSK-1175: ogni passo ha un tempo massimo e un errore scrive `fail` (con il messaggio) per la riga in corso e per
  // quelle che non hanno potuto girare: prima un timeout faceva uscire l'oracolo con exit 1 senza righe.
  // shifttab non e' piu' un solo Shift+Tab (che dal primo elemento va su #nav-chiudi, ancora dentro, e resta cieco):
  // si fanno N Shift+Tab e N Tab, con N = elementi focalizzabili del cassetto + 2, e ogni sosta deve stare dentro.
  {
    const ID = ['REG-cassetto-axe', 'REG-cassetto-tocco', 'REG-cassetto-voce', 'REG-cassetto-shifttab'];
    const { ctx, page } = await o.apri(st0, 'plancia', VP['375x812'], { touch: true });
    const mc = await o.mancanti(page, ['navBtn', 'navLista', 'contenuto']);
    if (mc.length) { for (const id of ID) o.nonApplicabile(id, '375x812', mc); }
    else {
      const NB = o.q('navBtn'), NL = o.q('navLista'), T = { timeout: 5000 }, scritte = new Set();
      const riga = (id, ...a) => { scritte.add(id); o.riga(id, '375x812', ...a); };
      const apri = async () => { await page.tap(NB, T); await page.waitForFunction(nb => document.querySelector(nb).getAttribute('aria-expanded') === 'true', NB, T); };
      try {
        await apri(); await page.evaluate(AXE());
        const ax = await page.evaluate(async () => { const r = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa', 'best-practice'] } }); return r.violations.map(v => v.id + ':' + v.nodes.length); });
        riga('REG-cassetto-axe', ax.length === 0 ? 'pass' : 'fail', { violazioni: ax }, { violazioni: 0 });
        await page.touchscreen.tap(360, 400); await page.waitForTimeout(300);
        const t = await page.evaluate(nb => ({ exp: document.querySelector(nb).getAttribute('aria-expanded'), ae: document.activeElement.id }), NB);
        riga('REG-cassetto-tocco', t.exp === 'false' && t.ae === NB.replace('#', '') ? 'pass' : 'fail', t, { exp: 'false', fuoco: NB.replace('#', '') });
        if (t.exp !== 'false') { await page.keyboard.press('Escape'); await page.waitForTimeout(200); }
        await apri();
        await page.evaluate(sel => document.querySelector(sel).click(), o.q('navVoce', 'reparti')); await page.waitForTimeout(300);
        const v = await page.evaluate(([ct, sc]) => ({ ov: getComputedStyle(document.documentElement).overflow, inert: document.querySelectorAll('[inert]').length, scrimHidden: document.querySelector(sc) ? document.querySelector(sc).hidden : null, ae: document.activeElement.id }), [o.q('contenuto'), o.q('scrim')]);
        riga('REG-cassetto-voce', v.ov === 'visible' && v.inert === 0 && v.scrimHidden !== false ? 'pass' : 'fail', v, { overflow: 'visible', inert: 0, velo: 'nascosto' });
        await apri();
        const n = await page.evaluate(nl => [...document.querySelector(nl).querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex]:not([tabindex="-1"])')].filter(e => e.offsetParent && !e.disabled).length, NL);
        const passi = n + 2, soste = [];
        const dove = () => page.evaluate(nl => { const a = document.activeElement; return !a || a === document.body ? 'body' : a.closest(nl) ? 'dentro' : 'fuori:' + a.tagName + '#' + a.id; }, NL);
        for (let i = 0; i < passi; i++) { await page.keyboard.press('Shift+Tab'); soste.push('S' + i + ' ' + await dove()); }
        for (let i = 0; i < passi; i++) { await page.keyboard.press('Tab'); soste.push('T' + i + ' ' + await dove()); }
        const fuori = soste.filter(x => !x.endsWith(' dentro'));
        riga('REG-cassetto-shifttab', fuori.length === 0 ? 'pass' : 'fail', { focalizzabili_nel_cassetto: n, passi_per_verso: passi, soste_fuori: fuori }, { soste_fuori: 0 });
      } catch (e) {
        const msg = String(e && e.message || e).split('\n')[0].slice(0, 240);
        for (const id of ID) if (!scritte.has(id)) o.riga(id, '375x812', 'fail', { errore: msg, pageerrors: page.errs }, null, 'interrotto da un errore: e\' un fail, non un salto');
      }
    }
    await ctx.close();
  }
  }
  if (vuole('raggruppa')) {
  // d) raggruppamento con click reale
  {
    const { ctx, page } = await o.apri(st0, 'plancia', VP['1280x800']);
    const mc = await o.mancanti(page, ['raggruppa']);
    if (mc.length) o.nonApplicabile('REG-raggruppa', '1280x800', mc);
    else {
      await page.click(o.q('raggruppaNonPremuto')); await page.waitForTimeout(200);
      const f = await page.evaluate(() => ({ tag: document.activeElement.tagName, testo: (document.activeElement.textContent || '').slice(0, 20), pressed: document.activeElement.getAttribute('aria-pressed') }));
      o.riga('REG-raggruppa', '1280x800', f.tag === 'BUTTON' && f.pressed === 'true' ? 'pass' : 'fail', f, { fuoco: 'sul pulsante premuto, aria-pressed=true' });
    }
    await ctx.close();
  }
  }
});
