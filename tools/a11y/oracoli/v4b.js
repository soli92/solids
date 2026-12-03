/* V4b - segnale di scorrimento (ombra ai bordi) dei pannelli scorrevoli, 1024x768 e 1920x1080, tema chiaro,
   4 compartimenti, stato worst. Selettore richiesto: pannello (con data-p). Soglia: scarto di canale > 12 al bordo.
   Passa se ogni pannello scorrevole ha l'ombra in basso a inizio corsa, in alto dopo 120 px di scorrimento, nessuna
   ombra in basso a fine corsa, e i pannelli non scorrevoli non ne hanno. Pannelli che scorrono < 16 px: esclusi (v4c.js).
   Controllo: su un file senza ombre lo scarto e' 0 (l'oracolo non inventa segnali). */
const { esegui, VP, COMPARTIMENTI } = require('./lib.js');
const { misuraPannelli, verdetto } = require('./ombre.js');
esegui('v4b', async o => {
  for (const vpn of ['1024x768', '1920x1080']) for (const comp of o.compartimenti(['plancia', 'grafo-wiki', 'flusso-agenti', 'stato-dati'])) for (const s of o.statiDa(['worst'])) {
    const cella = `${vpn}|chiaro|${comp}|${s}`;
    const { ctx, page } = await o.apri(s, comp, VP[vpn], { t: 'chiaro' });
    const mc = await o.mancanti(page, ['pannello']);
    if (mc.length) { o.nonApplicabile('V4b', cella, mc); await ctx.close(); continue; }
    const r = await misuraPannelli(page, o.q('pannello')), v = verdetto(r);
    o.riga('V4b', cella, v.ok ? 'pass' : 'fail', { ...v, pannelli: r }, { scarto_canale: '> 12' });
    await ctx.close();
  }
});
