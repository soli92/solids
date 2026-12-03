/* V10 - nomi del vicinato non troncati; V8b - fuoco e testo alla fine della paginazione del vicinato.
   Selettori richiesti: vicNodo, vicPag. V10 passa se, su tutte le pagine, i nomi troncati (overflow nascosto, puntini o
   testo fuori dal bottone), i nodi fuori dalla tela e le sovrapposizioni tra nodi sono 0: 375x812, 320x568, e 375 con testo al
   200 %. Controllo (V10-controllo): un nome forzato a 30 px con puntini deve risultare troncato (>= 1).
   V8b passa se, premendo «Successivi» fino alla disattivazione, il fuoco non finisce mai su BODY e la regione live
   dice «Vicini a-b di n · pagina p di m». */
const { esegui, VP } = require('./lib.js');
esegui('v8b_v10', async o => {
  const NODO = o.q('vicNodo'), NM = o.q('vicNome'), TELA = o.q('vicTela'), PAG = o.q('vicPag');
  const MISURA = ([NODO, NM, TELA]) => { const T = [...document.querySelectorAll(NODO)]; const tr = []; let fuori = 0; const tela = document.querySelector(TELA); const tr0 = tela ? tela.getBoundingClientRect() : null;
    const rects = T.map(b => b.getBoundingClientRect());
    T.forEach((b, i) => { const nm = b.querySelector(NM) || b; const cs = getComputedStyle(nm);
      const clip = (nm.scrollWidth > nm.clientWidth + 1 || nm.scrollHeight > nm.clientHeight + 1) && cs.overflow !== 'visible';
      const ell = cs.textOverflow === 'ellipsis' && nm.scrollWidth > nm.clientWidth + 1;
      const rg = document.createRange(); rg.selectNodeContents(nm); const tb = rg.getBoundingClientRect(); const brc = rects[i];
      const fuoriBtn = tb.right > brc.right + 1 || tb.bottom > brc.bottom + 1 || tb.left < brc.left - 1;
      if (clip || ell || fuoriBtn) tr.push(nm.textContent.trim().slice(0, 25));
      if (tr0 && (brc.left < tr0.left - 1 || brc.right > tr0.right + 1 || brc.bottom > tr0.bottom + 1 || brc.top < tr0.top - 1)) fuori++; });
    let sov = 0; for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) { const a = rects[i], b = rects[j]; if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) sov++; }
    return { n: T.length, troncati: tr.length, fuoriTela: fuori, sovrapposti: sov, ese: tr.slice(0, 3) }; };
  const st = o.statiDa(['worst'])[0];
  for (const [lbl, vpn, zoom] of [['375', '375x812', 0], ['320', '320x568', 0], ['375+testo200', '375x812', 1]]) {
    const { ctx, page } = await o.apri(st, 'grafo-wiki', VP[vpn]);
    const mc = await o.mancanti(page, ['vicNodo', 'vicPag']);
    if (mc.length) { o.nonApplicabile('V10', lbl, mc); await ctx.close(); continue; }
    if (zoom) await page.addStyleTag({ content: 'html{font-size:200% !important}' }); await page.waitForTimeout(300);
    const pag = [];
    for (let i = 0; i < 9; i++) { pag.push(await page.evaluate(MISURA, [NODO, NM, TELA])); const b = page.locator(PAG); if (await b.getAttribute('aria-disabled') === 'true') break; await b.click(); await page.waitForTimeout(120); }
    const tot = pag.reduce((a, x) => ({ n: a.n + x.n, troncati: a.troncati + x.troncati, fuoriTela: a.fuoriTela + x.fuoriTela, sovrapposti: a.sovrapposti + x.sovrapposti }), { n: 0, troncati: 0, fuoriTela: 0, sovrapposti: 0 });
    o.riga('V10', lbl, tot.n > 0 && !tot.troncati && !tot.fuoriTela && !tot.sovrapposti ? 'pass' : 'fail', { pagine: pag.length, ...tot, esempi: pag[0].ese }, { troncati: 0, fuoriTela: 0, sovrapposti: 0 });
    await ctx.close();
  }
  {
    const { ctx, page } = await o.apri(st, 'grafo-wiki', VP['375x812']);
    const mc = await o.mancanti(page, ['vicNodo']);
    if (mc.length) o.nonApplicabile('V10-controllo', '375x812', mc);
    else {
      await page.addStyleTag({ content: `${NODO} ${NM}{width:30px!important;overflow:hidden!important;text-overflow:ellipsis!important;white-space:nowrap!important}` });
      const m = await page.evaluate(MISURA, [NODO, NM, TELA]);
      o.riga('V10-controllo', '375x812', m.troncati >= 1 ? 'pass' : 'fail', m, { troncati: '>= 1' }, 'l\'oracolo vede un nome troncato');
    }
    await ctx.close();
  }
  {
    const { ctx, page } = await o.apri(st, 'grafo-wiki', VP['375x812']);
    const mc = await o.mancanti(page, ['vicPag']);
    if (mc.length) o.nonApplicabile('V8b', '375x812', mc);
    else {
      const r = [];
      for (let i = 0; i < 12; i++) { const b = page.locator(PAG); if (await b.getAttribute('aria-disabled') === 'true') break; await b.click(); await page.waitForTimeout(120);
        r.push(await page.evaluate(() => document.activeElement === document.body ? 'BODY' : document.activeElement.tagName + '#' + document.activeElement.id + '|' + document.activeElement.textContent.slice(0, 22))); }
      const live = await page.evaluate(sel => (document.querySelector(sel) || {}).textContent, o.q('vicLive'));
      const body = r.filter(x => x === 'BODY').length;
      o.riga('V8b', '375x812', r.length > 0 && body === 0 && /Vicini .* di .*pagina/.test(live || '') ? 'pass' : 'fail', { passi: r.length, ultimi: r.slice(-2), fuoco_su_body: body, live }, { fuoco_su_body: 0 });
    }
    await ctx.close();
  }
});
