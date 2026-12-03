// Regole pure del Resoconto: gravita' non appiattita, stantio, negativi con perimetro,
// frase di perimetro degli agenti in corso, livello info come default dichiarato.
//
// Modulo senza DOM, senza rete e senza orologio: riceve il payload di `GET /api/fatti`
// (e, dove serve, i conteggi degli agenti) e restituisce descrittori, cioe' oggetti e
// stringhe. La resa li trasforma in markup. Nessuna regola ricalcola la gravita' di un
// fatto: la rispetta, anche quando e' la lettura a dichiararla.

// ---- frasi fisse -----------------------------------------------------------------------

export const FRASE_INFO_DEFAULT =
  'Un fatto senza etichetta di gravità è di livello info: è il livello di partenza.';
// Cosa conta «Informazioni: N» (come Errori e Avvisi): il valore dichiarato dalle fonti, uno per ogni altro fatto.
export const FRASE_INFO_CONTEGGIO =
  'Il numero «Informazioni» somma i valori che le fonti dichiarano e conta uno per ogni altro fatto: ' +
  'non è il numero delle righe.';
export const NOTA_INFO = `${FRASE_INFO_DEFAULT} ${FRASE_INFO_CONTEGGIO}`;
export const PERIMETRO_AGENTI =
  'lanci meno terminati, letti dal registro degli eventi di questa factory ' +
  '(non vede altre sessioni né i loro gate)';
export const PERIMETRO_NEGATIVO_PREFISSO = 'perimetro: ';
export const PERIMETRO_NEGATIVO_SUFFISSO = ' non vede altre sessioni né i loro gate';
export const CONTEGGIO_PARZIALE = 'conteggio parziale';
export const NON_OSSERVABILI = 'Segnalazioni: non osservabili finché la fonte non è leggibile';
export const REPARTO_NON_OSSERVABILE = 'in corso: non osservabile';
export const AGENTI_NON_OSSERVABILI = 'Agenti in corso: non osservabile';
export const NESSUNA_SEGNALAZIONE = 'Segnalazioni (avviso, errore, fonte guasta): nessuna';
export const ETICHETTA_AGGREGATO_MASSIMO = 'Gravità massima tra i fatti letti';
export const ETICHETTE_LIVELLO = Object.freeze({
  avviso: 'Avvisi',
  errore: 'Errori',
  non_osservabile: 'Fonti guaste',
  info: 'Informazioni',
});
export const PAROLA_DI_GRAVITA = Object.freeze({
  info: '',
  avviso: 'avviso',
  errore: 'errore',
  non_osservabile: 'fonte guasta',
});
const SCALA = ['info', 'avviso', 'errore'];
const ORDINE = [...SCALA, 'non_osservabile'];

// ---- pezzi comuni ----------------------------------------------------------------------

const rango = (g) => ORDINE.indexOf(g);
const fatti = (payload) => (payload && payload.fatti) || [];

// La frase di perimetro che accompagna un negativo (nessuna segnalazione, eventi 0...).
export function perimetroDelNegativo(fatto) {
  const p = (fatto && fatto.perimetro) || {};
  const fonte = p.fonte ? `letto da ${p.fonte},` : 'letto dalla fonte dichiarata,';
  return `${PERIMETRO_NEGATIVO_PREFISSO}${fonte}${PERIMETRO_NEGATIVO_SUFFISSO}`;
}

// Etichetta di gravita' di un fatto: vuota per `info` (0 etichette «info»).
export function etichettaGravita(fatto) {
  return PAROLA_DI_GRAVITA[fatto && fatto.gravita] || '';
}

// `info` sta in un blocco chiuso quando si raggruppa per gravita'.
export function inBloccoChiuso(fatto) {
  return Boolean(fatto) && fatto.gravita === 'info';
}

// La fonte dei conteggi degli agenti non e' leggibile: lo decide la resa, che sa quale
// fonte li alimenta. Il payload non lo dice, quindi non si deduce da un fatto qualunque.
export function fonteIlleggibile(payload, ctx) {
  return Boolean(ctx && ctx.illeggibile === true);
}

// Id dei fatti la cui fonte non e' osservabile: fuori scala, mai un livello.
export function nonOsservabili(payload) {
  return fatti(payload).filter((f) => f.gravita === 'non_osservabile').map((f) => f.id);
}

// Avvertenza di un conteggio che dipende da fonti stantie: quella del fatto piu' vecchio,
// verbatim, piu' «conteggio parziale». Nessun fatto stantio: nessuna avvertenza (null).
export function avvertenzaDelConteggio(payload) {
  const stantii = fatti(payload).filter((f) => f.stantio);
  if (!stantii.length) return null;
  const peggiore = stantii.reduce((a, b) => (b.stantio.minuti > a.stantio.minuti ? b : a));
  return `${peggiore.stantio.avvertenza} · ${CONTEGGIO_PARZIALE}`;
}

function conteggio(payload, ctx, descr) {
  // un conteggio e' sempre un descrittore con: testo, avvertenza (o null), perimetro se negativo
  const d = { aggregato: true, avvertenza: avvertenzaDelConteggio(payload), ...descr };
  if (d.negativo && !d.perimetro) d.perimetro = PERIMETRO_AGENTI;
  return d;
}

function nonOsservabile(id, testo, ids) {
  return { id, aggregato: true, stato: 'non_osservabile', gravita: 'non_osservabile',
           conteggio: null, testo, avvertenza: null, negativo: false, perimetro: null,
           fonti_guaste: ids };
}

// ---- G1: segnalazioni per livello, gravita' massima ------------------------------------

// Un descrittore per livello (Avvisi, Errori, Fonti guaste), mai un totale. Un negativo
// (conteggio zero) non conta nel livello. Una fonte non osservabile non annulla i conteggi
// letti dalle altre: li rende parziali e ne porta gli id. Nessun fatto letto: un solo
// descrittore «non osservabili».
export function segnalazioniPerLivello(payload, ctx) {
  const tutti = fatti(payload);
  const guaste = nonOsservabili(payload);
  if (!tutti.some((f) => f.stato === 'letto')) {
    return [nonOsservabile('g-seg', NON_OSSERVABILI, guaste)];
  }
  const stantio = avvertenzaDelConteggio(payload);
  const parziale = guaste.length
    ? `${CONTEGGIO_PARZIALE}: fonti non osservabili ${guaste.join(', ')}` : null;
  const avvertenza = [stantio, parziale].filter(Boolean).join(' · ') || null;
  const out = [];
  for (const livello of ['avviso', 'errore']) {
    const letti = tutti.filter((f) => f.gravita === livello && !f.negativo);
    if (!letti.length) continue;
    const ids = letti.map((f) => f.id);
    // un fatto della qualita' porta il numero di anomalie del suo livello; ogni altro vale 1
    const n = letti.reduce((t, f) => t + (f.livello && Number.isInteger(f.valore) ? f.valore : 1), 0);
    out.push({
      id: `g-seg-${livello}`, aggregato: true, livello, gravita: livello,
      conteggio: n, ids, testo: `${ETICHETTE_LIVELLO[livello]}: ${n}`,
      avvertenza, parziale: Boolean(avvertenza), fonti_non_osservabili: guaste,
      negativo: false, perimetro: null,
    });
  }
  if (guaste.length) {
    out.push({
      id: 'g-seg-non_osservabile', aggregato: true, livello: 'non_osservabile',
      gravita: 'non_osservabile', conteggio: guaste.length, ids: guaste,
      testo: `${ETICHETTE_LIVELLO.non_osservabile}: ${guaste.length}`,
      avvertenza: stantio, parziale: false, fonti_non_osservabili: guaste,
      negativo: false, perimetro: null,
    });
  }
  if (!out.length) {
    out.push({
      id: 'g-seg-0', aggregato: true, livello: '*', gravita: null, conteggio: 0, ids: [],
      testo: NESSUNA_SEGNALAZIONE, avvertenza, parziale: Boolean(avvertenza),
      fonti_non_osservabili: guaste, negativo: true,
      perimetro: perimetroDelNegativo(tutti.find((f) => f.negativo)),
    });
  }
  return out;
}

// «Informazioni: N»: i fatti letti di livello `info`, contati come gli altri livelli (un negativo non
// conta). Non e' una segnalazione, quindi sta fuori da `segnalazioniPerLivello`: il «nessuna
// segnalazione» resta vero anche con delle informazioni. Nessuna informazione: nessun descrittore.
export function informazioni(payload) {
  const info = fatti(payload).filter((f) => f.gravita === 'info' && !f.negativo);
  if (!info.length) return null;
  const n = info.reduce((t, f) => t + (f.livello && Number.isInteger(f.valore) ? f.valore : 1), 0);
  return {
    id: 'g-seg-info', aggregato: true, livello: 'info', gravita: 'info',
    conteggio: n, ids: info.map((f) => f.id), testo: `${ETICHETTE_LIVELLO.info}: ${n}`,
    avvertenza: avvertenzaDelConteggio(payload), parziale: false,
    fonti_non_osservabili: nonOsservabili(payload), negativo: false, perimetro: null,
  };
}

// I conteggi per livello come li disegna la resa: le segnalazioni e le informazioni.
export function conteggiPerLivello(payload, ctx) {
  const info = informazioni(payload);
  return [...segnalazioniPerLivello(payload, ctx), ...(info ? [info] : [])];
}

// `g-max`: il livello massimo sulla scala info/avviso/errore tra i fatti letti non negativi,
// quello dichiarato dai fatti (coerente con `payload.gravita_massima`). Le fonti non
// osservabili stanno a parte, mai al posto del livello. A `info` porta il perimetro.
export function gravitaMassima(payload) {
  const letti = fatti(payload).filter((f) => !f.negativo && SCALA.includes(f.gravita));
  const g = letti.reduce((m, f) => (SCALA.indexOf(f.gravita) > SCALA.indexOf(m) ? f.gravita : m),
                         'info');
  const info = g === 'info';
  return {
    id: 'g-max', aggregato: true, gravita: g,
    testo: `${ETICHETTA_AGGREGATO_MASSIMO}: ${g}`,
    ids: letti.filter((f) => f.gravita === g).map((f) => f.id),
    non_osservabili: nonOsservabili(payload),
    avvertenza: avvertenzaDelConteggio(payload),
    negativo: info,
    perimetro: info ? perimetroDelNegativo(fatti(payload).find((f) => f.negativo)) : null,
  };
}

// ---- G4/G5/G6: agenti in corso e reparti -----------------------------------------------

// `n`: numero di agenti in corso (lanci meno terminati), dato da chi lo conosce. Fonte
// illeggibile: «non osservabile», mai 0. Porta sempre la frase di perimetro.
export function agentiInCorso(payload, n, ctx) {
  if (fonteIlleggibile(payload, ctx) || n === null || n === undefined) {
    return { ...nonOsservabile('g-run', AGENTI_NON_OSSERVABILI, []), perimetro: PERIMETRO_AGENTI };
  }
  return conteggio(payload, ctx, {
    id: 'g-run', conteggio: n, testo: `Agenti in corso: ${n}`, gravita: null,
    negativo: n === 0, perimetro: PERIMETRO_AGENTI,
  });
}

// `reparto`: {id, nome, n}. Fonte illeggibile: «in corso: non osservabile», mai 0.
export function repartoInCorso(payload, reparto, ctx) {
  const id = `d-${reparto.id}`;
  if (fonteIlleggibile(payload, ctx) || reparto.n === null || reparto.n === undefined) {
    return nonOsservabile(id, `${reparto.nome}: ${REPARTO_NON_OSSERVABILE}`, []);
  }
  return conteggio(payload, ctx, {
    id, conteggio: reparto.n, testo: `Agenti in corso in ${reparto.nome}: ${reparto.n}`,
    gravita: null, negativo: reparto.n === 0, perimetro: reparto.n === 0 ? PERIMETRO_AGENTI : null,
  });
}

// «Reparti senza agenti in corso»: un negativo, col perimetro. Illeggibile: nessun elenco.
export function repartiSenzaAgenti(payload, reparti, ctx) {
  if (fonteIlleggibile(payload, ctx)) {
    return nonOsservabile('g-zero', `Reparti senza agenti in corso: ${REPARTO_NON_OSSERVABILE}`, []);
  }
  const zero = reparti.filter((r) => r.n === 0);
  if (!zero.length) return null;
  return conteggio(payload, ctx, {
    id: 'g-zero', conteggio: zero.length, ids: zero.map((r) => r.id), gravita: null,
    testo: `Reparti senza agenti in corso: ${zero.map((r) => r.nome).join(', ')}`,
    negativo: true, perimetro: PERIMETRO_AGENTI,
  });
}

// ---- singolo fatto, per gravita' (G7) --------------------------------------------------

export function descrittoreFatto(f) {
  return {
    id: f.id, testo: f.testo, gravita: f.gravita, etichetta: etichettaGravita(f),
    avvertenza: f.stantio ? f.stantio.avvertenza : null,
    negativo: Boolean(f.negativo), perimetro: f.negativo ? perimetroDelNegativo(f) : null,
    nonOsservabile: f.gravita === 'non_osservabile', valore: f.valore === undefined ? null : f.valore,
  };
}

// Raggruppamento «per gravita'»: i livelli sopra info in chiaro (dal piu' alto), i fatti
// info in un blocco chiuso. Un negativo non e' nel livello che nomina.
export function perGravita(payload) {
  const livelli = [];
  for (const g of ['non_osservabile', 'errore', 'avviso']) {
    const l = fatti(payload).filter((f) => f.gravita === g && !f.negativo).map(descrittoreFatto);
    if (l.length) livelli.push({ gravita: g, etichetta: PAROLA_DI_GRAVITA[g], fatti: l });
  }
  const info = fatti(payload).filter((f) => inBloccoChiuso(f) || (f.negativo && f.gravita === 'info'));
  return { livelli, info: { aperto: false, nota: FRASE_INFO_DEFAULT, fatti: info.map(descrittoreFatto) } };
}

// Tutto il Resoconto in descrittori, nell'ordine in cui la resa li usa.
// `ctx.agenti`: numero di agenti in corso; `ctx.reparti`: [{id, nome, n}].
export function descrittoriDelResoconto(payload, ctx) {
  const c = ctx || {};
  const reparti = c.reparti || [];
  const out = [gravitaMassima(payload), ...conteggiPerLivello(payload, c),
               agentiInCorso(payload, c.agenti, c)];
  const zero = repartiSenzaAgenti(payload, reparti, c);
  if (zero) out.push(zero);
  reparti.forEach((r) => out.push(repartoInCorso(payload, r, c)));
  fatti(payload).forEach((f) => out.push(descrittoreFatto(f)));
  return out;
}
