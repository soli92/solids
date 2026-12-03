/* C9 - il vicinato e' solo sul telefono, la mappa da 768 px in su (US-455 AC14).
   Selettori richiesti: vicTela, vicNodo, mappaSvg (anche l'attributo di <html> con la forma, riportato come dato).
   Per ogni viewport il compartimento Grafo della wiki deve mostrare:
     320x568, 375x812, 844x390            -> vicinato visibile (nodi del vicinato presenti), mappa non visibile
     768x1024, 1024x768, 1280x800, 1600x900, 1920x1080 -> mappa visibile (svg con area > 0), vicinato non visibile
   Il criterio e' la fascia di viewport (lato corto < 768 px = telefono), non lo spazio del pannello: un bersaglio che
   mostra il vicinato a 1024, 1280 o 1600 px ha il difetto. "Visibile" e' geometrico (area > 0, non display:none ne'
   visibility:hidden), non l'attributo. Stato worst (e riposo se il bersaglio lo accetta da URL), puntatore fine e tocco. */
const { esegui, VP } = require('./lib.js');
const ATTESO = { '320x568': 'vicinato', '375x812': 'vicinato', '844x390': 'vicinato', '768x1024': 'mappa', '1024x768': 'mappa', '1280x800': 'mappa', '1600x900': 'mappa', '1920x1080': 'mappa' };
esegui('c9', async o => {
  const vis = sel => { const e = document.querySelector(sel); if (!e) return false; const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  for (const s of o.statiDa(['worst', 'riposo'])) for (const touch of [false, true]) for (const [vpn, atteso] of Object.entries(ATTESO)) {
    const cella = `${vpn}|${s}|${touch ? 'tocco' : 'fine'}`;
    const { ctx, page } = await o.apri(s, 'grafo-wiki', VP[vpn], { touch });
    const mc = await o.mancanti(page, ['mappaSvg']).then(async a => a.concat(await o.mancanti(page, ['vicTela'])));
    if (mc.length === 2) { o.nonApplicabile('C9', cella, mc, 'il compartimento non ha ne\' mappa ne\' vicinato'); await ctx.close(); continue; }
    const m = await page.evaluate(([vicSel, nodoSel, mapSel, attr, fn]) => { const vis = new Function('sel', 'return (' + fn + ')(sel)');
      return { vicinatoVisibile: vis(vicSel) && document.querySelectorAll(nodoSel).length > 0, nodiVicinato: document.querySelectorAll(nodoSel).length, mappaVisibile: vis(mapSel), attributoForma: document.documentElement.getAttribute(attr) }; },
      [o.q('vicTela'), o.q('vicNodo'), o.q('mappaSvg'), o.q('modoAttr'), vis.toString()]);
    const trovato = m.vicinatoVisibile && !m.mappaVisibile ? 'vicinato' : m.mappaVisibile && !m.vicinatoVisibile ? 'mappa' : m.mappaVisibile && m.vicinatoVisibile ? 'entrambi' : 'nessuno';
    o.riga('C9', cella, trovato === atteso ? 'pass' : 'fail', { atteso, trovato, ...m }, { regola: 'lato corto < 768 px: vicinato; altrimenti: mappa' });
    await ctx.close();
  }
});
