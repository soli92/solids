/* AC9 (US-457, TSK-1128) - axe in modalita' rigorosa: TUTTE le regole, non solo V5/V9.
   Tag: wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa, best-practice. Soglia: 0 violazioni per cella.

   Righe
     AC9-axe       6 viewport (VP6) x 5 compartimenti, nello stato con cui e' avviato il server
     AC9-cassetto  375x812 con tocco (hasTouch), un tocco su navBtn apre il cassetto, per compartimento.
                   Precondizione verificata: aria-expanded="true" e fuoco dentro navLista. Se il cassetto
                   non si apre la cella e' `fail` (difetto), non `non_applicabile`.
   Lo stato della build viene dalla radice del server (bersagli.js: statoDaUrl false): un server per stato,
   con tests/visual/_servi_stati.py, e --stato=<nome> per etichettare le celle e il file di uscita.

   Prova per mutazione (--muta=ac9-voce-senza-nome | ac9-voce-contrasto, file in mutazioni/, con --solo=cassetto
   per farla breve): la prima voce del cassetto senza nome accessibile (link-name) o a 2,32:1 (color-contrast).
   L'oracolo deve dare `fail`, e la riga AC9-mutazione dice se axe ha indicato un nodo dentro il cassetto.
   Uscita 0 sempre: l'esito sta nel JSON.

   Uso: node tools/a11y/oracoli/ac9.js --bersaglio=build --url=http://127.0.0.1:<porta>/ --stato=worst [--solo=matrice|cassetto] [--muta=ac9-voce-senza-nome|ac9-voce-contrasto] */
const { esegui, VP, VP6, AXE } = require('./lib.js');

const TAG = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];
const COMP = ['plancia', 'grafo-wiki', 'flusso-agenti', 'stato-dati', 'reparti'];

async function violazioni(page, ax) {
  await page.evaluate(ax);
  return page.evaluate(async tag => {
    const res = await axe.run(document, { runOnly: { type: 'tag', values: tag }, resultTypes: ['violations'] });
    return res.violations.map(x => ({ id: x.id, impatto: x.impact, n: x.nodes.length, t: x.nodes.slice(0, 5).map(n => n.target.join(' ')) }));
  }, TAG);
}

esegui('ac9', async o => {
  // la mutazione (--muta=<file in mutazioni/>) la inietta lib.js all'apertura di ogni pagina
  const ax = AXE(), s = o.A.stato || 'radice', solo = o.A.args.solo, muta = typeof o.A.args.muta === 'string' ? o.A.args.muta : null;

  if (solo !== 'cassetto' && !muta) {
    for (const vpn of VP6) for (const comp of o.compartimenti(COMP)) {
      const cella = `${vpn}|${comp || 'pagina'}|${s}`;
      const { ctx, page } = await o.apri(s, comp, VP[vpn]);
      const v = await violazioni(page, ax);
      o.riga('AC9-axe', cella, v.length ? 'fail' : 'pass', { violazioni: v, pageerrors: page.errs }, { violazioni: 0 });
      await ctx.close();
    }
  }

  if (solo !== 'matrice') {
    for (const comp of o.compartimenti(COMP)) {
      const cella = `375x812|tocco|${comp || 'pagina'}|${s}${muta ? '|muta=' + muta : ''}`;
      const { ctx, page } = await o.apri(s, comp, VP['375x812'], { touch: true });
      const mc = await o.mancanti(page, ['navBtn', 'navLista']);
      if (mc.length) { o.nonApplicabile('AC9-cassetto', cella, mc, 'cassetto assente'); await ctx.close(); continue; }
      const nb = o.q('navBtn'), nl = o.q('navLista');
      await page.tap(nb); await page.waitForTimeout(400);
      const aperto = await page.evaluate(([nb, nl]) => ({ exp: document.querySelector(nb).getAttribute('aria-expanded'),
        fuocoDentro: !!(document.activeElement && document.activeElement.closest(nl)) }), [nb, nl]);
      if (aperto.exp !== 'true' || !aperto.fuocoDentro) {
        o.riga('AC9-cassetto', cella, 'fail', { aperto, pageerrors: page.errs }, { violazioni: 0 }, 'il cassetto non si apre al tocco');
        await ctx.close(); continue;
      }
      const v = await violazioni(page, ax);
      const nelCassetto = await page.evaluate(([nl, ts]) => ts.filter(t => { try { const e = document.querySelector(t); return !!(e && e.closest(nl)); } catch (_) { return false; } }),
        [nl, v.flatMap(x => x.t)]);
      o.riga('AC9-cassetto', cella, v.length ? 'fail' : 'pass', { aperto, violazioni: v, pageerrors: page.errs }, { violazioni: 0 });
      if (muta) o.riga('AC9-mutazione', cella, nelCassetto.length ? 'pass' : 'fail',
        { mutazione: muta, nodi_nel_cassetto: nelCassetto }, { rilevata_nel_cassetto: true });
      await ctx.close();
    }
  }
});
