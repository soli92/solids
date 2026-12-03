// Struttura del Resoconto: dal piano del compositore e dai fatti, i blocchi da disegnare.
//
// Modulo senza DOM e senza rete. Non scrive testo proprio: i fatti arrivano per `id` e
// restano com'erano; cornici e collegamenti sono quelli del piano; gli aggregati e le frasi
// di perimetro sono le costanti di `resoconto-regole.js`. Un `id` che non e' un fatto, un
// aggregato noto o la gravita' massima e' un errore, mai un nodo inventato.

import {
  NOTA_INFO, agentiInCorso, descrittoreFatto, etichettaGravita, gravitaMassima,
  conteggiPerLivello,
} from '/vista/resoconto-regole.js';

export const PER_REPARTO = 'per_reparto';
export const PER_GRAVITA = 'per_gravita';
export const ID_GRAVITA_MASSIMA = 'gravita_massima';

// I livelli su cui si filtra: quelli che hanno un gruppo proprio sotto «In testa». Le fonti guaste
// stanno tutte in testa, quindi non hanno un gruppo da isolare.
export const FILTRABILI = ['errore', 'avviso', 'info'];

// La gravita' di un nodo senza livello (un conteggio di agenti) e' `info`: il default.
const sevDi = (gravita) => gravita || 'info';

// Il valore della lettura, verbatim: solo se scalare (un elenco o un oggetto non si
// riassume in un numero, che la resa non ha il diritto di calcolare).
const scalare = (v) => (typeof v === 'number' || typeof v === 'string') && v !== '';

function nodoDiFatto(f) {
  const d = descrittoreFatto(f);
  const negativo = Boolean(f.negativo);
  return {
    id: d.id, testo: d.testo, sev: sevDi(d.gravita),
    // G1: un negativo (conteggio zero) non porta la gravita' del livello che nomina: la
    // parola di gravita' non c'e', il livello resta come testo neutro (`livello`).
    parola: negativo ? '' : d.etichetta,
    negativo, livello: negativo && f.livello ? String(f.livello).toLowerCase() : null,
    valore: scalare(f.valore) ? String(f.valore) : null, unita: f.unita || null,
    fonte: f.fonte === undefined ? null : f.fonte,
    eta: f.eta_s === undefined ? null : f.eta_s,
    avvertenza: d.avvertenza, perimetro: d.perimetro, aggregato: false,
  };
}

// Un aggregato di `resoconto-regole.js`: nessuna fonte propria, quindi niente eta'.
function nodoDiAggregato(d) {
  return {
    id: d.id, testo: d.testo, sev: sevDi(d.gravita),
    parola: etichettaGravita({ gravita: d.gravita }),
    fonte: null, eta: null, avvertenza: d.avvertenza || null, perimetro: d.perimetro || null,
    aggregato: true,
    // il livello di un conteggio per livello: su di lui si puo' filtrare il Resoconto
    filtrabile: FILTRABILI.includes(d.livello) ? d.livello : null,
  };
}

// ── Il canale degli aggiornamenti, dal browser (TSK-1144) ─────────────────
// Il server non vede quando cade l'EventSource del client: lo stato vero e' `statoCanale()` di
// `canale.js`. La caduta diventa un fatto del Resoconto con la sua fonte («canale del browser»)
// e la sua eta' (da quanto il canale non e' connesso), promosso in testa con la stessa regola
// del compositore («ogni fonte non osservabile e la caduta del canale»). La riconnessione
// dell'avvio, prima di ogni messaggio, non e' una caduta: i fatti sono appena letti.
export const ID_CANALE = 'canale:browser';
export const FONTE_CANALE = 'canale del browser (EventSource /api/eventi)';
const VALORE_CANALE = { caduto: 'caduto', riconnessione: 'riconnessione in corso' };
const SCALA_GRAVITA = ['info', 'avviso', 'errore'];

export function canaleDaDichiarare(canale) {
  if (!canale || canale.stato === 'connesso') return false;
  return canale.stato === 'caduto' || canale.ultimoMessaggioMs !== null;
}

// Il payload con il fatto del canale e la sua promozione in testa nei due piani. Puro: non
// modifica `payload`. `avvertenza` e' la frase di `canale.js` per ogni altro fatto.
export function conCanale(payload, canale, avvertenza) {
  if (!payload || !canaleDaDichiarare(canale)) return payload;
  const caduto = canale.stato === 'caduto';
  const fatto = {
    id: ID_CANALE, kind: 'canale', testo: 'Canale degli aggiornamenti',
    valore: VALORE_CANALE[canale.stato], unita: null,
    gravita: caduto ? 'non_osservabile' : 'avviso',
    fonte: FONTE_CANALE, eta_s: canale.da_s, eta_dato_s: null, stato: canale.stato,
    stantio: null, negativo: false,
  };
  const piani = {};
  for (const [nome, p] of Object.entries((payload.piano && payload.piano.piani) || {})) {
    piani[nome] = { ...p, blocchi: (p.blocchi || []).map((b, i) => (i === 0 && b.tipo === 'testa'
      ? { ...b, voci: [...b.voci, { collegamento: null, fatto: ID_CANALE }] } : b)) };
  }
  // `gravita_massima` segue i fatti (TSK-1178): l'avviso della riconnessione la alza, il
  // `non_osservabile` della caduta no (sta fuori dalla scala, come in `gravitaMassima()`).
  const dichiarata = SCALA_GRAVITA.includes(payload.gravita_massima) ? payload.gravita_massima : 'info';
  const gravitaMassima = SCALA_GRAVITA.indexOf(fatto.gravita) > SCALA_GRAVITA.indexOf(dichiarata)
    ? fatto.gravita : payload.gravita_massima;
  return {
    ...payload,
    gravita_massima: gravitaMassima,
    fatti: [...payload.fatti, fatto],
    non_osservabili: caduto ? [...(payload.non_osservabili || []), ID_CANALE] : payload.non_osservabili,
    piano: { ...payload.piano, piani },
    canale: { stato: canale.stato, da_s: canale.da_s, avvertenza, id: ID_CANALE },
  };
}

// I conteggi degli agenti in corso dalla lettura `flusso.in_corso` del pannello `flusso`.
// Lettura assente o non disponibile: `illeggibile`, e il descrittore dice «non osservabile».
export function agentiDalloStato(stato) {
  const pannello = ((stato && stato.panels) || []).find((p) => p.key === 'flusso');
  const lettura = pannello && (pannello.readings || [])
    .find((r) => r.key === 'flusso.in_corso');
  if (!lettura || !lettura.available || !Number.isInteger(lettura.value)) {
    return { agenti: null, illeggibile: true };
  }
  return { agenti: lettura.value, illeggibile: false };
}

function cercaNodo(id, payload, perId, aggregatiG1) {
  if (id === ID_GRAVITA_MASSIMA) return nodoDiAggregato(gravitaMassima(payload));
  if (perId.has(id)) return nodoDiFatto(perId.get(id));
  if (aggregatiG1.has(id)) return aggregatiG1.get(id);
  throw new Error(`il piano nomina «${id}», che non e' un fatto ne' un aggregato`);
}

// `opzioni`: { raggruppamento, agenti, illeggibile, filtro }. Il filtro (un livello di FILTRABILI)
// vale solo per gravita': toglie i gruppi degli altri livelli, mai la testa. Restituisce
// { raggruppamento, filtro, blocchi: [{ tipo, cornice, elenco, chiuso, reparto, livello,
//   voci: [{ collegamento, nodo }] }], notaInfo }.
export function costruisciStruttura(payload, opzioni) {
  const piano = payload && payload.piano;
  if (!piano || !piano.piani) throw new Error('il piano del compositore manca dalla risposta');
  const raggruppamento = (opzioni && opzioni.raggruppamento) || piano.raggruppamento;
  const blocchiPiano = piano.piani[raggruppamento] && piano.piani[raggruppamento].blocchi;
  if (!blocchiPiano || !blocchiPiano.length) {
    throw new Error(`il piano non ha il raggruppamento «${raggruppamento}»`);
  }
  const ctx = { agenti: opzioni && opzioni.agenti, illeggibile: Boolean(opzioni && opzioni.illeggibile) };
  const perId = new Map((payload.fatti || []).map((f) => [f.id, f]));
  const g1 = [...conteggiPerLivello(payload, ctx), agentiInCorso(payload, ctx.agenti, ctx)]
    .map(nodoDiAggregato);
  // il filtro per livello esiste solo per gravita': per reparto i conteggi non hanno il pulsante
  if (raggruppamento !== PER_GRAVITA) g1.forEach((n) => { n.filtrabile = null; });
  const aggregatiG1 = new Map(g1.map((n) => [n.id, n]));

  // un filtro il cui conteggio non c'e' piu' (il livello e' sparito dai fatti) non si applica
  const filtro = raggruppamento === PER_GRAVITA && g1.some((n) => n.filtrabile === (opzioni && opzioni.filtro))
    ? opzioni.filtro : null;
  const blocchi = [];
  let conAggregati = false;
  for (const b of blocchiPiano) {
    if (filtro && b.livello && b.livello !== filtro) continue;
    if (b.tipo === 'aggregati') {
      // il piano nomina gli aggregati della fonte; la resa mostra quelli di G1 al loro posto
      conAggregati = true;
      blocchi.push({ ...base(b), voci: g1.map((nodo) => ({ collegamento: null, nodo })) });
      continue;
    }
    blocchi.push({
      ...base(b),
      voci: (b.voci || []).map((v) => ({
        collegamento: v.collegamento || null,
        nodo: cercaNodo(v.fatto, payload, perId, aggregatiG1),
      })),
    });
  }
  if (!conAggregati) {
    // Nessun aggregato nella fonte (per esempio fonte guasta): G1 e G6 si dicono lo stesso,
    // subito dopo la testa e senza cornice propria.
    blocchi.splice(1, 0, {
      tipo: 'aggregati', cornice: null, elenco: null, chiuso: false, reparto: null, livello: null,
      voci: g1.map((nodo) => ({ collegamento: null, nodo })),
    });
  }
  // L'avvertenza di un conteggio sta una volta per testo, sul primo aggregato che la porta (in ordine di
  // lettura): ripeterla su ogni conteggio e' il rumore che si e' tolto per il canale.
  const dette = new Set();
  for (const b of blocchi) {
    for (const voce of b.voci) {
      const n = voce.nodo;
      if (!n.aggregato || !n.avvertenza) continue;
      if (dette.has(n.avvertenza)) voce.nodo = { ...n, avvertenza: null };
      else dette.add(n.avvertenza);
    }
  }
  return { raggruppamento, filtro, blocchi, notaInfo: NOTA_INFO };
}

function base(b) {
  return {
    tipo: b.tipo, cornice: b.cornice || null, elenco: b.elenco || null,
    chiuso: Boolean(b.chiuso), reparto: b.reparto || null, livello: b.livello || null,
  };
}

// Firma della struttura senza le eta': due letture con gli stessi fatti e solo l'eta' diversa
// non rifanno il DOM (si perderebbero i blocchi aperti e il fuoco).
export function firmaDellaStruttura(struttura) {
  return JSON.stringify(struttura, (chiave, valore) => (chiave === 'eta' ? undefined : valore));
}
