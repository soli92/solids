// Le fonti: una sola classificazione dello stato (`statoFonte`), usata da riga di testata,
// sezione Fonti e annuncio, cosi' i tre contano allo stesso modo; poi la resa dei valori, che
// usa anche il settore Stato dei dati («Valori letti», TSK-1250).
//
// Dal 2026-11-27 (TSK-1250, DECISIONI.md D2 e I1) la sezione Fonti della Panoramica non ha piu' i
// 14 riquadri apribili: dice la frase di conteggio, nomina le fonti da guardare e rimanda al
// settore Stato dei dati, unica sede dello stato per fonte. La sua POSIZIONE (in fondo al pannello
// flessibile) e' di TSK-1247.

import { S } from '/vista/stato.js';
import { $, elemento, eta } from '/vista/util.js';
import { annuncia, ritiraInAttesa } from '/vista/annunci.js';

// Ripiego per un pannello che non dichiara `in_lettura` (forma vecchia): la ragione del server.
const IN_LETTURA = /lettura in corso/;
// Oltre questi secondi una lettura in volo e' un guasto: e' `LIMITE_IN_LETTURA_S` di
// `visual/stato_dati.py` (TSK-1250 D4), qui ripetuto perche' `/api/state` porta la durata e non
// il verdetto. Un test confronta i due valori.
export const LIMITE_IN_LETTURA_S = 60;

export function statoFonte(pannello) {
  if (!pannello.observable) {
    // spenta per configurazione (il server lo dichiara nel pannello): una scelta, non un guasto
    if (pannello.spento === true) return 'spenta';
    if (pannello.in_lettura === true) {
      const da = pannello.in_lettura_da_s;
      return da !== null && da !== undefined && da > LIMITE_IN_LETTURA_S ? 'assente' : 'in-lettura';
    }
    const attesa = pannello.in_lettura === undefined && pannello.readings.length > 0 &&
      pannello.readings.every((r) => !r.available && IN_LETTURA.test(r.reason || ''));
    return attesa ? 'in-lettura' : 'assente';
  }
  return pannello.readings.some((r) => r.stale) ? 'stantio' : 'ok';
}

// Canale caduto: l'avvertenza di stantio (`data-stantio-canale`, scritta da canale.js su ogni
// elemento di FATTI) sta UNA volta sola sulla frase delle fonti, `#riquadri-frase`, che e' tra i
// FATTI, e `css/canale.css` la mostra sopra la frase. Prima stava su ciascuno dei 14 riquadri.

export function fraseFonti(pannelli) {
  const stati = pannelli.map(statoFonte);
  const conta = (nome) => stati.filter((x) => x === nome).length;
  const assenti = conta('assente');
  const inLettura = conta('in-lettura');
  const stantie = conta('stantio');
  const spente = conta('spenta');
  const parti = [`${pannelli.length - assenti - inLettura - spente} osservabili su ${pannelli.length}`];
  if (assenti) parti.push(`${assenti} non osservabili`);
  if (spente) parti.push(`${spente} ${spente === 1 ? 'spenta' : 'spente'}`);
  if (inLettura) parti.push(`${inLettura} in lettura`);
  if (stantie) parti.push(`${stantie} con dati stantii`);
  return `Fonti: ${parti.join(', ')}.`;
}

// ── Fonti ──────────────────────────────────────────────────────────────

// Resa testuale di un valore qualunque per una cella o un `dd` (TSK-1263). `String()` su un
// oggetto dava «[object Object]»: una lettura con valori annidati (le letture di dettaglio dei
// reparti) mostrava quella stringa al posto dei suoi dati. Scalari come sono; un elenco di
// scalari unito da virgole; un elenco di oggetti o un oggetto si riassumono senza scendere
// oltre un livello, cosi' il riquadro resta leggibile e il dato completo resta al suo pannello.
export function testoDelValore(v) {
  if (v === null || v === undefined) return '—';
  if (Array.isArray(v)) {
    if (!v.length) return 'nessuna voce';
    if (v.every((x) => x === null || typeof x !== 'object')) return v.map(testoDelValore).join(', ');
    return v.length === 1 ? '1 voce' : `${v.length} voci`;
  }
  if (typeof v === 'object') {
    const coppie = Object.entries(v).filter(([, x]) => x === null || typeof x !== 'object');
    if (!coppie.length) return Object.keys(v).length ? `${Object.keys(v).length} campi` : '—';
    return coppie.map(([k, x]) => `${k}: ${testoDelValore(x)}`).join(' · ');
  }
  // Virgola decimale, come nel resto della plancia; gli interi restano come sono (anni, id, conteggi).
  if (typeof v === 'number' && Number.isFinite(v) && !Number.isInteger(v)) return String(v).replace('.', ',');
  return String(v);
}

// Un oggetto annidato in un `dd` diventa a sua volta un elenco di coppie, un livello solo.
function ddDelValore(v) {
  const dd = document.createElement('dd');
  if (v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length) {
    const dl = elemento('dl', null, 'coppie');
    for (const [k, x] of Object.entries(v)) {
      const riga = document.createElement('div');
      riga.append(elemento('dt', k), elemento('dd', testoDelValore(x)));
      dl.append(riga);
    }
    dd.append(dl);
  } else {
    dd.textContent = testoDelValore(v);
  }
  return dd;
}

// Etichette di colonna delle tabelle dei sub-agenti e dei flussi (finding 4', assunzione A3): le
// chiavi tecniche diventano parole. Una chiave che manca qui resta com'e'.
const COLONNE = { task_id: 'Attività', agente: 'Agente', sessione: 'Sessione', stato: 'Stato',
                  inizio_ts: 'Inizio', fine_ts: 'Fine', secondi: 'Durata (s)',
                  silenzio_secondi: 'Senza notizie da (s)', letture: 'Pagine lette' };

// Un istante ISO in una tabella (inizio e fine dei sub-agenti) si legge come eta' («17 min fa»), non
// come «2026-11-27T17:58:22.8Z» (finding 4') e non come un orologio, che costringe a sapere che ora e'
// (TSK-968). Il valore intero resta nel `title` della cella.
const ISTANTE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/;
function cellaDelValore(v) {
  const td = elemento('td', testoDelValore(v));
  if (typeof v === 'string' && ISTANTE.test(v)) {
    const d = new Date(v);
    if (!Number.isNaN(d.getTime())) {
      td.textContent = eta(Math.max(0, (Date.now() - d.getTime()) / 1000));
      td.title = v;
    }
  }
  return td;
}

export function renderValore(lettura) {
  const valore = lettura.value;

  if (Array.isArray(valore) && valore.length && typeof valore[0] === 'object') {
    const frammento = document.createDocumentFragment();
    // Il singolare lo dichiara il server, come il «vuoto»: dedurlo da `unit` al plurale
    // produceva «1 avvisi».
    const unita = valore.length === 1 && lettura.detail && lettura.detail.singolare
      ? lettura.detail.singolare : (lettura.unit || 'voci');
    frammento.append(elemento('p', `${valore.length} ${unita}`, 'valore'));
    const tabella = document.createElement('table');
    const colonne = Object.keys(valore[0]);
    const testa = document.createElement('thead');
    const riga = document.createElement('tr');
    colonne.forEach((c) => riga.append(elemento('th', COLONNE[c] || c)));
    testa.append(riga);
    tabella.append(testa);
    const corpo = document.createElement('tbody');
    // Il taglio a 8 righe e' il default; una misura che va letta per intero lo dichiara
    // (`detail.righe: null`). Deciderlo qui nasconderebbe in silenzio meta' di un report.
    const limite = lettura.detail && 'righe' in lettura.detail ? lettura.detail.righe : 8;
    valore.slice(0, limite ?? valore.length).forEach((voce) => {
      const tr = document.createElement('tr');
      colonne.forEach((c) => tr.append(cellaDelValore(voce[c])));
      corpo.append(tr);
    });
    tabella.append(corpo);
    const scorrevole = elemento('div', null,
      valore.length > 8 && limite === null ? 'scorrevole lunga' : 'scorrevole');
    // Punto di Tab, ruolo e nome li assegna `aggiornaScorrevoli` SOLO se la regione scorre
    // davvero (2.1.1): una regione che mostra tutto non e' un punto di sosta ne' un
    // landmark.
    scorrevole.dataset.etichetta = lettura.label;
    scorrevole.append(tabella);
    frammento.append(scorrevole);
    return frammento;
  }

  if (valore && typeof valore === 'object' && !Array.isArray(valore)) {
    const dl = elemento('dl', null, 'coppie');
    for (const [k, v] of Object.entries(valore)) {
      const riga = document.createElement('div');
      riga.append(elemento('dt', k), ddDelValore(v));
      dl.append(riga);
    }
    return dl;
  }

  if (Array.isArray(valore)) {
    // Il testo del «vuoto» arriva dal server con l'accordo giusto. Comporlo qui da
    // `unit` al plurale produceva «nessuna sessioni».
    return elemento('p', valore.length ? testoDelValore(valore)
                                       : (lettura.vuoto || 'nessun elemento'), 'valore');
  }
  // Un collegamento lo dichiara il server (`detail.href`), mai il frontend: chi produce
  // la misura sa dove sta la sua vista completa.
  if (lettura.detail && lettura.detail.href) {
    const p = elemento('p', null, 'valore');
    const a = elemento('a', valore);
    a.href = lettura.detail.href;
    a.target = '_blank';
    a.rel = 'noopener';
    a.append(elemento('span', ' (si apre in una nuova scheda)', 'solo-lettori'));
    p.append(a);
    return p;
  }
  if (valore === null || valore === undefined) return elemento('p', '—', 'valore');
  if (typeof valore === 'number') {
    const n = Number.isInteger(valore) ? valore : valore.toFixed(2);
    return elemento('p', `${n}${lettura.unit ? ' ' + lettura.unit : ''}`, 'valore');
  }
  return elemento('p', `${valore}${lettura.unit ? ' ' + lettura.unit : ''}`, 'valore');
}

// Lo stato DECISO di ogni fonte (osservabile, stantia, non osservabile). Una rilettura in corso
// non decide nulla: una fonte che era non osservabile e viene riletta resta, per l'annuncio,
// non osservabile finche' la lettura non dice altro. Senza questo, una fonte lenta o spenta che
// il server rilegge a intervalli faceva annunciare «(6)» e «(7)» a ogni giro, a dati fermi.
const deciso = new Map();

function scrivi(id, testo) {
  const el = $(id);
  if (!el) return;
  if (el.textContent !== testo) el.textContent = testo;
  el.hidden = !testo;
}

export function renderFonti(pannelli) {
  const assenti = [];
  for (const pannello of pannelli) {
    const stato = statoFonte(pannello);
    if (stato !== 'in-lettura') deciso.set(pannello.key, stato);
    if (stato === 'assente' || (stato === 'in-lettura' && deciso.get(pannello.key) === 'assente')) {
      assenti.push(pannello.titolo || pannello.key);
    }
  }
  // Frase di conteggio (la stessa della riga di testata) e, sotto, le fonti da guardare per nome:
  // una fonte non osservabile o stantia non sparisce dalla Panoramica, anche senza riquadri.
  const nomi = (nome) => pannelli.filter((x) => statoFonte(x) === nome).map((x) => x.titolo || x.key);
  scrivi('riquadri-frase', pannelli.length ? fraseFonti(pannelli) : 'Nessuna fonte dichiarata.');
  const guardare = [];
  if (nomi('assente').length) guardare.push(`Non osservabili: ${nomi('assente').join(', ')}.`);
  if (nomi('stantio').length) guardare.push(`Con dati stantii: ${nomi('stantio').join(', ')}.`);
  scrivi('fonti-da-guardare', guardare.join(' '));
  // Segnale per le misure: la prima lettura delle fonti e' sulla pagina (si aspetta, non si indovina).
  const sintesi = $('fonti-sintesi');
  if (sintesi && !sintesi.hasAttribute('data-letto')) sintesi.setAttribute('data-letto', '');

  const firma = assenti.slice().sort().join(',');
  if (firma !== S.ultimeAssenti) {
    S.ultimeAssenti = firma;
    if (assenti.length) {
      annuncia(`Fonti non osservabili (${assenti.length}): ${assenti.join(', ')}.`, 'annuncio-fonti', { flusso: true });
    } else {
      ritiraInAttesa('annuncio-fonti');
    }
  }
}
