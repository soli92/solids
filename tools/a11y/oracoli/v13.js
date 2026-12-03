/* V13 - lunghezza di riga della «Verifica del confine»: massimo di caratteri per riga reale di .nota e delle voci della lista,
   a 1024, 1280, 1920, 2560. Selettori richiesti: verDett, verTesti, verNota. Soglia: <= 80 caratteri (WCAG 1.4.8, AAA;
   il triage non fissava un valore: 80 e' dichiarato qui). Controllo (V13-controllo): con il limite di larghezza tolto, a 2560
   la riga torna oltre la soglia, quindi l'oracolo vede una riga lunga. */
const { esegui, VP } = require('./lib.js');
const RIGHE = ([det, testi, nota]) => { const d = document.querySelector(det); d.open = true; const els = [...d.querySelectorAll(testi.replace(/#ver-det /g, ''))]; let mx = 0, mxEl = '';
  els.forEach(el => { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); const lines = {}; let n;
    while (n = w.nextNode()) { const t = n.textContent; const re = /\S+\s*/g; let m; while (m = re.exec(t)) { const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length); const rc = r.getClientRects(); if (!rc.length) continue;
      const k = el.tagName + Math.round(rc[0].top / 3); lines[k] = (lines[k] || 0) + m[0].replace(/\s+$/, '').length + (m[0].length > m[0].replace(/\s+$/, '').length ? 1 : 0); } }
    const L = Object.values(lines); if (!L.length) return; const m2 = Math.max(...L); if (m2 > mx) { mx = m2; mxEl = el.className || el.tagName; } });
  return { max: mx, el: mxEl, nota: Math.round(d.querySelector(nota.replace('#ver-det ', '')).getBoundingClientRect().width) }; };
// TSK-1175: la nota del verificatore arriva dopo `data-pronto`; senza aspettarla V13 dava n/a in 1 lancio su 5 a 2560.
// Si aspetta il segnale dichiarato dal bersaglio (`verPronto`), se lo ha; la sua assenza dopo 15 s va fra gli errori.
async function attendiVerifica(o, page) {
  if (o.S.verPronto === undefined) return;
  await page.waitForSelector(o.q('verPronto'), { timeout: 15000 }).catch(() => page.errs.push('attesa: ' + o.q('verPronto') + ' assente dopo 15 s'));
}
esegui('v13', async o => {
  const arg = [o.q('verDett'), o.q('verTesti'), o.q('verNota')], st = o.statiDa(['worst'])[0], SOGLIA = 80;
  for (const vpn of ['1024x768', '1280x800', '1920x1080', '2560x1440']) {
    const { ctx, page } = await o.apri(st, 'plancia', VP[vpn]);
    await attendiVerifica(o, page);
    const mc = await o.mancanti(page, ['verDett', 'verNota']);
    if (mc.length) { o.nonApplicabile('V13', vpn, mc); await ctx.close(); continue; }
    const r = await page.evaluate(RIGHE, arg);
    o.riga('V13', vpn, r.max > 0 && r.max <= SOGLIA ? 'pass' : 'fail', r, { caratteri_per_riga: '<= ' + SOGLIA });
    await ctx.close();
  }
  {
    const { ctx, page } = await o.apri(st, 'plancia', VP['2560x1440']);
    await attendiVerifica(o, page);
    const mc = await o.mancanti(page, ['verDett', 'verNota']);
    if (mc.length) o.nonApplicabile('V13-controllo', '2560x1440', mc);
    else {
      await page.addStyleTag({ content: o.q('verLimitato') + '{max-width:none!important}' });
      const r = await page.evaluate(RIGHE, arg);
      o.riga('V13-controllo', '2560x1440', r.max > SOGLIA ? 'pass' : 'fail', r, { caratteri_per_riga: '> ' + SOGLIA }, 'limite tolto: l\'oracolo vede la riga lunga');
    }
    await ctx.close();
  }
});
