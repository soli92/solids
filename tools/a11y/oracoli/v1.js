/* V1 - cassetto dei compartimenti (modale sotto 840 px, TSK-1248).
   Celle: due telefoni e il tablet in verticale, tutti sotto 840 px. Fino a TSK-1248 c'era anche 844x390
   (telefono orizzontale): il contratto era «modale sotto 64 rem o sotto 35 rem di altezza». Da TSK-1248
   (DECISIONI.md Q1) da 840 px il menu e' un cassetto che spinge il contenuto, NON modale: quella cella
   misurava il contratto vecchio. Il cassetto non modale lo verifica tests/visual/test_menu_settori.py.
   Selettori richiesti (bersagli.js): navBtn, navLista, contenuto; scrim e navChiudi sono osservati, la loro
   assenza e' un esito (velo mancante = difetto), non un 'non applicabile'.
   Passa se, per cella (viewport telefono x stato): aperto il cassetto il fuoco e' dentro, il contenuto e' inert,
   il velo e' visibile; 14 Tab: 0 soste fuori dal cassetto e 0 coperte; la rotella non scorre la pagina (scrollY 0);
   il tocco fuori chiude e riporta il fuoco al pulsante; Esc riporta il fuoco al pulsante; allargata a 1280 px con il
   cassetto modale aperto, aria-expanded torna false e non resta alcun inert.
   Controllo di non-cecita' (riga V1-controllo): senza cassetto la rotella scorre (scrollY > 0). */
const { esegui, VP } = require('./lib.js');
esegui('v1', async o => {
  const S = id => o.q(id);
  for (const s of o.statiDa(['worst', 'guasta'])) for (const vpn of ['320x568', '375x812', '768x1024']) {
    const cella = `${vpn}|${s}`, vp = VP[vpn];
    const { ctx, page } = await o.apri(s, 'plancia', vp);
    const mc = await o.mancanti(page, ['navBtn', 'navLista', 'contenuto']);
    if (mc.length) { o.nonApplicabile('V1', cella, mc, 'cassetto assente'); await ctx.close(); continue; }
    const nb = S('navBtn'), nl = S('navLista'), ct = S('contenuto'), sc = S('scrim');
    const r = {};
    await page.mouse.move(vp[0] - 4, vp[1] / 2); await page.mouse.wheel(0, 500); await page.waitForTimeout(300);
    r.controllo_scroll_senza_cassetto = await page.evaluate(() => scrollY); await page.evaluate(() => scrollTo(0, 0));
    await page.click(nb); await page.waitForTimeout(300);
    r.aperto = await page.evaluate(([nb, nl, ct, sc]) => ({ exp: document.querySelector(nb).getAttribute('aria-expanded'),
      nelCassetto: !!document.activeElement.closest(nl), inertContenuto: !!document.querySelector(ct).inert,
      scrimVisibile: (() => { const e = document.querySelector(sc); return !!e && !e.hidden && getComputedStyle(e).display !== 'none'; })() }), [nb, nl, ct, sc]);
    const stops = [];
    for (let i = 0; i < 14; i++) {
      await page.keyboard.press('Tab');
      stops.push(await page.evaluate(nl => { const a = document.activeElement; if (!a || a === document.body) return { body: true };
        const rc = a.getBoundingClientRect(), cx = rc.left + rc.width / 2, cy = Math.min(Math.max(rc.top + rc.height / 2, 1), innerHeight - 1), t = document.elementFromPoint(cx, cy);
        return { dentro: !!a.closest(nl), coperta: rc.width > 0 && !(t && (a === t || a.contains(t) || t.contains(a))) }; }, nl));
    }
    r.tab14 = { fuori: stops.filter(x => !x.body && !x.dentro).length, body: stops.filter(x => x.body).length, coperte: stops.filter(x => x.coperta).length };
    await page.evaluate(() => scrollTo(0, 0)); await page.mouse.move(vp[0] - 4, vp[1] / 2); await page.mouse.wheel(0, 500); await page.waitForTimeout(300);
    r.scrollY_con_cassetto = await page.evaluate(() => scrollY);
    await page.mouse.click(vp[0] - 4, vp[1] / 2); await page.waitForTimeout(300);
    r.dopo_tocco_fuori = await page.evaluate(([nb, ct]) => ({ exp: document.querySelector(nb).getAttribute('aria-expanded'), ae: document.activeElement.id, inert: !!document.querySelector(ct).inert }), [nb, ct]);
    await page.evaluate(() => scrollTo(0, 0)); await page.click(nb).catch(() => {}); await page.waitForTimeout(200);
    await page.keyboard.press('Escape'); await page.waitForTimeout(300);
    r.dopo_esc = await page.evaluate(nb => ({ exp: document.querySelector(nb).getAttribute('aria-expanded'), ae: document.activeElement.id }), nb);
    await page.evaluate(() => scrollTo(0, 0)); await page.click(nb).catch(() => {}); await page.waitForTimeout(200);
    await page.setViewportSize({ width: 1280, height: 800 }); await page.waitForTimeout(500);
    r.dopo_resize_1280 = await page.evaluate(nb => ({ exp: document.querySelector(nb).getAttribute('aria-expanded'), inertResiduo: document.querySelectorAll('[inert]').length }), nb);
    r.errs = page.errs;
    const idNb = nb.replace(/^#/, '');
    const cond = {
      fuoco_dentro: r.aperto.nelCassetto, contenuto_inert: r.aperto.inertContenuto, sfondo: r.aperto.scrimVisibile,
      tab_fuori_0: r.tab14.fuori === 0, tab_coperte_0: r.tab14.coperte === 0, rotella_ferma: r.scrollY_con_cassetto === 0,
      tocco_chiude: r.dopo_tocco_fuori.exp === 'false' && r.dopo_tocco_fuori.ae === idNb, esc_chiude: r.dopo_esc.exp === 'false' && r.dopo_esc.ae === idNb,
      resize_chiude: r.dopo_resize_1280.exp === 'false' && r.dopo_resize_1280.inertResiduo === 0,
    };
    const ok = Object.values(cond).every(Boolean);
    o.riga('V1', cella, ok ? 'pass' : 'fail', { condizioni: cond, ...r }, { tab_fuori: 0, tab_coperte: 0, scrollY_con_cassetto: 0 });
    o.riga('V1-controllo', cella, r.controllo_scroll_senza_cassetto > 0 ? 'pass' : 'fail', { scrollY: r.controllo_scroll_senza_cassetto }, { scrollY: '> 0' }, 'l\'oracolo vede lo scroll');
    await ctx.close();
  }
  // regressioni (informative): 1100x500 e 1024x768
  for (const [n, vp] of [['1100x500', [1100, 500]], ['1024x768', [1024, 768]]]) {
    const { ctx, page } = await o.apri(o.statiDa(['worst'])[0], 'plancia', vp);
    const mc = await o.mancanti(page, ['navBtn', 'navLista', 'contenuto']);
    if (mc.length) { o.nonApplicabile('V1-regress', n, mc); await ctx.close(); continue; }
    const r = { btnVisibile: await page.evaluate(nb => !!document.querySelector(nb).offsetParent, o.q('navBtn')) };
    if (r.btnVisibile) {
      await page.click(o.q('navBtn')); await page.waitForTimeout(300);
      r.aperto = await page.evaluate(([ct, sc, nl]) => ({ inert: !!document.querySelector(ct).inert, scrim: document.querySelector(sc) ? getComputedStyle(document.querySelector(sc)).display : 'assente', ae: document.activeElement.closest(nl) ? 'nel' : 'fuori' }), [o.q('contenuto'), o.q('scrim'), o.q('navLista')]);
      const t = []; for (let i = 0; i < 10; i++) { await page.keyboard.press('Tab'); t.push(await page.evaluate(nl => document.activeElement.closest(nl) ? 1 : 0, o.q('navLista'))); }
      r.tab10dentro = t.join('');
      r.chiudiVisibile = await page.evaluate(c => { const e = document.querySelector(c); return !!e && e.offsetParent !== null; }, o.q('navChiudi'));
    }
    o.riga('V1-regress', n, 'informativo', r, null); await ctx.close();
  }
});
