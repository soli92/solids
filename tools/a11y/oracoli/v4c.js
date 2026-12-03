/* V4c - diagnostica (informativo): pannelli del compartimento Flusso agenti a 1920x1080, con altezza di contenuto,
   altezza visibile, overflow, tabindex e controlli focalizzabili. Mostra perche' un pannello che scorre di pochi px
   (7 px nel prototipo) e' escluso dal verdetto di V4. */
const { esegui, VP } = require('./lib.js');
esegui('v4c', async o => {
  for (const s of o.statiDa(['worst'])) {
    const { ctx, page } = await o.apri(s, o.compartimenti(['flusso-agenti'])[0], VP['1920x1080']);
    const mc = await o.mancanti(page, ['pannello']);
    if (mc.length) { o.nonApplicabile('V4c', s, mc); await ctx.close(); continue; }
    const v = await page.evaluate(sel => [...document.querySelectorAll(sel)].map(p => ({ n: p.dataset.p, sh: p.scrollHeight, ch: p.clientHeight, ov: getComputedStyle(p).overflowY, bg: getComputedStyle(p).backgroundImage.slice(0, 40), ti: p.getAttribute('tabindex'), kids: p.querySelectorAll('button,a,input,summary').length })), o.q('pannello'));
    o.riga('V4c', s, 'informativo', { pannelli: v }, null); await ctx.close();
  }
});
