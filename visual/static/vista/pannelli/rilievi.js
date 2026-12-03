// Pannello «Rilievi candidati»: i candidati a rilievo che l'estrattore ha proposto dalla review
// vocale, con le tre azioni conferma, riclassifica, scarta.
//
// Fonti: `GET /api/rilievi` (testo in parafrasi, citazione, ora, classe, stato) e il pannello
// `ascolto_review` di `/api/state` (attivo, in pausa, fermo). Nessuna delle due e' scritta qui.
//
// Le azioni le esegue la plancia (EP-121, ADR-EP121-001): `POST /api/rilievi/azione` chiama
// `voice.review.direttive` sul verbale dichiarato per la sessione, senza una sessione per clic e
// senza turno. Questa pagina non tocca file: scrive il server, dal suo punto unico, che rifiuta un
// file cambiato da un altro scrittore. Senza verbale dichiarato le azioni sono disattivate con la
// ragione. La citazione verbatim resta nella trascrizione locale; il verbale riceve la parafrasi.
//
// «Non osservabile» e «nessun rilievo» sono due notizie diverse: se l'estrattore non si legge il
// pannello lo dice con la ragione, e non mostra mai una lista vuota al suo posto.
//
// Cio' che sopravvive a un aggiornamento: il fuoco (i nodi dei candidati si riusano per id, mai
// si ricreano), i `<details>` aperti, lo scorrimento del pannello, la classe scelta nel menu. Se la
// fonte cade, l'ultimo elenco letto resta in pagina con le azioni disattivate: il fuoco non cade
// su BODY e la persona vede che l'elenco non e' aggiornato.

import { S } from '/vista/stato.js';
import { elemento, chiama, fraseErrore } from '/vista/util.js';
import { annuncia } from '/vista/annunci.js';
import { sottotitolo } from '/vista/sottotitolo.js';

export const id = 'rilievi';

const CLASSI = ['A', 'B', 'C', 'D'];
const PAROLA_ASCOLTO = { attivo: 'in ascolto', pausa: 'in pausa', fermo: 'fermo' };
const MIN_INTERVALLO_MS = 1000;

const memoria = {
  lettura: null,        // ultima risposta di /api/rilievi (o la caduta)
  ultimiCandidati: [],  // ultimo elenco letto davvero: resta in pagina se la fonte cade
  esiti: new Map(),     // id candidato -> frase dell'ultimo esito (inviato o rifiutato)
  inVolo: new Set(),
  letturaInCorso: false,
  ultimaLetturaMs: 0,
  ascolto: null,
};
const righe = new Map();           // id candidato -> <li>
const memoriaClasse = new Map();   // id -> classe scelta nel menu, per non perderla a un poll

function collegaCss() {
  if (document.querySelector('link[data-rilievi-css]')) return;
  const l = document.createElement('link');
  l.rel = 'stylesheet';
  l.href = '/css/rilievi.css';
  l.dataset.rilieviCss = '';
  document.head.append(l);
}

export function monta(contenitore) {
  collegaCss();
  // Se la pagina non dichiara un posto per il pannello, sta nel compartimento del flusso degli agenti.
  const ospite = document.getElementById('cp-flusso-agenti');
  if (ospite && !contenitore.closest('.cmpt')) ospite.append(contenitore);
  contenitore.classList.add('pannello', 'rilievi');
  contenitore.dataset.p = 'ril';
  contenitore.setAttribute('aria-labelledby', 't-rilievi');
  contenitore.innerHTML = '';
  const titolo = elemento('h3', 'Rilievi candidati');
  titolo.id = 't-rilievi';
  const ascolto = elemento('p', null, 'ril-ascolto');
  ascolto.id = 'ril-ascolto';
  const eta = elemento('p', null, 'ril-eta');
  eta.id = 'ril-eta';
  const msg = elemento('p', null, 'ril-msg');
  msg.id = 'ril-msg';
  const azioniStato = elemento('p', null, 'ril-azioni-stato');
  azioniStato.id = 'ril-azioni-stato';
  azioniStato.hidden = true;
  const lista = elemento('ul', null, 'ril-lista');
  lista.id = 'ril-lista';
  lista.setAttribute('aria-labelledby', 't-rilievi');
  const viva = elemento('p', null, 'solo-lettori');
  viva.id = 'live-rilievi';
  viva.setAttribute('role', 'status');
  viva.setAttribute('aria-live', 'polite');
  contenitore.append(titolo, sottotitolo(titolo, 'st-rilievi',
    'I rilievi proposti dall’ascolto della revisione vocale: confermi, riclassifichi o scarti.', contenitore),
    ascolto, eta, msg, azioniStato, lista, viva);

  lista.addEventListener('click', (evento) => {
    const b = evento.target.closest('button[data-azione]');
    if (b) agisci(b);
  });
  lista.addEventListener('change', (evento) => {
    const s = evento.target.closest('select[data-classe]');
    if (s) memoriaClasse.set(s.closest('li').dataset.id, s.value);
  });
}

/** Lo stato dell'ascolto dal pannello `ascolto_review` di `/api/state`. */
export function leggiAscolto(stato) {
  const p = ((stato && stato.panels) || []).find((x) => x.key === 'ascolto_review');
  const l = p && p.readings && p.readings[0];
  if (!l) return { chiave: 'non-osservabile', frase: 'Ascolto: non osservabile (stato non letto).' };
  if (!l.available) return { chiave: 'non-osservabile', frase: `Ascolto: non osservabile. ${l.reason || ''}`.trim() };
  const parola = PAROLA_ASCOLTO[l.value] || String(l.value);
  return { chiave: l.value, frase: `Ascolto: ${parola}.` };
}

async function leggiRilievi() {
  try {
    const r = await fetch('/api/rilievi', { cache: 'no-store' });
    if (!r.ok) throw new Error(String(r.status));
    return await r.json();
  } catch (problema) {
    return { osservabile: false, ragione: 'la plancia non risponde a /api/rilievi', candidati: null,
             eta_ultimo_blocco_s: null };
  }
}

export function renderizza(stato) {
  memoria.ascolto = leggiAscolto(stato);
  disegna();
  const adesso = Date.now();
  if (memoria.letturaInCorso || adesso - memoria.ultimaLetturaMs < MIN_INTERVALLO_MS) return;
  memoria.letturaInCorso = true;
  leggiRilievi().then((lettura) => {
    memoria.lettura = lettura;
    if (lettura.osservabile && Array.isArray(lettura.candidati)) memoria.ultimiCandidati = lettura.candidati;
  }).finally(() => {
    memoria.letturaInCorso = false;
    memoria.ultimaLetturaMs = Date.now();
    disegna();
  });
}

function messaggioVuoto(chiaveAscolto) {
  if (chiaveAscolto === 'fermo') return 'Ascolto fermo: l’estrattore ha chiuso senza proporre rilievi.';
  if (chiaveAscolto === 'pausa') return 'Ascolto in pausa: nessun rilievo proposto finora.';
  if (chiaveAscolto === 'non-osservabile') {
    return 'L’estrattore è girato e non ha proposto rilievi; lo stato dell’ascolto non è osservabile.';
  }
  return 'Nessun rilievo proposto finora: l’estrattore è girato e non ha proposto nulla.';
}

function disegna() {
  const corpo = document.getElementById('pannello-rilievi');
  if (!corpo) return;
  const lettura = memoria.lettura;
  const ascolto = memoria.ascolto || { chiave: 'non-osservabile', frase: 'Ascolto: non osservabile.' };
  setTesto('ril-ascolto', ascolto.frase);
  corpo.dataset.ascolto = ascolto.chiave;

  let stato;
  let messaggio;
  let aggiornato = true;
  if (!lettura) {
    stato = 'in-lettura';
    messaggio = 'Lettura dei rilievi in corso.';
    aggiornato = false;
  } else if (!lettura.osservabile || S.staleAttivo) {
    stato = 'non-osservabile';
    const ragione = lettura.osservabile ? 'dati della plancia non aggiornati' : lettura.ragione;
    messaggio = `Non osservabile: ${ragione}. La plancia non può dire se ci sono rilievi da confermare.` +
      (memoria.ultimiCandidati.length ? ' L’elenco qui sotto è l’ultimo letto: le azioni sono disattivate.' : '');
    aggiornato = false;
  } else if (lettura.candidati.length === 0) {
    stato = ascolto.chiave === 'fermo' ? 'fermo' : ascolto.chiave === 'pausa' ? 'pausa' : 'nessuno';
    messaggio = messaggioVuoto(ascolto.chiave);
  } else {
    stato = 'con-candidati';
    messaggio = ascolto.chiave === 'fermo' ? 'Ascolto fermo: questi sono gli ultimi rilievi proposti.'
      : ascolto.chiave === 'pausa' ? 'Ascolto in pausa: questi sono i rilievi proposti finora.' : '';
  }
  corpo.dataset.stato = stato;
  const msg = document.getElementById('ril-msg');
  setTesto('ril-msg', messaggio);
  msg.hidden = !messaggio;
  const az = lettura && lettura.azioni;
  memoria.azioniDisponibili = !!(az && az.disponibili);
  const fraseAz = az && !az.disponibili && stato === 'con-candidati' ? `Azioni disattivate: ${az.ragione}.` : '';
  setTesto('ril-azioni-stato', fraseAz);
  document.getElementById('ril-azioni-stato').hidden = !fraseAz;
  msg.classList.toggle('ragione', stato === 'non-osservabile');

  const eta = document.getElementById('ril-eta');
  const s = lettura && lettura.osservabile ? lettura.eta_ultimo_blocco_s : null;
  if (s !== null && s !== undefined) {
    eta.dataset.prefisso = 'Ultimo blocco elaborato';
    eta.dataset.etaBase = String(Math.round(s));
    setTesto('ril-eta', `Ultimo blocco elaborato ${etaFrase(s)}`);
    eta.hidden = false;
  } else {
    delete eta.dataset.etaBase;
    setTesto('ril-eta', '');
    eta.hidden = true;
  }
  disegnaLista(aggiornato, memoria.ultimiCandidati);
  corpo.dataset.pronto = 'true';
}

function etaFrase(s) {
  if (s < 60) return `${Math.round(s)} s fa`;
  if (s < 3600) return `${Math.round(s / 60)} min fa`;
  return `${Math.round(s / 3600)} h fa`;
}

function setTesto(idEl, testo) {
  const el = document.getElementById(idEl);
  if (el && el.textContent !== testo) el.textContent = testo;
}

function disegnaLista(aggiornato, candidati) {
  const lista = document.getElementById('ril-lista');
  lista.hidden = candidati.length === 0;
  const presenti = new Set(candidati.map((c) => c.id));
  for (const [k, li] of righe) {
    if (!presenti.has(k)) { li.remove(); righe.delete(k); }
  }
  let precedente = null;
  for (const c of candidati) {
    let li = righe.get(c.id);
    if (!li) { li = creaRiga(c.id); righe.set(c.id, li); }
    aggiornaRiga(li, c, aggiornato);
    const atteso = precedente ? precedente.nextElementSibling : lista.firstElementChild;
    if (atteso !== li) lista.insertBefore(li, atteso);
    precedente = li;
  }
}

function creaRiga(idc) {
  const li = document.createElement('li');
  li.className = 'ril-voce';
  li.dataset.id = idc;
  const testo = elemento('p', null, 'ril-testo');
  const meta = elemento('p', null, 'ril-meta');
  const dett = document.createElement('details');
  dett.className = 'ril-dett';
  const sum = elemento('summary', 'Citazione dalla trascrizione');
  const cit = elemento('p', null, 'ril-citazione');
  dett.append(sum, cit);
  const azioni = elemento('div', null, 'ril-azioni');
  const conferma = bottone('conferma', 'Conferma');
  const gruppo = elemento('span', null, 'ril-riclassifica');
  const etichetta = elemento('label', 'Classe', 'ril-etichetta');
  const sel = document.createElement('select');
  sel.dataset.classe = '';
  sel.id = `ril-classe-${idc}`;
  etichetta.htmlFor = sel.id;
  for (const k of CLASSI) sel.append(new Option(k, k));
  const ricl = bottone('riclassifica', 'Riclassifica');
  gruppo.append(etichetta, sel, ricl);
  const gruppoScarto = elemento('span', null, 'ril-scarto');
  const etMotivo = elemento('label', 'Motivo dello scarto', 'ril-etichetta');
  const motivo = document.createElement('input');
  motivo.type = 'text';
  motivo.id = `ril-motivo-${idc}`;
  motivo.dataset.motivo = '';
  etMotivo.htmlFor = motivo.id;
  const scarta = bottone('scarta', 'Scarta');
  gruppoScarto.append(etMotivo, motivo, scarta);
  azioni.append(conferma, gruppo, gruppoScarto);
  const esito = elemento('p', null, 'ril-esito');
  esito.setAttribute('role', 'status');
  li.append(testo, meta, dett, azioni, esito);
  return li;
}

function bottone(azione, testo) {
  const b = elemento('button', testo);
  b.type = 'button';
  b.dataset.azione = azione;
  return b;
}

function aggiornaRiga(li, c, aggiornato) {
  const [testo, meta, dett, azioni, esito] = li.children;
  setNodo(testo, c.testo || '(senza testo)');
  const parti = [`Ora ${c.ora || 'non indicata'}`, `Classe proposta ${c.classe_proposta || 'non indicata'}`,
    c.voce_non_attribuita ? 'Voce non attribuita' : 'Voce attribuita', `Stato: ${c.stato || 'non indicato'}`];
  setNodo(meta, parti.join(' · '));
  setNodo(dett.querySelector('.ril-citazione'), c.citazione ? `«${c.citazione}»` : 'Nessuna citazione registrata.');
  const sel = azioni.querySelector('select');
  const scelta = memoriaClasse.get(c.id) || c.classe_proposta;
  if (CLASSI.includes(scelta) && sel.value !== scelta && document.activeElement !== sel) sel.value = scelta;
  const disattiva = !aggiornato || !memoria.azioniDisponibili || memoria.inVolo.has(c.id) || c.stato !== 'proposto';
  azioni.querySelectorAll('button').forEach((b) => {
    if (disattiva) b.setAttribute('aria-disabled', 'true'); else b.removeAttribute('aria-disabled');
  });
  const frase = memoria.esiti.get(c.id) || '';
  setNodo(esito, frase);
  esito.hidden = !frase;
}

function setNodo(el, testo) { if (el.textContent !== testo) el.textContent = testo; }

/** La direttiva per la sessione: stessa forma di `direttiva_rilievo` del catalogo. */
export function direttiva(azione, idc, classe) {
  const parti = ['/review-vocale', azione, idc];
  if (azione === 'riclassifica') parti.push(`classe=${classe}`);
  return parti.join(' ');
}

async function agisci(b) {
  if (b.getAttribute('aria-disabled') === 'true') return;
  const li = b.closest('li');
  const idc = li.dataset.id;
  const azione = b.dataset.azione;
  const classe = li.querySelector('select').value;
  const motivo = (li.querySelector('input[data-motivo]').value || '').trim();
  const corpo = { azione, id: idc };
  if (azione === 'riclassifica') corpo.classe = classe;
  if (azione === 'scarta' && motivo) corpo.motivo = motivo;
  memoria.inVolo.add(idc);
  disegna();
  let frase;
  try {
    // Da `chiama()`, il cancello del canale: a canale non connesso nessuna azione parte, anche
    // dopo ADR-EP121-001 (la plancia non sa se la sessione e' ancora quella che ha mostrato i rilievi).
    const { codice, esito } = await chiama('/api/rilievi/azione', corpo);
    frase = fraseEsito(azione, codice, esito);
    if (codice === 200) {
      // Riletto subito: lo stato del candidato lo dice la fonte, non questa pagina.
      memoria.ultimaLetturaMs = 0;
      const lettura = await leggiRilievi();
      memoria.lettura = lettura;
      if (lettura.osservabile && Array.isArray(lettura.candidati)) memoria.ultimiCandidati = lettura.candidati;
    }
  } catch (problema) {
    frase = fraseErrore(problema, `l’azione «${azione}»`);
  }
  memoria.inVolo.delete(idc);
  memoria.esiti.set(idc, frase);
  disegna();
  annuncia(frase, 'live-rilievi');
}

/** La frase per la persona, dal codice e dal corpo di `POST /api/rilievi/azione`. */
export function fraseEsito(azione, codice, esito) {
  if (codice === 200 && esito && esito.esito) {
    const e = esito.esito;
    const fine = e.cancellata ? ' Rilievi tutti decisi: la trascrizione è stata cancellata.' : '';
    if (azione === 'scarta') return `Scartato: ${e.motivo}.${fine}`;
    return `${etichettaAzione(azione, e.classe)} eseguita: nel verbale come ${e.cn}, classe ${e.classe}.${fine}`;
  }
  const ragione = (esito && esito.ragione) || `risposta ${codice}`;
  if (esito && esito.stato === 'conflitto') return `Non eseguita, un altro scrittore ha cambiato il file: ${ragione}`;
  // 409 «non disponibile»: sessione o verbale spariti fra la lettura e il clic (conflitto di stato).
  if (esito && esito.stato === 'non-disponibile') return `Azione non eseguita, la situazione è cambiata dopo la lettura: ${ragione}`;
  return `Azione rifiutata: ${ragione}`;
}

function etichettaAzione(azione, classe) {
  return azione === 'riclassifica' ? `Riclassifica in ${classe}` : azione === 'conferma' ? 'Conferma' : 'Scarto';
}
