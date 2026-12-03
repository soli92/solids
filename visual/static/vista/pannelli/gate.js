// Pannello «Serve qualcuno?»: il gate umano, letto dallo snapshot del canale in memoria.
//
// La fonte e' `turn` di `/api/state` (`VisualChannel.snapshot()`: campi `question` e `phase`),
// non dagli eventi su disco: il gate non vi lascia traccia. Per questo lo stato del gate vive in memoria
// nella plancia e si perde al riavvio, e la plancia non vede le domande di una sessione
// indipendente. Entrambi i limiti sono scritti nel pannello in ogni stato.
//
// La plancia non scrive: «Sì» e «No» sono una risposta passata dalla rotta `/api/rispondi`,
// cioe' una submit() al runtime. Non esiste una scorciatoia che chiuda il gate da qui.

import { S } from '/vista/stato.js';
import { $, elemento, chiama, fraseErrore } from '/vista/util.js';
import { annuncia } from '/vista/annunci.js';
import { riempi } from '/vista/riconcilia.js';
import { sottotitolo } from '/vista/sottotitolo.js';

export const id = 'gate';

const LIMITE_SESSIONE = 'La plancia non vede i gate di una sessione indipendente: le domande compaiono nel terminale.';
const LIMITE_MEMORIA = 'Lo stato del gate vive in memoria nella plancia e si perde al riavvio della plancia.';
const RISPOSTE = ['Sì', 'No'];

// Cio' che il pannello ricorda fra una lettura e l'altra: la risposta appena inviata. Dopo
// `answer_question` la lettura non porta piu' la domanda, e senza questa memoria l'esito
// sparirebbe al primo aggiornamento lasciando «Nessun gate in attesa» al suo posto.
const memoria = { esito: null, ultimo: null, inVolo: false, ultimaLettura: null, costiPendenti: 0 };

// Gli avvisi di costo non ancora presi in carico: stanno nelle letture delle soglie di costo, non nel canale
// del gate. Un avviso non preso in carico e' qualcosa che aspetta qualcuno, quindi va per primo.
function costiPendenti(stato) {
  for (const p of (stato && stato.panels) || []) {
    if (p.key !== 'cost_alert') continue;
    const l = (p.readings || []).find((r) => r.key === 'cost_alert.pending' && r.available);
    return l ? Number(l.value) || 0 : 0;
  }
  return 0;
}

/**
 * Aggancio unico della lettura del canale: tutto il pannello legge da qui. Un client del
 * canale push puo' sostituire la sorgente restituendo la stessa forma
 * `{ disponibile, ragione, domanda, scrittura }` senza toccare il disegno.
 */
export function leggiCanale(stato) {
  const turno = stato && stato.turn;
  if (!turno || typeof turno !== 'object' || typeof turno.phase !== 'string') {
    return { disponibile: false, ragione: 'canale non disponibile', domanda: null, scrittura: false };
  }
  if (S.staleAttivo) {
    return { disponibile: false, ragione: 'canale non disponibile', domanda: null, scrittura: false };
  }
  const scrittura = !(stato.scrittura && stato.scrittura.scrittura_disponibile === false);
  return { disponibile: true, ragione: null, domanda: turno.question || null, scrittura };
}

export function monta(contenitore) {
  contenitore.innerHTML = '';
  const sezione = document.createElement('section');
  sezione.className = 'sezione gate';
  sezione.setAttribute('aria-labelledby', 't-gate');
  const testa = elemento('div', null, 'sezione-testa');
  const titolo = elemento('h2', 'Serve qualcuno?');
  titolo.id = 't-gate';
  titolo.tabIndex = -1;
  testa.append(titolo, sottotitolo(titolo, 'st-gate',
    'La domanda che aspetta un Sì o un No da questa plancia. Non vede le altre sessioni.', sezione));
  const corpo = elemento('div', null, 'scheda');
  corpo.id = 'gate-corpo';
  sezione.append(testa, corpo);
  const viva = elemento('p', null, 'solo-lettori');
  viva.id = 'live-gate';
  viva.setAttribute('role', 'status');
  viva.setAttribute('aria-live', 'polite');
  contenitore.append(sezione, viva);

  corpo.addEventListener('click', (evento) => {
    const b = evento.target.closest('[data-risp]');
    if (b) rispondi(b);
  });

  // Una lettura fallita non arriva ai pannelli (il ciclo li rende solo con uno stato valido),
  // ma accende il banner dei dati stantii: il pannello lo osserva e si riallinea, cosi' non
  // continua a mostrare una domanda che non puo' piu' dire se e' ancora in attesa. Punto di
  // aggancio: quando il canale push avra' un proprio stato di caduta, chiamera' `ridisegna`.
  const banner = $('dati-stantii');
  if (banner) {
    new MutationObserver(() => {
      if (memoria.ultimaLettura) memoria.ultimaLettura = { ...memoria.ultimaLettura, ...caduta() };
      ridisegna();
    }).observe(banner, { attributes: true, attributeFilter: ['hidden'] });
  }
}

async function rispondi(bottone) {
  if (bottone.getAttribute('aria-disabled') === 'true' || memoria.inVolo) return;
  const voce = bottone.dataset.risp;
  const domanda = memoria.ultimo && memoria.ultimo.domanda;
  memoria.inVolo = true;
  let risposta;
  try {
    risposta = await chiama('/api/rispondi', { testo: voce });
  } catch (problema) {
    memoria.inVolo = false;
    memoria.esito = { errore: fraseErrore(problema, `la risposta «${voce}»`), domanda };
    ridisegna();
    return;
  }
  memoria.inVolo = false;
  const ok = risposta.esito.stato === 'avviato';
  memoria.esito = ok
    ? { voce, domanda, assenteVista: false }
    : { errore: `Risposta rifiutata: ${risposta.esito.ragione || risposta.esito.stato}`, domanda };
  if (ok) S.domandaRisposta = domanda;
  ridisegna();
  if (ok) {
    const frase = `Risposta «${voce}» inviata come submit(): la domanda non è più in attesa da questa plancia.`;
    annuncia(frase, 'live-gate');
    const esito = $('gate-esito');
    if (esito) esito.focus();
    S.aggiorna();
  }
}

// Lo stato di caduta in lettura: dal banner dei dati stantii (`S.staleAttivo`).
function caduta() {
  return S.staleAttivo
    ? { disponibile: false, ragione: 'canale non disponibile', domanda: null, scrittura: false }
    : { disponibile: true, ragione: null, domanda: memoria.ultimo ? memoria.ultimo.domanda : null,
        scrittura: memoria.ultimo ? memoria.ultimo.scrittura : true };
}

function ridisegna() {
  if (memoria.ultimaLettura) disegna(memoria.ultimaLettura);
}

export function renderizza(stato) {
  const lettura = leggiCanale(stato);
  // Un esito si scioglie solo quando una domanda NUOVA compare: se la stessa domanda e'
  // ancora nella lettura dopo l'invio, e' la lettura che non ha ancora raggiunto l'invio.
  const e = memoria.esito;
  if (e && e.voce) {
    if (!lettura.domanda) e.assenteVista = true;
    else if (lettura.domanda !== e.domanda || e.assenteVista) memoria.esito = null;
  } else if (e && e.errore && lettura.domanda !== e.domanda) {
    memoria.esito = null;
  }
  memoria.ultimo = lettura;
  memoria.ultimaLettura = lettura;
  memoria.costiPendenti = costiPendenti(stato);
  disegna(lettura);
}

function disegna(lettura) {
  const corpo = $('gate-corpo');
  if (!corpo) return;
  riempi(corpo, (box) => {
    const e = memoria.esito;
    if (memoria.costiPendenti > 0) {
      const n = memoria.costiPendenti;
      const riga = elemento('p', `${n === 1 ? '1 avviso di costo non preso in carico' : `${n} avvisi di costo non presi in carico`}. `, 'valore');
      riga.dataset.costi = String(n);
      const a = elemento('a', 'Apri i costi');
      a.href = '#costi';
      riga.append(a);
      box.append(riga);
    }
    if (!lettura.disponibile) {
      box.append(elemento('p', `Non osservabile: ${lettura.ragione}. La plancia non può dire ` +
        'se c’è una domanda in attesa.', 'ragione'));
    } else if (e && e.voce && (!lettura.domanda || lettura.domanda === e.domanda)) {
      const p = elemento('p', `Risposta «${e.voce}» inviata come submit(): ` +
        'la domanda non è più in attesa da questa plancia');
      p.id = 'gate-esito';
      p.tabIndex = -1;
      box.append(p);
    } else if (lettura.domanda) {
      box.append(elemento('p', `Domanda: ${lettura.domanda}`, 'valore'));
      const riga = elemento('div', null, 'risposta-riga');
      for (const voce of RISPOSTE) {
        const b = elemento('button', voce);
        b.type = 'button';
        b.dataset.risp = voce;
        if (!lettura.scrittura) b.setAttribute('aria-disabled', 'true');
        riga.append(b);
      }
      box.append(riga);
      if (!lettura.scrittura) {
        box.append(elemento('p', 'Non posso rispondere da qui: canale non disponibile.', 'ragione'));
      }
      if (e && e.errore) {
        const p = elemento('p', e.errore, 'ragione');
        p.setAttribute('role', 'alert');
        box.append(p);
      }
    } else {
      box.append(elemento('p', 'Nessun gate in attesa.', 'attesa'));
      // A vuoto basta una riga: i due limiti restano, ma dietro un dettaglio (non occupano la prima schermata).
      const det = elemento('details', null, 'gate-limiti');
      det.append(elemento('summary', 'Cosa la plancia non vede'),
        elemento('p', LIMITE_SESSIONE, 'eta'), elemento('p', LIMITE_MEMORIA, 'eta'));
      box.append(det);
      return;
    }
    box.append(elemento('p', LIMITE_SESSIONE, 'eta'), elemento('p', LIMITE_MEMORIA, 'eta'));
  });
  $('pannello-gate').dataset.pronto = 'true';
}
