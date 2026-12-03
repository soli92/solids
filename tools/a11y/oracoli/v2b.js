/* V2b - i gruppi (details) dei pannelli Resoconto e Comandi al cambio di raggruppamento (informativo).
   Registra quali details sono aperti prima, dopo il cambio e dopo il ritorno. La richiusura dei sei gruppi
   del Resoconto al cambio «Per reparto / Per gravita'» e' un fatto noto (gruppi diversi, non regressione):
   l'oracolo non lo giudica, lo misura. */
const { esegui, VP } = require('./lib.js');
esegui('v2b', async o => {
  const dd = o.q('dettagliRidisegno');
  for (const s of o.statiDa(['worst'])) {
    const { ctx, page } = await o.apri(s, 'plancia', VP['1280x800'], { noPulito: true });
    const mc = await o.mancanti(page, ['raggruppa']);
    if (mc.length) { o.nonApplicabile('V2b', s, mc); await ctx.close(); continue; }
    const d = () => page.evaluate(dd => [...document.querySelectorAll(dd)].map(x => (x.id || x.className || x.dataset.dept || '?') + ':' + ((x.querySelector('summary') || {}).textContent || '').slice(0, 25) + '=' + (x.open ? 1 : 0)), dd);
    await page.evaluate(dd => document.querySelectorAll(dd).forEach(x => x.open = true), dd);
    const r = { prima: await d() };
    await page.evaluate(sel => document.querySelector(sel).click(), o.q('raggruppaNonPremuto')); await page.waitForTimeout(200); r.dopo = await d();
    await page.evaluate(sel => document.querySelector(sel).click(), o.q('raggruppaNonPremuto')); await page.waitForTimeout(200); r.ritorno = await d();
    const aperti = a => a.filter(x => /=1$/.test(x)).length;
    o.riga('V2b', s, 'informativo', { ...r, aperti: { prima: aperti(r.prima), dopo: aperti(r.dopo), ritorno: aperti(r.ritorno) } }, null);
    await ctx.close();
  }
});
