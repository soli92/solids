// Settore «Stato dei dati» (TSK-1250, approvato il 2026-11-27 in DECISIONI.md): le fonti in card per
// gruppo, ognuna con la domanda a cui risponde e l'esito in parole; sotto, una riga per fonte con
// stato, ragione, eta' e provenienza sempre in vista.
//
// Le righe non si calcolano qui: arrivano da `/api/stato-dati`, che classifica le stesse letture di
// `/api/state` e dichiara gruppo, «Valori letti» e limite di «in lettura» (D4: oltre 60 s una
// lettura in volo e' un guasto, lo decide il server). Qui si calcola solo l'esito del gruppo (D6),
// dagli stati delle sue righe. I guasti e gli spenti sono due conteggi distinti: una capability
// spenta per scelta non e' un guasto, e una fonte non osservabile non e' mai «0».

import { conserva } from '/vista/conserva.js';
import { riconciliaFigli } from '/vista/riconcilia.js';
import { aggiornaScorrevoli } from '/vista/scorrimento.js';
import { elemento, eta } from '/vista/util.js';
import { sottotitolo } from '/vista/sottotitolo.js';
import { renderValore } from '/vista/fonti.js';
import { inDescrizione, inParole } from '/vista/stato-parole.js';

export const id = 'stato';

const PERCORSO = '/api/stato-dati';
// Dal piu' grave: l'esito di un gruppo e' il suo stato peggiore (D6, assunzione A6).
const GRAVITA = ['guasta', 'stantia', 'in_lettura', 'spenta', 'letta'];
const NOMI = { letta: ['osservabile', 'osservabili'], stantia: ['stantia', 'stantie'],
               guasta: ['non osservabile', 'non osservabili'], spenta: ['spenta', 'spente'],
               in_lettura: ['in lettura', 'in lettura'] };
// Oltre questa eta' il dato si dice con la sua data (la stessa soglia della Panoramica, A7).
const DATATO_S = 90;

let contenitore = null;
let inVolo = false;
let ultimo = null;          // l'ultimo payload ricevuto, o { errore } se il servizio non risponde
let errore = null;          // l'ultima lettura e' fallita: { testo, da } con l'istante dell'ultima riuscita
let riuscitaMs = null;
// Le fonti di cui la persona ha aperto «Valori letti» (A5): restano aperte alla rilettura, anche dopo
// una resa d'errore che le toglie dal DOM (server riavviato) e le rimette come nodi nuovi.
const aperti = new Set();

export function monta(c) {
  contenitore = c;
  // `toggle` non risale: si ascolta in cattura, sul contenitore, che la riconciliazione non sostituisce.
  c.addEventListener('toggle', (e) => {
    const d = e.target;
    if (!d.dataset || !d.dataset.aperto) return;
    if (d.open) aperti.add(d.dataset.aperto); else aperti.delete(d.dataset.aperto);
  }, true);
}

const nome = (stato, n) => NOMI[stato][n === 1 ? 0 : 1];

// Il segno di stato unico della plancia (TSK-1254, DECISIONI.md I5, `css/segno-stato.css`): la parola nel
// markup, simbolo e forma del bordo dal foglio di stile, fuori dal nome accessibile.
function parola(stato, testo, classe) {
  const s = elemento('span', testo, `segno-stato stato-parola${classe ? ` ${classe}` : ''}`);
  s.dataset.stato = stato;
  return s;
}

export function perStato(righe) {
  const per = Object.fromEntries(GRAVITA.map((s) => [s, 0]));
  righe.forEach((r) => { per[r.stato] = (per[r.stato] || 0) + 1; });
  return per;
}

// D6: l'esito del gruppo e' il suo stato peggiore, con quante fonti lo portano. Un gruppo di sole
// fonti lente resta neutro («2 in lettura»), mai rosso: lento non e' guasto (fino al limite D4).
export function esitoGruppo(righe) {
  const per = perStato(righe);
  const peggiore = GRAVITA.find((s) => per[s]);
  if (peggiore === 'letta') return { stato: 'letta', testo: righe.length === 1 ? 'osservabile' : 'tutte osservabili' };
  return { stato: peggiore, testo: `${per[peggiore]} ${nome(peggiore, per[peggiore])}` };
}

function sintesiGruppo(righe) {
  const per = perStato(righe);
  const parti = GRAVITA.filter((s) => per[s]).map((s) => `${per[s]} ${nome(s, per[s])}`);
  return `${parti.join(', ')} su ${righe.length}.`;
}

function conteggio(chiave, titolo, valore, nota, extra) {
  const li = elemento('li', null, 'stato-conteggio');
  li.dataset.conteggio = chiave;
  li.append(elemento('span', titolo, 'stato-conteggio-nome sd-type-label-large'),
            elemento('strong', valore, 'stato-conteggio-valore sd-type-headline-small'),
            elemento('span', nota, 'stato-conteggio-nota sd-type-body-small'));
  if (extra) li.append(elemento('span', extra, 'stato-conteggio-nota sd-type-body-small'));
  return li;
}

// Finding 3: mai un numero e la sua negazione. Con fonti ancora in lettura i non osservabili sono
// «N finora», con quante restano da leggere.
function sintesi(d) {
  const ul = elemento('ul', null, 'stato-conteggi');
  ul.setAttribute('aria-label', 'Conteggi delle fonti');
  ul.dataset.primo = '';  // primo contenuto del compartimento (A8d, TSK-1125)
  const lettura = d.in_lettura.n;
  // Lo stesso numero di «N osservabili su M» della Panoramica: le stantie contano, perche' si leggono.
  const osservabili = d.righe.length - d.guasti.n - d.spenti.n - d.in_lettura.n;
  ul.append(
    conteggio('osservabili', 'Osservabili', String(osservabili), 'fonti che si leggono, anche con dati stantii'),
    conteggio('guasti', 'Non osservabili', d.guasti.completo ? String(d.guasti.n) : `${d.guasti.n} finora`,
              'guasto: la fonte non si riesce a leggere', lettura ? `più ${lettura} ancora in lettura` : null),
    conteggio('spenti', 'Spente', String(d.spenti.n), 'scelta di configurazione, non un guasto'),
    conteggio('stantie', 'Stantie', String(d.stantie.n), 'letta da troppo tempo'),
    conteggio('in_lettura', 'In lettura', String(lettura),
              `lettura lenta, non un guasto fino a ${d.limite_in_lettura_s} s`),
  );
  return ul;
}

// «Valori letti»: solo le letture che il server dichiara (non scalari, non vuote, finding 2'). Una
// fonte che non ne ha non ha il controllo: nulla si apre per ripetere la riga (C8).
function valoriLetti(r) {
  if (!r.valori || !r.valori.length) return null;
  const d = elemento('details', null, 'stato-valori');
  d.dataset.fonte = r.key;
  d.dataset.aperto = `valori:${r.key}`;
  d.open = aperti.has(d.dataset.aperto);
  const sommario = elemento('summary', 'Valori letti', 'sd-type-label-large');
  sommario.append(elemento('span', ` di ${r.titolo || r.key}`, 'solo-lettori'));
  d.append(sommario);
  const dl = elemento('dl', null, 'stato-misure');
  if (r.descrizione) {
    const voce = document.createElement('div');
    voce.append(elemento('dt', 'Cosa mostra'), elemento('dd', inDescrizione(r.descrizione)));
    dl.append(voce);
  }
  r.valori.forEach((lettura) => {
    const voce = document.createElement('div');
    const dd = document.createElement('dd');
    const l = inParole(lettura);
    dd.append(renderValore(l));
    voce.append(elemento('dt', l.label || l.key), dd);
    dl.append(voce);
  });
  d.append(dl);
  return d;
}

// Una fonte sola si dice in una riga. Una fonte composta (una decina di percorsi uniti da «+») si
// dice col conteggio e i percorsi stanno a richiesta: a 320 px erano otto righe di testo.
const SEPARATORE = ' + ';
function fonteDellaRiga(r) {
  const parti = (r.source || '').split(SEPARATORE).map((x) => x.trim()).filter(Boolean);
  if (parti.length < 3) {
    const p = elemento('p', r.source ? `Fonte: ${r.source}` : '', 'stato-fonte');
    p.hidden = !r.source;
    return p;
  }
  const d = elemento('details', null, 'stato-fonte-dett');
  d.dataset.aperto = `fonte:${r.key}`;
  d.open = aperti.has(d.dataset.aperto);
  const sommario = elemento('summary', `Fonte: ${parti.length} origini`, 'stato-fonte');
  sommario.append(elemento('span', ` di ${r.titolo || r.key}: mostra l'elenco`, 'solo-lettori'));
  d.append(sommario);
  const ul = elemento('ul', null, 'stato-fonte-elenco');
  parti.forEach((x) => ul.append(elemento('li', x)));
  d.append(ul);
  return d;
}

function riga(r) {
  const li = elemento('li', null, `stato-riga stato-${r.stato}`);
  li.dataset.fonte = r.key;
  li.dataset.stato = r.stato;
  const testa = elemento('div', null, 'stato-testa');
  testa.append(elemento('span', r.titolo || r.key, 'stato-titolo'), parola(r.stato, r.parola));
  li.append(testa);
  // La ragione resta in vista (C8). Per «stantia» la ragione del server ripete l'eta' (A8): basta l'eta'.
  const ragione = elemento('p', r.stato === 'stantia' ? '' : (r.ragione || ''), 'stato-ragione');
  ragione.hidden = !ragione.textContent;
  const parziale = elemento('p', r.parziale
    ? `Letta in parte: ${r.ragioni_letture_mancanti.filter(Boolean).join('; ') || 'alcune letture mancano'}`
    : '', 'stato-parziale');
  parziale.hidden = !r.parziale;
  const parti = [`letta: ${eta(r.age_seconds)}`];
  if (r.stato === 'in_lettura' && r.in_lettura_da_s !== null && r.in_lettura_da_s !== undefined) {
    parti.push(`in lettura da ${Math.round(r.in_lettura_da_s)} s`);
  }
  if (r.data_age_seconds !== null && r.data_age_seconds !== undefined && r.data_age_seconds > DATATO_S) {
    parti.push(`dato di ${eta(r.data_age_seconds)}`);
  }
  const quando = elemento('p', parti.join(' · '), 'stato-eta-riga');
  li.append(ragione, parziale, quando, fonteDellaRiga(r));
  const valori = valoriLetti(r);
  if (valori) li.append(valori);
  return li;
}

function card(g, righe) {
  const li = elemento('li', null, 'stato-gruppo-voce');
  const sezione = elemento('section', null, 'stato-gruppo');
  sezione.dataset.gruppo = g.id;
  const idTitolo = `stato-g-${g.id}`;
  sezione.setAttribute('aria-labelledby', idTitolo);
  const esito = esitoGruppo(righe);
  sezione.dataset.esito = esito.stato;
  const testa = elemento('div', null, 'stato-gruppo-testa');
  const h = elemento('h4', g.titolo, 'stato-gruppo-titolo');
  h.id = idTitolo;
  testa.append(h, parola(esito.stato, esito.testo, 'stato-gruppo-esito'));
  const elenco = elemento('ul', null, 'stato-righe');
  elenco.setAttribute('aria-label', `Fonti di ${g.titolo}`);
  righe.forEach((r) => elenco.append(riga(r)));
  sezione.append(testa, elemento('p', g.domanda, 'stato-gruppo-domanda'),
                 elemento('p', sintesiGruppo(righe), 'stato-gruppo-sintesi'), elenco);
  li.append(sezione);
  return li;
}

// Due pannelli nelle aree `sf` e `sl` del guscio (EP-118 TSK-1125, verifica di TSK-1130): da 64rem in su
// solo un `.pannello` scorre, e un contenuto messo direttamente nella griglia era tagliato e irraggiungibile
// (ultima voce a 2230 px su 768, nessuno scroller, la rotella non spostava nulla).
function pannello(area, ...classi) {
  const p = elemento('div', null, ['pannello', ...classi].join(' '));
  p.dataset.p = area;
  return p;
}

function ritorno() {
  // Orientamento (finding 7): si torna alla sezione da cui il rimando porta qui, col fuoco sul titolo.
  const a = elemento('a', 'Torna alla Panoramica, sezione Fonti', 'stato-torna');
  a.href = '#t-fonti';
  return a;
}

// Ogni pannello ha un titolo e il suo sottotitolo (TSK-1251 Q1, `vista/sottotitolo.js`).
function titolo(p, testo, idH, idSotto, frase) {
  const h = elemento('h3', testo, 'stato-pannello-titolo');
  h.id = idH;
  p.setAttribute('aria-labelledby', idH);
  p.append(h, sottotitolo(h, idSotto, frase, p));
}

function costruisci() {
  const sf = pannello('sf', 'stato-pannello');
  sf.append(ritorno());
  titolo(sf, 'Sintesi delle fonti', 'stato-sf-h', 'st-sintesi',
         'Quante fonti sono osservabili, non osservabili, spente, stantie o in lettura.');
  if (!ultimo) {
    sf.append(elemento('p', 'Lettura in corso…', 'stato-attesa'));
    return [sf];
  }
  if (ultimo.errore) {
    // Non si e' mai letto nulla delle fonti: lo si dice, senza un solo numero.
    const p = elemento('p', `Lo stato dei dati non è osservabile: ${ultimo.errore}`, 'stato-ragione stato-errore');
    p.setAttribute('role', 'status');
    sf.append(p);
    return [sf];
  }
  if (errore) {
    // Una rilettura e' fallita dopo una riuscita: resta l'ultima lettura, dichiarata vecchia (come fa la
    // plancia a canale caduto). Svuotare il settore faceva perdere il fuoco e i «Valori letti» aperti.
    const p = elemento('p', `Lo stato dei dati non si aggiorna: ${errore.testo} Sotto, l'ultima lettura riuscita, `
      + `di ${eta((Date.now() - errore.da) / 1000)}.`, 'stato-ragione stato-errore');
    p.setAttribute('role', 'status');
    sf.append(p);
  }
  sf.append(sintesi(ultimo));
  const sl = pannello('sl');
  titolo(sl, 'Fonti per gruppo', 'stato-sl-h', 'st-gruppi',
         'Per ogni fonte lo stato, la ragione, quando è stata letta e quanto è vecchio il suo dato.');
  const gruppi = elemento('ul', null, 'stato-gruppi');
  gruppi.setAttribute('aria-label', 'Gruppi di dati');
  // Ordine fisso, quello del server: le card non saltano a ogni rilettura (C7).
  for (const g of ultimo.gruppi || []) {
    const righe = ultimo.righe.filter((r) => r.gruppo === g.id);
    if (righe.length) gruppi.append(card(g, righe));
  }
  sl.append(gruppi);
  return [sf, sl];
}

function disegna() {
  if (!contenitore) return;
  const bozza = document.createElement(contenitore.tagName);
  bozza.append(...costruisci());
  // Sotto `conserva`: il fuoco su una regione dei «Valori letti» sopravvive a una resa che la toglie
  // e la rimette (TSK-1174, ora che le regioni stanno qui e non nei riquadri della Panoramica).
  conserva(() => {
    riconciliaFigli(contenitore, bozza);
    aggiornaScorrevoli();
  });
}

async function leggi() {
  try {
    const risposta = await fetch(PERCORSO, { cache: 'no-store' });
    if (!risposta.ok) throw new Error(`il servizio ha risposto ${risposta.status}`);
    ultimo = await risposta.json();
    errore = null;
    riuscitaMs = Date.now();
  } catch (problema) {
    console.error('[plancia] stato dei dati', problema);
    if (ultimo && !ultimo.errore) errore = { testo: 'il servizio non risponde.', da: riuscitaMs };
    else ultimo = { errore: 'il servizio non risponde.' };
  }
  disegna();
  if (contenitore) {
    if (errore) contenitore.setAttribute('data-stantio', 'true');
    else contenitore.removeAttribute('data-stantio');
  }
  contenitore.dataset.letto = '';
}

// Una lettura alla volta: un ciclo lento non accumula richieste.
export function renderizza(stato) {
  if (!contenitore) return;
  if (!ultimo) disegna();
  if (inVolo) return;
  inVolo = true;
  leggi().finally(() => { inVolo = false; });
}
