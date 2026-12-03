// Le letture dei costi di `/api/state` ridotte alla forma che il settore Costi disegna.
//
// Funzione pura: nessun DOM, nessuna richiesta. Una fonte che non si legge porta la sua ragione
// (`guasto` o `spenta`) e nessun numero: da qui non esce mai uno zero al posto di «non so».

const SOGLIA_DATO_DATATO_S = 90;

function pannello(pannelli, chiave) {
  return pannelli.find((p) => p.key === chiave) || null;
}

function ragioneDi(p, quando) {
  if (!p) return 'la fonte non è nella lettura della plancia';
  const lettura = (p.readings || []).find((l) => !l.available);
  return (lettura && lettura.reason) || quando;
}

export function costiDaPannelli(pannelli) {
  const ca = pannello(pannelli, 'cost_alert');
  const tk = pannello(pannelli, 'tokens');
  const lc = (ca && ca.readings) || [];
  const lt = (tk && tk.readings) || [];

  const spentaCa = lc.find((l) => !l.available && l.detail && l.detail.stato === 'spenta');
  // L'attribuzione ha fonte ed eta' proprie: una lettura riuscita di sola attribuzione non rende
  // «osservabili» le soglie, che possono essere spente o guaste.
  const caLeggibile = lc.some((l) => l.available && l.key !== 'cost_alert.attribuzione');
  const soglie = {
    spenta: spentaCa ? spentaCa.reason : null,
    guasto: !caLeggibile && !spentaCa ? ragioneDi(ca, 'lettura non riuscita') : null,
    periodi: {},
    pendenti: null,
  };
  if (caLeggibile) {
    for (const l of lc) {
      const m = /^cost_alert\.(session|daily|weekly)$/.exec(l.key);
      if (m && l.available) soglie.periodi[m[1]] = l;
      if (l.key === 'cost_alert.pending' && l.available) soglie.pendenti = Number(l.value) || 0;
    }
  }

  const valori = {};
  const tokenLeggibile = !!tk && tk.observable === true;
  if (tokenLeggibile) {
    for (const l of lt) {
      const m = /^tokens\.(.+)$/.exec(l.key);
      if (m && l.available) valori[m[1]] = l.value;
    }
  }
  const token = { guasto: tokenLeggibile ? null : ragioneDi(tk, 'lettura non riuscita'), valori };

  const note = caLeggibile
    ? lc.filter((l) => /^cost_alert\.nota_/.test(l.key) && l.available).map((l) => String(l.value))
    : [];
  const aff = caLeggibile ? lc.find((l) => l.key === 'cost_alert.affidabilita' && l.available) : null;
  const det = caLeggibile ? lc.find((l) => l.key === 'cost_alert.dettaglio') : null;
  let dettaglio = null;
  if (det) {
    dettaglio = det.available
      ? { guasto: null, modelli: (det.detail.modelli || []), sessioni: (det.detail.sessioni || []),
          stimati: (det.detail.stimati || []) }
      : { guasto: det.reason || 'ragione non dichiarata', modelli: [], sessioni: [], stimati: [] };
  }

  const att = lc.find((l) => l.key === 'cost_alert.attribuzione');
  let attribuzione = null;
  if (att) {
    attribuzione = att.available
      ? { guasto: null, ...att.detail, fonte: att.source, etaDato: att.data_age_seconds, etaLettura: att.age_seconds }
      : { guasto: att.reason || 'ragione non dichiarata', fonte: att.source };
  }

  const eta = (p) => {
    if (!p || !p.observable) return null;
    const v = (p.readings || []).filter((l) => l.available && l.key !== 'cost_alert.attribuzione').map((l) => l.age_seconds);
    return v.length ? Math.min(...v) : null;
  };
  const etaSoglie = eta(ca);
  const etaToken = eta(tk);
  return {
    soglie, token, note, dettaglio, attribuzione,
    affidabilita: aff ? { valore: String(aff.value), motivo: (aff.detail && aff.detail.motivo) || '' } : null,
    eta: { soglie: etaSoglie, token: etaToken },
    datato: [etaSoglie, etaToken].some((e) => e !== null && e > SOGLIA_DATO_DATATO_S),
    nessunaFonte: !!(soglie.spenta || soglie.guasto) && !!token.guasto,
  };
}
