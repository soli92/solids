/* V7 gate (con le estensioni «No» e canale caduto), V8 vicinato (annunci e fuoco; con tocco reale),
   V11 nome accessibile del pulsante dei compartimenti, G6 frase di perimetro di «Agenti in corso».
   Selettori richiesti: V7 gate, gateRisposta; V8 vicNodo, vicPag; V11 navBtn (navCorrente e' facoltativo); G6 fattiResoconto.

   V7 passa se: stato worst, dopo «Sì» (e, in cella separata, «No») i pulsanti scendono a 0, la domanda diventa «Risposta
   ... inviata», il fuoco va a #gate-esito (non resta sul pulsante) e la regione live-gate cambia; senza gate: sulla build
   segue la fonte dei gate (/api/state, scrittura_disponibile: osservabile -> «Nessun gate in attesa», altrimenti «Non
   osservabile»); sul prototipo per stato (guasta: «Non osservabile»; riposo e wave: «Nessun gate in attesa»). Estensione caduto (?k=caduto, solo bersagli con stato da URL):
   i pulsanti restano ma sono tutti aria-disabled e il click non produce «Risposta».
   V8 passa se, per ogni azione abilitata (avanti, indietro, selezione) il fuoco non e' su BODY e la regione live cambia
   (almeno 1 annuncio); estensione tocco: un tap reale su un vicino lo porta al centro e viene annunciato.
   V11 passa se il nome accessibile non e' vuoto, e' contenuto nel testo visibile (WCAG 2.5.3) e non coincide con il nome del
   compartimento corrente (il difetto: il pulsante si chiamava come la pagina, non come la sua funzione).
   G6 passa se, in riposo/wave/worst, OGNI fatto «Agenti in corso» porta la frase di perimetro («non osserva altre sessioni»);
   in guasta ogni fatto e' «non osservabile» e non porta il numero. */
const { esegui, VP, OSSERVA_LIVE } = require('./lib.js');
esegui('v7v8v11g6', async o => {
  const S = k => o.q(k);
  // TSK-1175: --solo=v7,g6 esegue solo le sezioni nominate (per le ripetizioni e le mutazioni); senza, tutte
  const solo = typeof o.A.args.solo === 'string' ? o.A.args.solo.split(',') : null, vuole = x => !solo || solo.includes(x);
  // ---------- V7
  if (vuole('v7')) {
  const gate = page => page.evaluate(([g, gr, gl]) => { const e = document.querySelector(g); return { txt: (e ? e.textContent : '').replace(/\s+/g, ' ').slice(0, 330), btn: document.querySelectorAll(gr).length,
    disabled: [...document.querySelectorAll(gr)].filter(b => b.getAttribute('aria-disabled') === 'true').length, ae: document.activeElement.tagName + '#' + document.activeElement.id, live: (document.querySelector(gl) || {}).textContent || null }; }, [S('gate'), S('gateRisposta'), S('gateLive')]);
  for (const s of o.statiDa(['riposo', 'wave', 'worst', 'guasta'])) {
    const { ctx, page } = await o.apri(s, 'plancia', VP['1280x800']);
    const mc = await o.mancanti(page, ['gate']);
    if (mc.length) { o.nonApplicabile('V7', s, mc); await ctx.close(); continue; }
    const r = { prima_click: await gate(page) };
    await page.evaluate(OSSERVA_LIVE(S('livePerAnnunci')));
    let cond;
    if (r.prima_click.btn) {
      await page.click(o.q('gateRispostaValore', 'Sì')); await page.waitForTimeout(300); r.dopo_si = await gate(page); r.annunci = await page.evaluate(() => window.__ann);
      cond = { pulsanti_a_0: r.dopo_si.btn === 0, risposta_inviata: /Risposta/.test(r.dopo_si.txt), fuoco_su_esito: r.dopo_si.ae === 'P#gate-esito', annuncio: r.annunci.length >= 1 };
    } else {
      // TSK-1175: sulla build il gate vive in memoria nella plancia e dipende dalla sessione, non dai file della radice:
      // la radice guasta non guasta la fonte dei gate (misurato: /api/state scrittura_disponibile true su guasta e
      // riposo). Quindi la regola segue la fonte: osservabile -> «Nessun gate in attesa», non osservabile -> «Non
      // osservabile» e non «Nessun gate». La fonte si legge dal server con page.request, fuori dalla pagina (una
      // mutazione della pagina non la falsa). Senza /api/state (prototipo) resta la regola per stato dei dati.
      r.fonte_gate = await page.request.get(new URL('/api/state', page.url()).href).then(async x => {
        if (!x.ok()) return null; const d = await x.json(); const w = d && d.scrittura;
        return w && typeof w.scrittura_disponibile === 'boolean' ? { osservabile: w.scrittura_disponibile, ragione: w.ragione_indisponibile || null } : null; }).catch(() => null);
      const nonOss = /Non osservabile/i.test(r.prima_click.txt), nessuno = /Nessun gate in attesa/.test(r.prima_click.txt);
      if (r.fonte_gate) cond = r.fonte_gate.osservabile ? { fonte_osservabile_nessun_gate: nessuno } : { fonte_non_osservabile: nonOss && !nessuno };
      else if (o.statoDati(s) === 'guasta') cond = { non_osservabile: nonOss };
      else cond = { nessun_gate: nessuno };
    }
    o.riga('V7', s, Object.values(cond).every(Boolean) ? 'pass' : 'fail', { stato_dati: o.statoDati(s), condizioni: cond, ...r }, { pulsanti_dopo_risposta: 0, annunci: '>= 1' });
    await ctx.close();
  }
  { // estensione: «No»
    for (const s of o.statiDa(['worst'])) {
      const { ctx, page } = await o.apri(s, 'plancia', VP['1280x800']);
      const mc = await o.mancanti(page, ['gateRisposta']);
      if (mc.length) { o.nonApplicabile('V7-no', s, mc); await ctx.close(); continue; }
      await page.evaluate(OSSERVA_LIVE(S('livePerAnnunci')));
      const r = { prima_click: await gate(page) };
      await page.click(o.q('gateRispostaValore', 'No')); await page.waitForTimeout(300); r.dopo_no = await gate(page); r.annunci = await page.evaluate(() => window.__ann);
      const cond = { pulsanti_a_0: r.dopo_no.btn === 0, risposta_inviata: /Risposta/.test(r.dopo_no.txt), fuoco_su_esito: r.dopo_no.ae === 'P#gate-esito', annuncio: r.annunci.length >= 1 };
      o.riga('V7-no', s, Object.values(cond).every(Boolean) ? 'pass' : 'fail', { condizioni: cond, ...r }, { pulsanti_dopo_risposta: 0, annunci: '>= 1' }); await ctx.close();
    }
    for (const s of o.statiDa(['worst'])) {
      if (!o.B.statoDaUrl) { o.riga('V7-caduto', s, 'non_applicabile', { motivo: 'il canale caduto si forza da URL (?k=caduto) solo sul prototipo; sulla plancia servita va costruito con la radice' }, null); continue; }
      const { ctx, page } = await o.apri(s, 'plancia', VP['1280x800'], { k: 'caduto' });
      const mc = await o.mancanti(page, ['gateRisposta']);
      if (mc.length) { o.nonApplicabile('V7-caduto', s, mc); await ctx.close(); continue; }
      const r = { prima_click: await gate(page) };
      await page.evaluate(sel => document.querySelector(sel).click(), o.q('gateRispostaValore', 'Sì')); await page.waitForTimeout(300); r.dopo_click = await gate(page);
      const cond = { pulsanti_presenti: r.prima_click.btn > 0, tutti_disabilitati: r.prima_click.btn === r.prima_click.disabled, click_non_invia: !/Risposta/.test(r.dopo_click.txt) && r.dopo_click.btn === r.prima_click.btn };
      o.riga('V7-caduto', s, Object.values(cond).every(Boolean) ? 'pass' : 'fail', { condizioni: cond, ...r }, { pulsanti_disabilitati: 'tutti', invio: 'nessuno' }); await ctx.close();
    }
  }
  }
  // ---------- V8
  if (vuole('v8')) {
  for (const vpn of ['375x812', '320x568']) {
    const { ctx, page } = await o.apri(o.statiDa(['worst'])[0], 'grafo-wiki', VP[vpn]);
    const mc = await o.mancanti(page, ['vicNodo', 'vicPag']);
    if (mc.length) { o.nonApplicabile('V8', vpn, mc); await ctx.close(); continue; }
    await page.evaluate(OSSERVA_LIVE(S('livePerAnnunci')));
    const r = { azioni: [], modo: await page.evaluate(a => document.documentElement.getAttribute(a), S('modoAttr')) };
    const az = async (nome, fn) => { await page.evaluate(() => { window.__ann = []; }); const ok = await fn(); await page.waitForTimeout(250);
      r.azioni.push({ nome, ok, ae: await page.evaluate(() => document.activeElement === document.body ? 'BODY' : document.activeElement.tagName + '#' + (document.activeElement.id || document.activeElement.className).slice(0, 20)), ann: (await page.evaluate(() => window.__ann)).length }); };
    for (let i = 0; i < 4; i++) await az('avanti' + i, async () => { const b = page.locator(S('vicPag')); if (await b.getAttribute('aria-disabled') === 'true') return 'dis'; await b.scrollIntoViewIfNeeded(); await b.click(); return 1; });
    for (let i = 0; i < 2; i++) await az('indietro' + i, async () => { const b = page.locator(S('vicPagIndietro')); if (await b.getAttribute('aria-disabled') === 'true') return 'dis'; await b.click(); return 1; });
    await az('scelta_vicino', async () => { const b = page.locator(S('vicNodo')).first(); await b.scrollIntoViewIfNeeded(); await b.click(); return 1; });
    const att = r.azioni.filter(a => a.ok === 1);
    const cond = { azioni_eseguite: att.length >= 5, fuoco_non_su_body: att.every(a => a.ae !== 'BODY'), annunciate: att.every(a => a.ann >= 1) };
    o.riga('V8', vpn, Object.values(cond).every(Boolean) ? 'pass' : 'fail', { condizioni: cond, ...r, errs: page.errs }, { annunci_per_azione: '>= 1', fuoco_su_body: 0 });
    await ctx.close();
  }
  for (const vpn of ['375x812', '320x568']) { // estensione: tocco reale
    const { ctx, page } = await o.apri(o.statiDa(['worst'])[0], 'grafo-wiki', VP[vpn], { touch: true });
    const mc = await o.mancanti(page, ['vicNodo', 'vicCentro']);
    if (mc.length) { o.nonApplicabile('V8-tocco', vpn, mc); await ctx.close(); continue; }
    await page.evaluate(OSSERVA_LIVE(S('livePerAnnunci')));
    const first = page.locator(S('vicNodo')).first(); await first.scrollIntoViewIfNeeded();
    const nome = await first.locator(S('vicNome')).first().textContent(); const bb = await first.boundingBox();
    await page.touchscreen.tap(bb.x + bb.width / 2, bb.y + bb.height / 2); await page.waitForTimeout(250);
    const centro = await page.locator(S('vicCentro')).first().textContent(); const ann = await page.evaluate(() => window.__ann.length);
    const cond = { al_centro: centro === nome, annunciato: ann >= 1 };
    o.riga('V8-tocco', vpn, Object.values(cond).every(Boolean) ? 'pass' : 'fail', { condizioni: cond, nome, centro, annunci: ann, dimBottone: [Math.round(bb.width), Math.round(bb.height)] }, { annunci: '>= 1' });
    await ctx.close();
  }
  }
  // ---------- V11
  if (vuole('v11')) {
  {
    const { ctx, page } = await o.apri(o.statiDa(['worst'])[0], 'grafo-wiki', VP['375x812']);
    const mc = await o.mancanti(page, ['navBtn']);
    if (mc.length) o.nonApplicabile('V11', '375x812', mc);
    else {
      const c = await ctx.newCDPSession(page); await c.send('Accessibility.enable');
      const { nodes } = await c.send('Accessibility.getFullAXTree');
      const n = nodes.find(x => x.role && x.role.value === 'button' && x.name && /Compartimenti|Settori|Grafo/.test(x.name.value) && x.properties && x.properties.some(p => p.name === 'expanded'));
      const vis = await page.evaluate(sel => document.querySelector(sel).innerText.replace(/\s+/g, ' '), S('navBtn'));
      const nome = n && n.name.value;
      const norm = t => (t || '').toLowerCase().replace(/[^\p{L}\p{N} ]/gu, ' ').replace(/\s+/g, ' ').trim();
      const corr = await page.evaluate(sel => { const e = document.querySelector(sel); return e ? e.textContent.replace(/\s+/g, ' ').trim() : null; }, S('navCorrente'));
      const cond = { nome_non_vuoto: !!nome, contenuto_nel_testo_visibile: !!nome && norm(vis).includes(norm(nome)), non_e_il_compartimento_corrente: corr === null || norm(nome) !== norm(corr) };
      o.riga('V11', '375x812', Object.values(cond).every(Boolean) ? 'pass' : 'fail', { condizioni: cond, nome, descrizione: n && n.description && n.description.value, testoVisibile: vis, compartimentoCorrente: corr }, { regola: 'nome accessibile = funzione del pulsante, contenuto nel testo visibile (2.5.3), diverso dal compartimento corrente' });
    }
    await ctx.close();
  }
  }
  // ---------- G6
  if (vuole('g6')) {
  for (const s of o.statiDa(['riposo', 'wave', 'worst', 'guasta'])) {
    const { ctx, page } = await o.apri(s, 'plancia', VP['1280x800']);
    const mc = await o.mancanti(page, ['fattiResoconto']);
    if (mc.length) { o.nonApplicabile('G6', s, mc); await ctx.close(); continue; }
    const f = await page.evaluate(sel => [...document.querySelectorAll(sel)].filter(x => /Agenti in corso/.test(x.textContent) && !/Agenti in corso in /.test(x.textContent)).map(x => x.textContent.replace(/\s+/g, ' ').slice(0, 420)), S('fattiResoconto'));
    // TSK-1175 (decisione del coordinamento, 2026-11-24): la regola vale per OGNI fatto «Agenti in corso», non per
    // uno (prima `some`: troppo permissivo, passava con un secondo fatto senza perimetro). guasta: non osservabile
    // e senza numero; altri stati: frase di perimetro. Lo stato dei dati da statoDati (sulla build s e' 'radice').
    const sd = o.statoDati(s);
    const regola = t => sd === 'guasta' ? /non osservabil[ei]/i.test(t) && !/Agenti in corso:?\s*\d+/.test(t) : /non osserva altre sessioni/.test(t);
    const fuori = f.filter(t => !regola(t));
    o.riga('G6', s, f.length > 0 && fuori.length === 0 ? 'pass' : 'fail', { stato_dati: sd, fatti: f, fuori_regola: fuori }, { frase: 'non osserva altre sessioni (guasta: non osservabile, senza numero) in ogni fatto', fuori_regola: 0 });
    await ctx.close();
  }
  }
});
