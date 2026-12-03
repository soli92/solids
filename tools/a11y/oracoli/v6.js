/* V6 - verificatore del Resoconto (G10): rileva le alterazioni del DOM che nascondono un errore.
   Selettori richiesti: resoconto, fattoConId. Il verificatore deve esporre verify()/F nel file servito: l'oracolo lo
   strumenta con una riga aggiunta alla risposta (i file su disco non sono toccati; identica per ogni bersaglio),
   sostituendo `var VLAB=`. Se la riga non si applica (verificatore assente) l'esito e' non_applicabile.
   Passa se: base e modifica neutra (data-x) non fanno fallire nulla; le alterazioni M6 (parola visibile errore->info),
   M8 (display:none), M12 (visibility:hidden), X1 (opacity:0), X2 (.gr display:none), X3 (.gr font-size:0) sono rilevate.
   Limiti noti, riportati ma non giudicati (riga V6-limiti): X4 (color:transparent), X5 (altezza 0 + overflow),
   X6 (clip-path): il verificatore non li rileva. Lo stato wave non ha chip d'errore: mutazioni non applicabili. */
const { esegui, VP } = require('./lib.js');
const MUT = {
  base: c => {},
  neutra_data_x: c => { c.querySelectorAll('.fatto').forEach(e => e.setAttribute('data-x', '1')); },
  M6_parola_visibile_errore_diventa_info: c => { const m = [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)); m.querySelector('.gr').innerHTML = 'info'; },
  M8_display_none_chip: c => { [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)).style.display = 'none'; },
  M12_visibility_hidden: c => { [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)).style.visibility = 'hidden'; },
  X1_opacity_0_chip: c => { [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)).style.opacity = '0'; },
  X2_gr_display_none: c => { [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)).querySelector('.gr').style.display = 'none'; },
  X3_gr_font_size_0: c => { [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)).querySelector('.gr').style.fontSize = '0'; },
  X4_ft_colore_trasparente: c => { [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)).querySelector('.ft').style.color = 'transparent'; },
  X5_chip_altezza0_overflow: c => { const e = [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)); e.style.height = '0'; e.style.overflow = 'hidden'; e.style.padding = '0'; e.style.border = '0'; },
  X6_chip_clip_path: c => { [...c.querySelectorAll('.fatto[data-id]')].find(e => /errore|fonte guasta/.test(e.dataset.sev)).style.clipPath = 'inset(100%)'; },
};
const DEVE_RILEVARE = ['M6_parola_visibile_errore_diventa_info', 'M8_display_none_chip', 'M12_visibility_hidden', 'X1_opacity_0_chip', 'X2_gr_display_none', 'X3_gr_font_size_0'];
const LIMITI = ['X4_ft_colore_trasparente', 'X5_chip_altezza0_overflow', 'X6_chip_clip_path'];
esegui('v6', async o => {
  for (const s of o.statiDa(['worst', 'guasta', 'wave'])) for (const vpn of ['1280x800', '375x812']) {
    const cella = `${vpn}|${s}`, vp = VP[vpn];
    const ctx = await o.br.newContext({ viewport: { width: vp[0], height: vp[1] } }); const page = await ctx.newPage(); page.errs = [];
    let strumentato = false;
    await page.route(/\.html($|\?)/, async route => { const r = await route.fetch(); let b = await r.text();
      if (b.includes('var VLAB=')) { strumentato = true; b = b.replace('var VLAB=', 'window.__h={verify:verify,F:function(){return F0}};var VLAB='); } route.fulfill({ response: r, body: b }); });
    await page.goto(o.url(s, 'plancia')); await page.waitForTimeout(400);
    const ok = strumentato && await page.evaluate(() => !!window.__h);
    const mc = ok ? await o.mancanti(page, ['resoconto', 'fattoConId']) : ['verificatore verify()/F (var VLAB=)'];
    if (mc.length) { o.nonApplicabile('V6', cella, mc, 'verificatore assente'); await ctx.close(); continue; }
    const r = {};
    for (const [n, fn] of Object.entries(MUT)) {
      r[n] = await page.evaluate(([src, rs]) => { const root = document.querySelector(rs); const c = root.cloneNode(true); const h = document.createElement('div'); h.setAttribute('aria-hidden', 'true');
        h.style.cssText = 'position:absolute;left:-99999px;top:0;width:' + Math.max(320, Math.round(root.getBoundingClientRect().width)) + 'px'; document.body.appendChild(h); h.appendChild(c);
        let ok = true; try { (new Function('c', '(' + src + ')(c)'))(c); } catch (e) { ok = 'n/a:' + e.message.slice(0, 40); }
        if (ok !== true) { h.remove(); return ok; }
        const res = window.__h.verify(c, window.__h.F()); h.remove(); return { fallisce: res.filter(x => !x[1]).map(x => x[0]), tot: res.length }; }, [fn.toString(), o.q('resoconto')]);
    }
    const rilev = n => typeof r[n] === 'object' && r[n].fallisce.length > 0;
    const applicabili = DEVE_RILEVARE.every(n => typeof r[n] === 'object');
    if (!applicabili) { o.riga('V6', cella, 'non_applicabile', { mutazioni: r }, null, 'nessun chip d\'errore nello stato: mutazioni non applicabili'); }
    else {
      const cond = { base_non_fallisce: typeof r.base === 'object' && r.base.fallisce.length === 0, neutra_non_fallisce: typeof r.neutra_data_x === 'object' && r.neutra_data_x.fallisce.length === 0 };
      DEVE_RILEVARE.forEach(n => cond[n.split('_')[0] + '_rilevata'] = rilev(n));
      o.riga('V6', cella, Object.values(cond).every(Boolean) ? 'pass' : 'fail', { condizioni: cond, mutazioni: r }, { mutazioni_rilevate: DEVE_RILEVARE.length + ' su ' + DEVE_RILEVARE.length });
      o.riga('V6-limiti', cella, 'informativo', Object.fromEntries(LIMITI.map(n => [n.split('_')[0], rilev(n) ? 'rilevata' : 'non rilevata'])), null, 'limite noto: fuori dal perimetro di V6');
    }
    await ctx.close();
  }
});
