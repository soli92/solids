/* V14 - replay del Grafo della wiki: il contatore «in corso» e l'annuncio coincidono con i nodi distinti nel DOM.
   Selettori richiesti: mappaPlay, mappaConta, mappaLive, mappaTocco. Il DOM-distinti e' calcolato dall'oracolo (valori distinti di
   data-i dei tocchi). Passa se: 0 campioni in cui il numero del contatore («pagine toccate: N») e' diverso dai nodi distinti,
   e ogni annuncio con un numero («Pagine toccate: N ...», «pagine toccate alla fine della registrazione: N ...») e' uguale ai nodi distinti nel DOM
   al momento dell'annuncio. Durata massima 40 s (il replay dura circa 17 s). Non giudica la semantica del decadimento. */
const { esegui, VP } = require('./lib.js');
esegui('v14', async o => {
  const st = o.statiDa(['worst'])[0];
  const { ctx, page } = await o.apri(st, 'grafo-wiki', VP['1280x800']);
  const mc = await o.mancanti(page, ['mappaPlay', 'mappaConta', 'mappaLive']);
  if (mc.length) { o.nonApplicabile('V14', '1280x800', mc); await ctx.close(); return; }
  const [PLAY, CONTA, LIVE, TOCCO] = ['mappaPlay', 'mappaConta', 'mappaLive', 'mappaTocco'].map(k => o.q(k));
  await page.evaluate(([LIVE, TOCCO]) => { window.__lv = []; window.DIST = () => new Set([...document.querySelectorAll(TOCCO)].map(g => g.dataset.i)).size; const l = document.querySelector(LIVE);
    new MutationObserver(() => window.__lv.push([l.textContent, window.DIST(), document.querySelectorAll(TOCCO).length])).observe(l, { childList: true, characterData: true, subtree: true }); }, [LIVE, TOCCO]);
  await page.evaluate(sel => document.querySelector(sel).click(), PLAY);
  const camp = [], t0 = Date.now(); let fine = false;
  while (Date.now() - t0 < 40000 && !fine) {
    camp.push(await page.evaluate(([CONTA, TOCCO]) => ({ c: document.querySelector(CONTA).textContent, dist: window.DIST(), tocchi: document.querySelectorAll(TOCCO).length }), [CONTA, TOCCO]));
    fine = await page.evaluate(sel => /conclusa/.test(document.querySelector(sel).textContent), LIVE); await page.waitForTimeout(100);
  }
  const live = await page.evaluate(() => window.__lv);
  const num = c => { const m = c.match(/pagine toccate(?: alla fine della registrazione| \(distinte\))?: (\d+)/i); return m ? +m[1] : null; };
  const disc = camp.filter(x => num(x.c) !== x.dist), fin = camp[camp.length - 1];
  const annunci = live.map(x => { const m = x[0].match(/[Pp]agine toccate(?: alla fine della registrazione)?: (\d+)/); return { t: x[0], numero: m ? +m[1] : null, domDistinti: x[1], domTocchi: x[2] }; });
  const annDisc = annunci.filter(a => a.numero !== null && a.numero !== a.domDistinti);
  const ok = camp.length > 0 && disc.length === 0 && annDisc.length === 0;
  o.riga('V14', '1280x800', ok ? 'pass' : 'fail', { durata_ms: Date.now() - t0, campioni: camp.length, discordanti_contatore_vs_DOMdistinti: disc.length, annunci_discordanti: annDisc.length,
    campioni_con_dist_diverso_da_tocchi: camp.filter(x => x.dist !== x.tocchi).length, esempio: disc[0] || null, finale: fin, annunci }, { campioni_discordanti: 0, annunci_discordanti: 0 });
  await ctx.close();
});
