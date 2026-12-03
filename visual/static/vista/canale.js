// Il canale degli aggiornamenti: `EventSource` verso `/api/eventi` (messaggi `stato`,
// `pannello`, `contorno`, `battito`, `chiusura`: vedi `visual/api/eventi.py`).
//
// ── API per chi costruisce sopra (conservazione del fuoco, annunci, misura della latenza) ──
//
//   import { statoCanale, suCambio, permetteInvio, suMessaggio, FATTI } from '/vista/canale.js';
//
//   statoCanale()   -> { stato, connesso, da_s, ragione, ripiego, ultimoMessaggioMs }
//                      `stato`: 'connesso' | 'riconnessione' | 'caduto'.
//                      `da_s`: secondi da quando il canale non e' connesso (0 se connesso).
//                      `ripiego`: vero quando la lettura periodica (INTERVALLO_MS) e' attiva.
//   suCambio(fn)    -> fn(statoCanale()) a ogni CAMBIO di stato (non a ogni secondo);
//                      restituisce la funzione che toglie l'ascolto. Stessa informazione, sul
//                      documento: evento `canale:cambio` con `detail` = statoCanale().
//   suMessaggio(fn) -> fn(tipo, dati) per ogni messaggio ricevuto dal server, dopo che lo stato
//                      della vista e' stato reso (serve a chi misura quando l'evento e' sullo schermo).
//   permetteInvio() -> falso con canale non connesso: nessuna richiesta POST parte. Lo
//                      applica `chiama()` di util.js, quindi vale per ogni comando.
//   FATTI           -> selettore dei «fatti» a cui si attacca l'avvertenza di stantio.
//
// Segnali sul DOM, per le misure (si aspettano, non si indovinano):
//   <html data-canale="connesso|riconnessione|caduto">  e  data-canale-pronto="" alla prima
//   risposta del server; il chip `#canale-chip` (testo scritto + icona); ogni elemento che
//   corrisponde a FATTI porta `data-stantio-canale="stantio: canale ... da N s"` finche' il
//   canale non e' connesso; i comandi portano `aria-disabled` e `data-canale-bloccato`.
//
// Cio' che il modulo non fa: non decide come si ridisegna ne' dove sta la caduta «in testa al
// Resoconto» (quella e' resa da chi disegna il Resoconto, a partire da `statoCanale()`).
// Non scrive nulla sul server: ogni azione resta una `submit()` della sessione.

import { INTERVALLO_MS, S } from '/vista/stato.js';
import { $, elemento } from '/vista/util.js';
import { annuncia, esito } from '/vista/annunci.js';
import { applica } from '/vista/ciclo.js';

export const FATTI = '[data-fatto], #riquadri-frase';
const PERCORSO = '/api/eventi';
// Dopo quanto tempo senza connessione la «riconnessione in corso» diventa «caduto».
export const CADUTO_DOPO_MS = 4000;
const RIPROVA_MS = 2000;
const BATTITI_PERSI = 2;       // il server ne manda uno ogni `battito_s`: due persi = canale morto

const ICONE = { connesso: '✓', riconnessione: '↻', caduto: '✕' };
const NOMI = { connesso: 'connesso', riconnessione: 'riconnessione in corso', caduto: 'canale caduto' };
const CONTROLLI_DI_INVIO = '#azioni button, #voce-toggle, #conferma-si, #risposta button[type="submit"], button[data-direttiva], .gate button[data-risp]';

let stato = 'riconnessione';
let nonConnessoDal = Date.now();  // da quando il canale non e' connesso
let avviato = false;              // il primo cambio verso «connesso» non si annuncia
let sorgente = null;
let timerRiprova = null;
let timerCaduto = null;
let timerSorveglia = null;
let battitoMs = 5000;
let ultimoMessaggioMs = null;
let corrente = null;              // lo stato reso, ricostruito dai messaggi
const ascoltatoriCambio = new Set();
const ascoltatoriMessaggio = new Set();

export const permetteInvio = () => stato === 'connesso';

export function statoCanale() {
  return {
    stato,
    connesso: stato === 'connesso',
    da_s: stato === 'connesso' ? 0 : Math.floor((Date.now() - nonConnessoDal) / 1000),
    ragione: ragione(),
    ripiego: stato !== 'connesso',
    ultimoMessaggioMs,
  };
}

export function suCambio(fn) {
  ascoltatoriCambio.add(fn);
  return () => ascoltatoriCambio.delete(fn);
}

export function suMessaggio(fn) {
  ascoltatoriMessaggio.add(fn);
  return () => ascoltatoriMessaggio.delete(fn);
}

function ragione() {
  if (stato === 'connesso') return '';
  const secondi = INTERVALLO_MS / 1000;
  const quale = stato === 'caduto' ? 'Il canale degli aggiornamenti è caduto' : 'Il canale degli aggiornamenti si sta riconnettendo';
  return `${quale}: i comandi sono disattivati finché non torna. Ripiego dichiarato: i dati si rileggono ogni ${secondi} s.`;
}

// ── Chip e avvertenze ─────────────────────────────────────────────────────

function chip() {
  let c = $('canale-chip');
  if (c) return c;
  c = elemento('span', null, 'canale-chip');
  c.id = 'canale-chip';
  const icona = elemento('span', null, 'canale-icona');
  icona.setAttribute('aria-hidden', 'true');
  c.append(icona, elemento('span', null, 'canale-testo'));
  $('barra-canale').append(c);
  return c;
}

function scrivi(nodo, testo) { if (nodo.textContent !== testo) nodo.textContent = testo; }

function disegnaChip() {
  const c = chip();
  c.dataset.stato = stato;
  const icona = c.querySelector('.canale-icona');
  const testo = c.querySelector('.canale-testo');
  scrivi(icona, ICONE[stato]);
  // Il segnale si chiama «Aggiornamenti connessi» (DECISIONI.md I11, dizionario della plancia).
  scrivi(testo, stato === 'connesso' ? 'Aggiornamenti connessi'
    : `Aggiornamenti: ${NOMI[stato]} da ${statoCanale().da_s} s`);
}

function paragrafoRagione() {
  let p = $('canale-ragione');
  if (!p) {
    p = elemento('p', null, 'sezione-nota ragione canale-ragione');
    p.id = 'canale-ragione';
    $('azioni').before(p);
  }
  return p;
}

export function frasePerFatto() {
  const s = statoCanale();
  return `stantio: canale ${stato === 'caduto' ? 'caduto' : 'in riconnessione'} da ${s.da_s} s`;
}

function impostaAttributo(nodo, nome, valore) {
  if (valore === null) { if (nodo.hasAttribute(nome)) nodo.removeAttribute(nome); }
  else if (nodo.getAttribute(nome) !== valore) nodo.setAttribute(nome, valore);
}

// Rimette le marcature dopo ogni ridisegno: la riconciliazione toglie gli attributi che il
// renderer non conosce, quindi un osservatore le riapplica (senza scrivere se sono gia' giuste).
function marca() {
  disegnaChip();
  const fuori = !permetteInvio();
  document.documentElement.dataset.canale = stato;
  const frase = fuori ? frasePerFatto() : null;
  document.querySelectorAll(FATTI).forEach((f) => impostaAttributo(f, 'data-stantio-canale', frase));

  const nota = paragrafoRagione();
  nota.hidden = !fuori;
  scrivi(nota, fuori ? ragione() : '');
  document.querySelectorAll(CONTROLLI_DI_INVIO).forEach((b) => {
    const descritti = (b.getAttribute('aria-describedby') || '').split(/\s+/).filter((x) => x && x !== 'canale-ragione');
    if (fuori) {
      // si ricorda lo stato di prima (un comando spento dal suo gate resta spento al ritorno del canale)
      if (!b.hasAttribute('data-canale-bloccato')) impostaAttributo(b, 'data-canale-bloccato', b.getAttribute('aria-disabled') === 'true' ? 'era-disattivato' : '');
      impostaAttributo(b, 'aria-disabled', 'true');
      impostaAttributo(b, 'aria-describedby', [...descritti, 'canale-ragione'].join(' '));
    } else if (b.hasAttribute('data-canale-bloccato')) {
      const eraDisattivato = b.getAttribute('data-canale-bloccato') === 'era-disattivato';
      impostaAttributo(b, 'data-canale-bloccato', null);
      impostaAttributo(b, 'aria-describedby', descritti.join(' ') || null);
      // `aria-disabled` torna com'era prima della caduta; la prossima resa lo riallinea ai dati.
      impostaAttributo(b, 'aria-disabled', eraDisattivato ? 'true' : null);
    }
  });
}

let marcaProgrammata = false;
function programmaMarca() {
  if (marcaProgrammata) return;
  marcaProgrammata = true;
  queueMicrotask(() => { marcaProgrammata = false; marca(); });
}

const IGNORA = '#barra-canale, #canale-ragione';
function osservaDOM() {
  new MutationObserver((mutazioni) => {
    if (mutazioni.every((m) => m.target.closest && m.target.closest(IGNORA))) return;
    programmaMarca();
  }).observe(document.body, {
    childList: true, subtree: true, attributes: true,
    attributeFilter: ['data-stantio-canale', 'aria-disabled', 'aria-describedby', 'data-canale-bloccato'],
  });
}

// ── Nessun invio a canale non connesso ────────────────────────────────────

function bloccaInvio(evento) {
  if (permetteInvio()) return;
  const selettore = evento.type === 'submit' ? '#risposta' : CONTROLLI_DI_INVIO;
  if (!(evento.target.closest && evento.target.closest(selettore))) return;
  evento.preventDefault();
  evento.stopImmediatePropagation();
  esito(ragione(), true);
}

// ── Transizioni ───────────────────────────────────────────────────────────

const FRASI = {
  connesso: 'Canale degli aggiornamenti: connesso. I dati arrivano appena cambiano e i comandi sono di nuovo disponibili.',
  riconnessione: 'Canale degli aggiornamenti: riconnessione in corso. I dati mostrati possono essere stantii e i comandi sono disattivati.',
  caduto: 'Canale degli aggiornamenti: caduto. I dati mostrati sono stantii e i comandi sono disattivati.',
};

function imposta(nuovo) {
  if (nuovo === stato) return;
  const prima = stato;
  stato = nuovo;
  if (prima === 'connesso') nonConnessoDal = Date.now();
  // La prima connessione dopo il caricamento non e' una notizia; ogni altro cambio si'.
  if (avviato || nuovo !== 'connesso') annuncia(FRASI[nuovo], 'annuncio-fonti');
  if (nuovo === 'connesso') avviato = true;
  S.canale = statoCanale();
  marca();
  const dettaglio = statoCanale();
  document.dispatchEvent(new CustomEvent('canale:cambio', { detail: dettaglio }));
  ascoltatoriCambio.forEach((fn) => { try { fn(dettaglio); } catch (e) { console.error('[plancia] canale', e); } });
}

function aggiornaAnagrafe() { S.canale = statoCanale(); }

function perso(motivo) {
  if (sorgente) { sorgente.close(); sorgente = null; }
  clearTimeout(timerSorveglia);
  if (stato === 'connesso') imposta('riconnessione');
  if (stato === 'riconnessione' && timerCaduto === null) {
    timerCaduto = setTimeout(() => { timerCaduto = null; if (stato !== 'connesso') imposta('caduto'); }, CADUTO_DOPO_MS);
  }
  clearTimeout(timerRiprova);
  timerRiprova = setTimeout(connetti, RIPROVA_MS);
  console.debug('[plancia] canale perso:', motivo);
}

function sorveglia() {
  clearTimeout(timerSorveglia);
  // Un canale aperto ma muto non e' connesso: il battito arriva ogni `battitoMs`.
  timerSorveglia = setTimeout(() => perso('nessun battito'), battitoMs * BATTITI_PERSI + 1000);
}

// ── Messaggi del server ───────────────────────────────────────────────────

function integra(tipo, dati) {
  if (tipo === 'stato') {
    corrente = { ...dati };
    corrente.panels = (dati.panels || []).map(marcaRicezione);
  } else if (!corrente) {
    return false;           // un messaggio parziale senza lo stato intero non si puo' rendere
  } else if (tipo === 'pannello') {
    // Un riquadro non porta il turno, ma la pagina si ridisegna intera da `corrente`: se l'ultima resa
    // viene da una lettura di `/api/state` piu' nuova del canale, il contorno di `corrente` e' vecchio e
    // ridisegnarlo sbloccherebbe i comandi di un lavoro in corso. Si riparte dal contorno gia' sullo schermo.
    const reso = S.ultimoPayload;
    if (reso) for (const k of ['turn', 'scrittura', 'concorrenza', 'voce']) if (k in reso) corrente[k] = reso[k];
    const nuovo = marcaRicezione(dati);
    const i = corrente.panels.findIndex((p) => p.key === dati.key);
    if (i >= 0) corrente.panels[i] = nuovo; else corrente.panels.push(nuovo);
  } else if (tipo === 'contorno') {
    Object.assign(corrente, dati);
  } else {
    return false;
  }
  return true;
}

// L'eta' di una lettura e' quella dichiarata dal server al momento in cui l'ha scritta: da
// allora e' passato altro tempo. Si somma il tempo locale trascorso, senza confrontare orologi.
function marcaRicezione(pannello) {
  return { ...pannello, _ricevutoMs: Date.now() };
}

function conEtaAggiornata(base) {
  const adesso = Date.now();
  return {
    ...base,
    panels: base.panels.map((p) => {
      const passato = (adesso - (p._ricevutoMs || adesso)) / 1000;
      return {
        ...p,
        readings: (p.readings || []).map((r) => ({
          ...r,
          age_seconds: typeof r.age_seconds === 'number' ? r.age_seconds + passato : r.age_seconds,
        })),
      };
    }),
  };
}

function suMessaggioDelServer(tipo, evento) {
  ultimoMessaggioMs = Date.now();
  let dati = {};
  try { dati = JSON.parse(evento.data); } catch (e) { console.error('[plancia] messaggio illeggibile', e); return; }
  if (tipo === 'battito') {
    if (typeof dati.intervallo_s === 'number') battitoMs = dati.intervallo_s * 1000;
    sorveglia();
  } else if (tipo === 'chiusura') {
    perso(dati.ragione || 'chiusura');
    return;
  } else {
    if (tipo === 'stato' && dati.canale && typeof dati.canale.battito_s === 'number') battitoMs = dati.canale.battito_s * 1000;
    if (integra(tipo, dati)) {
      // Una lettura `/api/state` partita prima di questo istante porta un turno piu' vecchio: ciclo.js la scarta.
      // Vale solo per i messaggi che portano il turno (`stato`, `contorno`): un `pannello` ne e' privo, e a
      // ogni suo arrivo scartare la lettura impedirebbe a un lavoro appena avviato di bloccare i comandi.
      if (tipo === 'stato' || tipo === 'contorno') S.ultimoDatoCanaleMs = Date.now();
      applica(conEtaAggiornata(corrente));
    }
    sorveglia();
  }
  ascoltatoriMessaggio.forEach((fn) => { try { fn(tipo, dati); } catch (e) { console.error('[plancia] canale', e); } });
}

function connetti() {
  timerRiprova = null;
  if (typeof EventSource === 'undefined') { imposta('caduto'); return; }
  if (sorgente) sorgente.close();
  const es = new EventSource(PERCORSO);
  sorgente = es;
  es.addEventListener('open', () => {
    if (sorgente !== es) return;
    clearTimeout(timerCaduto); timerCaduto = null;
    document.documentElement.setAttribute('data-canale-pronto', '');
    imposta('connesso');
    sorveglia();
  });
  for (const tipo of ['stato', 'pannello', 'contorno', 'battito', 'chiusura']) {
    es.addEventListener(tipo, (evento) => { if (sorgente === es) suMessaggioDelServer(tipo, evento); });
  }
  // La riconnessione la governa questo modulo (non il browser): cosi' lo stato scritto e
  // il tempo trascorso sono sempre quelli veri.
  es.addEventListener('error', () => { if (sorgente === es) perso('errore di connessione'); });
}

export function avviaCanale() {
  S.canale = statoCanale();
  document.addEventListener('click', bloccaInvio, true);
  document.addEventListener('submit', bloccaInvio, true);
  osservaDOM();
  marca();
  setInterval(() => { aggiornaAnagrafe(); disegnaChip(); if (!permetteInvio()) marca(); }, 1000);
  connetti();
}

// Lo stato del canale non e' disponibile se la pagina e' ferma: alla riapertura della scheda
// si controlla subito, senza aspettare il prossimo giro.
document.addEventListener('visibilitychange', () => { if (!document.hidden) programmaMarca(); });
