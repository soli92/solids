/* V12 - contrasto degli archi di base della mappa (1.4.11, soglia 3:1), tema chiaro e scuro, mappa a 1920x1080 e 1440x900
   (e, per C9, a 1280x800 e 1024x768: dove il bersaglio mostra il vicinato la cella e' non_applicabile).
   Selettori richiesti: mappaBase, mappaSvg. Metodo: un sotto-percorso alla volta, tutto il resto nascosto; contrasto del pixel
   di picco su sfondo, DPR 1. Passa se nessuno dei sotto-percorsi (>= 30 px) campionati scende sotto 3:1.
   Controlli (riga V12-controllo, stesso arco): a 2 px >= 3:1, a 0,3 px < 3:1. Limite: la metrica e' il pixel piu' contrastato
   dell'arco, quindi un arco sottile a un solo pixel pieno arriva al contrasto del colore pieno.
   Estensione nodo selezionato (riga V12-foc, tema chiaro e scuro, 1920x1080): dopo la selezione di un nodo la mappa e' in stato
   `foc`; gli archi evidenziati (mappaEvidenza) devono restare >= 3:1; gli archi di base non adiacenti sono attenuati di
   proposito e vengono riportati (informativo), non giudicati. */
const { esegui, VP, lum, contrasto } = require('./lib.js');
const decode = require('./png.js');
esegui('v12', async o => {
  const BASE = o.q('mappaBase'), SVG = o.q('mappaSvg');
  async function misura(page, over, N, tieniFoc) {
    const info = await page.evaluate(([over, BASE, SVG, tieniFoc]) => { const p = document.querySelector(BASE); if (!p) return null; const svg = document.querySelector(SVG);
      if (!window.__d0) window.__d0 = p.getAttribute('d'); const subs = window.__d0.split(/(?=M)/).filter(s => s.trim());
      [...svg.children].forEach(c => { if (c !== p) c.style.visibility = 'hidden'; }); if (!tieniFoc) svg.classList.remove('foc');
      if (over) p.style.setProperty('stroke-width', over, 'important'); else p.style.removeProperty('stroke-width');
      svg.scrollIntoView({ block: 'center' }); return { n: subs.length }; }, [over, BASE, SVG, !!tieniFoc]);
    if (!info) return null;
    const res = [], pick = []; for (let i = 0; i < N; i++) pick.push(Math.floor(i * info.n / N));
    for (const i of pick) {
      const box = await page.evaluate(([i, BASE]) => { const p = document.querySelector(BASE); const subs = window.__d0.split(/(?=M)/).filter(s => s.trim()); p.setAttribute('d', subs[i]); const b = p.getBoundingClientRect(); return { x: b.left, y: b.top, w: b.width, h: b.height }; }, [i, BASE]);
      if (box.w * box.w + box.h * box.h < 900) continue;
      const clip = { x: Math.max(0, box.x - 6), y: Math.max(0, box.y - 6), width: Math.min(box.w + 12, 1500), height: Math.min(box.h + 12, 900) };
      const png = decode(await page.screenshot({ clip })); const Lb = lum(png.data[0], png.data[1], png.data[2]);
      let best = 1; for (let k = 0; k < png.data.length; k += 4) { const c = contrasto(lum(png.data[k], png.data[k + 1], png.data[k + 2]), Lb); if (c > best) best = c; }
      res.push({ i, len: Math.round(Math.hypot(box.w, box.h)), contrasto: +best.toFixed(2) });
    }
    await page.evaluate(([BASE]) => document.querySelector(BASE).setAttribute('d', window.__d0), [BASE]);
    return res;
  }
  const st = o.statiDa(['worst'])[0];
  for (const t of ['chiaro', 'scuro']) for (const vpn of ['1920x1080', '1440x900', '1280x800', '1024x768']) {
    const cella = `${vpn}|${t}`;
    const { ctx, page } = await o.apri(st, 'grafo-wiki', VP[vpn], { t });
    const mc = await o.mancanti(page, ['mappaBase', 'mappaSvg']);
    const modo = await page.evaluate(a => document.documentElement.getAttribute(a), o.q('modoAttr'));
    if (mc.length || (modo && modo !== 'mappa')) { o.nonApplicabile('V12', cella, mc.length ? mc : ['mappa (la pagina mostra: ' + modo + ')']); await ctx.close(); continue; }
    const base = await misura(page, null, 24);
    const stroke = await page.evaluate(sel => { const c = getComputedStyle(document.querySelector(sel)); return [c.strokeWidth, c.strokeOpacity, c.stroke]; }, BASE);
    const min = Math.min(...base.map(x => x.contrasto)), max = Math.max(...base.map(x => x.contrasto)), sotto3 = base.filter(x => x.contrasto < 3).length;
    o.riga('V12', cella, base.length > 0 && sotto3 === 0 ? 'pass' : 'fail', { modo, n: base.length, min, max, sotto3, stroke }, { contrasto_minimo: 3 });
    const c2 = await misura(page, '2', 12), c03 = await misura(page, '0.3', 12);
    const m2 = Math.min(...c2.map(x => x.contrasto)), m03 = Math.min(...c03.map(x => x.contrasto));
    o.riga('V12-controllo', cella, m2 >= 3 && m03 < 3 ? 'pass' : 'fail', { a_2px_min: m2, a_0_3px_min: m03 }, { a_2px: '>= 3', a_0_3px: '< 3' }, 'l\'oracolo distingue un arco spesso da uno sottile');
    await ctx.close();
  }
  // estensione: nodo selezionato
  for (const t of ['chiaro', 'scuro']) {
    const cella = `1920x1080|${t}`;
    const { ctx, page } = await o.apri(st, 'grafo-wiki', VP['1920x1080'], { t });
    const mc = await o.mancanti(page, ['mappaNodo', 'mappaSvg', 'mappaEvidenza']);
    const modo = await page.evaluate(a => document.documentElement.getAttribute(a), o.q('modoAttr'));
    if (mc.length || (modo && modo !== 'mappa')) { o.nonApplicabile('V12-foc', cella, mc.length ? mc : ['mappa']); await ctx.close(); continue; }
    await page.evaluate(sel => document.querySelector(sel).scrollIntoView({ block: 'center' }), SVG);
    const pt = await page.evaluate(sel => { const cs = [...document.querySelectorAll(sel)]; for (const c of cs) { const r = c.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2; if (x > 4 && x < innerWidth - 4 && y > 4 && y < innerHeight - 4) return [x, y]; } return null; }, o.q('mappaNodo'));
    if (!pt) { o.nonApplicabile('V12-foc', cella, ['nodo visibile']); await ctx.close(); continue; }
    await page.mouse.click(pt[0], pt[1]); await page.waitForTimeout(300);
    const foc = await page.evaluate(sel => document.querySelector(sel).classList.contains('foc'), SVG);
    // archi di base con un nodo selezionato (non adiacenti: opacita' ridotta di proposito). Lo stato `foc` resta.
    const opacita = await page.evaluate(sel => getComputedStyle(document.querySelector(sel)).strokeOpacity, o.q('mappaBase'));
    const att = foc ? await misura(page, null, 12, true) : null;
    if (att && att.length) {
      const mn = Math.min(...att.map(x => x.contrasto)), mx = Math.max(...att.map(x => x.contrasto));
      o.riga('V12-foc-base', cella, mn >= 3 ? 'pass' : 'informativo', { n: att.length, min: mn, max: mx, stroke_opacity: opacita }, { contrasto_minimo: 3 },
        mn >= 3 ? null : 'attenuazione voluta: gli archi non adiacenti al nodo selezionato scendono sotto 3:1 di proposito (non e\' un pass)');
    } else o.riga('V12-foc-base', cella, 'non_applicabile', { foc, campioni: att ? att.length : 0 }, null, 'nessun arco di base misurabile con il nodo selezionato');
    const lit = await page.evaluate(([sel, svgSel]) => { const g = document.querySelector(sel); const svg = document.querySelector(svgSel); [...svg.children].forEach(c => { c.style.visibility = c === g || c.contains(g) || g.contains(c) ? '' : 'hidden'; }); const b = g.getBoundingClientRect(); return { n: g.querySelectorAll('line').length, box: { x: b.left, y: b.top, w: b.width, h: b.height } }; }, [o.q('mappaEvidenza'), SVG]);
    let contr = null;
    if (lit.n > 0 && lit.box.w > 4 && lit.box.h > 4) {
      const clip = { x: Math.max(0, lit.box.x), y: Math.max(0, lit.box.y), width: Math.min(lit.box.w, 1500), height: Math.min(lit.box.h, 900) };
      const png = decode(await page.screenshot({ clip })); const Lb = lum(png.data[0], png.data[1], png.data[2]); let best = 1;
      for (let k = 0; k < png.data.length; k += 4) { const c = contrasto(lum(png.data[k], png.data[k + 1], png.data[k + 2]), Lb); if (c > best) best = c; } contr = +best.toFixed(2);
    }
    if (!foc || contr === null) o.riga('V12-foc', cella, 'non_applicabile', { foc, archiEvidenziati: lit.n }, null, 'la selezione non ha prodotto archi evidenziati misurabili');
    else o.riga('V12-foc', cella, contr >= 3 ? 'pass' : 'fail', { foc, archiEvidenziati: lit.n, contrasto_picco: contr, nota: 'archi di base non adiacenti: attenuati di proposito, non giudicati' }, { contrasto_minimo: 3 });
    await ctx.close();
  }
});
