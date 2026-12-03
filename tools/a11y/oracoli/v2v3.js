/* V2 - il ridisegno conserva il fuoco e i gruppi aperti; V3 - l'ordine di Tab coincide con l'ordine visivo.
   Selettori richiesti: campoCerca, evento, canale, raggruppa, dettagliRidisegno (V2); areeConNome (V3).
   V2 passa se, dopo evento, 3 cambi di canale e cambio di raggruppamento, il fuoco resta sul campo di ricerca,
   il suo valore e' conservato e, dopo l'evento, i details aperti restano aperti. Controllo: un'azione che non
   ridisegna (Shift+Tab, Tab) riporta il fuoco sul campo.
   V3 passa se, per ogni larghezza, la sequenza dei pannelli per (top, left) coincide con quella del Tab reale. */
const { esegui, VP } = require('./lib.js');
// TSK-1175. Sulla build le azioni vengono da bersagli.js (`azioni`): niente pulsanti di simulazione. Ogni azione
// deve RIDISEGNARE davvero (mutazioni nel DOM > 0, riga `ridisegni`): un'azione che non ridisegna rende V2 un
// passaggio a vuoto, ed e' `fail`. Il raggruppamento, se la pagina non lo ha, e' dichiarato non applicabile
// (non e' una delle condizioni). Un errore in V2 diventa una riga `fail` con il messaggio e V3 gira comunque.
esegui('v2v3', async o => {
  const AZ = o.B.azioni || {};
  const evento = async page => AZ.evento ? AZ.evento(page)
    : page.evaluate(sel => { const b = document.querySelector(sel); if (!b || b.getAttribute('aria-disabled') === 'true') return false; b.click(); return true; }, o.q('evento'));
  const canale = async (page, k) => AZ.canale ? AZ.canale(page, k)
    : page.evaluate(sel => { const b = document.querySelector(sel); if (!b) throw new Error('canale assente: ' + sel); b.click(); }, o.q('canale', k));
  // ---- V2
  for (const s of o.statiDa(['worst', 'guasta'])) for (const vpn of ['1280x800', '375x812']) {
    const cella = `${vpn}|${s}`;
    const { ctx, page } = await o.apri(s, 'plancia', VP[vpn], { noPulito: true });
    try {
      const mc = await o.mancanti(page, ['campoCerca']);
      if (mc.length) { o.nonApplicabile('V2', cella, mc); continue; }
      const cq = o.q('campoCerca'), dd = o.q('dettagliRidisegno'), idCampo = 'INPUT#' + cq.replace('#', '');
      const haRaggruppa = (await o.mancanti(page, ['raggruppa'])).length === 0;
      if (AZ.canale) await page.waitForSelector('html[data-canale="connesso"]', { timeout: 20000 });
      const stato = () => page.evaluate(([cq, dd]) => { const a = document.activeElement; return { ae: a.tagName + '#' + (a.id || a.getAttribute('data-grp') || ''), val: (document.querySelector(cq) || {}).value, det: [...document.querySelectorAll(dd)].map(d => d.open ? 1 : 0).join(''), ridisegni: window.__mut || 0 }; }, [cq, dd]);
      const prep = async () => { await page.locator(cq).scrollIntoViewIfNeeded(); await page.evaluate(c => { document.querySelector(c).value = ''; }, cq); await page.focus(cq); await page.keyboard.type('ab');
        await page.evaluate(dd => document.querySelectorAll(dd).forEach(d => d.open = true), dd); await page.focus(cq);
        // conta dei cambi nel DOM da qui all'azione: misura che l'azione abbia ridisegnato
        await page.evaluate(() => { if (window.__oss) window.__oss.disconnect(); window.__mut = 0;
          window.__oss = new MutationObserver(m => { window.__mut += m.length; }); window.__oss.observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true }); }); };
      const r = { gruppi_details: await page.evaluate(dd => document.querySelectorAll(dd).length, dd) };
      await prep(); r.base = await stato(); await page.keyboard.press('Shift+Tab'); await page.keyboard.press('Tab'); r.controllo_no_redraw = await stato();
      await prep();
      if (await evento(page)) { await page.waitForTimeout(200); r.evento = await stato(); } else r.evento = 'n/a (disabilitato in ' + s + ')';
      for (const [n, k] of [['canale1', 'riconnessione'], ['canale2', 'caduto'], ['canale3', 'ok']]) {
        await prep(); await canale(page, k); await page.waitForTimeout(200); r[n] = await stato();
      }
      if (haRaggruppa) { await prep(); await page.evaluate(sel => document.querySelector(sel).click(), o.q('raggruppaNonPremuto')); await page.waitForTimeout(200); r.raggruppa = await stato(); }
      else r.raggruppa = 'non applicabile: ' + o.q('raggruppa') + ' assente nella pagina';
      r.errs = page.errs;
      const dopo = ['evento', 'canale1', 'canale2', 'canale3', 'raggruppa'].map(k => r[k]).filter(x => typeof x === 'object');
      const cond = {
        fuoco_su_campo: dopo.every(x => x.ae === idCampo), valore_conservato: dopo.every(x => x.val === 'ab'),
        details_aperti_dopo_evento: typeof r.evento !== 'object' || !/0/.test(r.evento.det),
        controllo_fuoco_torna: r.controllo_no_redraw.ae === idCampo,
        ogni_azione_ridisegna: dopo.length >= 4 && dopo.every(x => x.ridisegni > 0),
      };
      o.riga('V2', cella, Object.values(cond).every(Boolean) ? 'pass' : 'fail', { condizioni: cond, azioni_reali: dopo.length, ...r },
        { fuoco: idCampo + ' su ' + dopo.length + ' azioni', details_aperti_dopo_evento: 'tutti', ridisegni: '> 0 per azione' },
        r.gruppi_details ? undefined : 'nessun <details> in ' + dd + ': la condizione sui gruppi aperti e\' vera a vuoto');
    } catch (e) {
      o.riga('V2', cella, 'fail', { errore: String(e && e.message || e).slice(0, 300), pageerrors: page.errs }, null, 'V2 interrotto da un errore: e\' un fail, non un salto');
    } finally { await ctx.close(); }
  }
  // ---- V3
  for (const w of [768, 1023, 1024, 1280, 1599, 1600, 1920]) {
    const cella = String(w);
    const { ctx, page } = await o.apri(o.statiDa(['worst'])[0], 'plancia', [w, w === 1024 ? 768 : 800]);
    const mc = await o.mancanti(page, ['areeConNome']);
    if (mc.length) { o.nonApplicabile('V3', cella, mc); await ctx.close(); continue; }
    // Un pannello senza controlli e che non scorre non ha una sosta di Tab (e non deve averla, V5): l'ordine si
    // confronta fra i pannelli che una sosta ce l'hanno (tabindex=0 oppure un controllo visibile dentro).
    const r = await page.evaluate(sel => { const FOC = 'a[href],button,input,select,textarea,summary,[tabindex]:not([tabindex="-1"])';
      const conSosta = p => p.getAttribute('tabindex') === '0' || [...p.querySelectorAll(FOC)].some(n => { const b = n.getBoundingClientRect(); return b.width > 0 && b.height > 0; });
      const P = [...document.querySelectorAll(sel)].filter(p => p.offsetParent && conSosta(p));
      const rc = P.map(p => { const b = p.getBoundingClientRect(); return { n: p.dataset.p, t: Math.round(b.top / 6), l: Math.round(b.left), top: Math.round(b.top), left: Math.round(b.left) }; });
      return { dom: P.map(p => p.dataset.p), vis: [...rc].sort((a, b) => a.t - b.t || a.l - b.l).map(x => x.n), rect: rc.map(x => x.n + '@' + x.left + ',' + x.top) }; }, o.q('areeConNome'));
    await page.evaluate(() => { document.activeElement.blur(); scrollTo(0, 0); }); const seq = [];
    for (let i = 0; i < 60; i++) { await page.keyboard.press('Tab'); const p = await page.evaluate(() => { const a = document.activeElement; const q = a && a.closest && a.closest('[data-p]'); return q ? q.dataset.p : null; }); if (p && seq[seq.length - 1] !== p) seq.push(p); }
    r.tab = seq.filter((x, i) => seq.indexOf(x) === i);
    const coincide = JSON.stringify(r.vis) === JSON.stringify(r.tab);
    o.riga('V3', cella, coincide ? 'pass' : 'fail', r, { coincide: true });
    await ctx.close();
  }
});
