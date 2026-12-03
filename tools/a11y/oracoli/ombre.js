/* Misura dell'ombra ai bordi dei pannelli scorrevoli (V4): per ogni pannello due screenshot del bordo, con e senza
   `background-image`, e differenza di pixel. Soglia 12 sul massimo scarto di canale. Usato da v4.js e v4b.js. */
const decode = require('./png.js');
const SOGLIA = 12, SCORRIMENTO_MINIMO = 16;
async function strip(page, sel, edge, hideGrad) {
  const h = await page.evaluate(([s, e, hg]) => { const p = document.querySelector(s); p.style.setProperty('background-image', hg ? 'none' : '', hg ? 'important' : ''); const r = p.getBoundingClientRect();
    return { x: r.left + 10, w: r.width - 40, y: e === 'b' ? r.bottom - 15 : r.top + 2, h: 13 }; }, [sel, edge, hideGrad]);
  await fotogrammi(page);
  return decode(await page.screenshot({ clip: { x: Math.max(0, h.x), y: Math.max(0, h.y), width: Math.max(1, h.w), height: h.h }, animations: 'disabled', caret: 'hide' }));
}
// TSK-1175: due fotogrammi dopo ogni cambio di stile o di scorrimento, non un tempo fisso (60 ms sotto carico
// non bastavano a garantire che il fotogramma letto fosse quello dopo il cambio).
const fotogrammi = page => page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
// scorre e aspetta che scrollTop sia arrivato (e resti) al valore chiesto
async function scorri(page, sel, v) {
  await page.evaluate(([s, v]) => { const e = document.querySelector(s); e.style.removeProperty('background-image'); e.scrollTop = v; }, [sel, v]);
  await page.waitForFunction(([s, v]) => { const e = document.querySelector(s); const fine = e.scrollHeight - e.clientHeight; return Math.abs(e.scrollTop - Math.min(v, fine)) <= 1; }, [sel, v], { timeout: 5000 }).catch(() => {});
  await fotogrammi(page);
}
// Una misura del bordo = scarto fra la striscia con e senza sfondi. Ripetuta finche' due misure consecutive danno lo
// stesso verdetto rispetto alla soglia (max 3): una pagina che cambia fra le due strisce non decide l'esito da sola.
async function misuraBordo(page, sel, edge, ripetute) {
  let prima = diff(await strip(page, sel, edge, false), await strip(page, sel, edge, true));
  for (let i = 0; i < 3; i++) {
    const poi = diff(await strip(page, sel, edge, false), await strip(page, sel, edge, true));
    if ((poi.max > SOGLIA) === (prima.max > SOGLIA)) return poi;
    ripetute.n++; prima = poi;
  }
  return prima;
}
function diff(a, b) { let n = 0, mx = 0; for (let i = 0; i < a.data.length; i += 4) { const d = Math.max(Math.abs(a.data[i] - b.data[i]), Math.abs(a.data[i + 1] - b.data[i + 1]), Math.abs(a.data[i + 2] - b.data[i + 2])); if (d > SOGLIA) n++; if (d > mx) mx = d; } return { px: n, max: mx }; }
async function misuraPannelli(page, selPannelli) {
  const panes = await page.evaluate(sel => [...document.querySelectorAll(sel)].filter(p => p.offsetParent).map(p => ({ n: p.dataset.p, sc: p.scrollHeight > p.clientHeight + 1, max: p.scrollHeight - p.clientHeight })), selPannelli);
  const r = {};
  for (const p of panes) {
    const sel = '[data-p="' + p.n + '"]', ripetute = { n: 0 };
    await scorri(page, sel, 0);
    const bottom0 = await misuraBordo(page, sel, 'b', ripetute);
    const top0 = await misuraBordo(page, sel, 't', ripetute);
    let topMid = null, bottomEnd = null;
    if (p.sc) {
      await scorri(page, sel, Math.min(120, p.max / 2));
      topMid = await misuraBordo(page, sel, 't', ripetute);
      await scorri(page, sel, 1e6);
      bottomEnd = await misuraBordo(page, sel, 'b', ripetute);
    }
    await page.evaluate(s => document.querySelector(s).style.removeProperty('background-image'), sel);
    r[p.n] = { scorre: p.sc, scorrimento_px: p.max, basso_inizio: bottom0.max, alto_inizio: top0.max, alto_dopo_scroll: topMid && topMid.max, basso_fine: bottomEnd && bottomEnd.max, misure_ripetute: ripetute.n };
  }
  return r;
}
// verdetto per cella: i pannelli scorrevoli (>= SCORRIMENTO_MINIMO px) hanno ombra in basso a inizio corsa e in alto
// dopo lo scorrimento, e nessuna ombra in basso a fine corsa; i pannelli non scorrevoli non hanno ombre.
// I pannelli che scorrono meno di SCORRIMENTO_MINIMO px non sono giudicati (escluso, dichiarato).
function verdetto(r) {
  const sc = [], esclusi = [], senza = [], ombraFalsa = [];
  for (const [n, v] of Object.entries(r)) {
    if (v.scorre && v.scorrimento_px < SCORRIMENTO_MINIMO) { esclusi.push(n + ':' + v.scorrimento_px + 'px'); continue; }
    if (v.scorre) { if (!(v.basso_inizio > SOGLIA && v.alto_dopo_scroll > SOGLIA && v.basso_fine <= SOGLIA)) senza.push(n); sc.push(n); }
    else if (v.basso_inizio > SOGLIA || v.alto_inizio > SOGLIA) ombraFalsa.push(n);
  }
  return { ok: senza.length === 0 && ombraFalsa.length === 0 && Object.keys(r).length > 0, scorrevoli: sc, senza_ombra: senza, ombra_su_non_scorrevoli: ombraFalsa, esclusi };
}
module.exports = { misuraPannelli, verdetto, SOGLIA, SCORRIMENTO_MINIMO };
