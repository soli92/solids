// Utilita' della vista: accesso al DOM, formattazione dell'eta', chiamate POST e frasi d'errore.

import { S } from '/vista/stato.js';

export const $ = (id) => document.getElementById(id);

export function elemento(tag, testo, classe) {
  const el = document.createElement(tag);
  if (testo !== undefined && testo !== null) el.textContent = String(testo);
  if (classe) el.className = classe;
  return el;
}

export function eta(secondi) {
  if (secondi === null || secondi === undefined) return 'mai';
  if (secondi < 60) return `${Math.round(secondi)} s fa`;
  if (secondi < 3600) return `${Math.round(secondi / 60)} min fa`;
  return `${Math.round(secondi / 3600)} h fa`;
}

// Un'eta' viva: porta con se' l'eta' al momento della lettura e il prefisso, e un unico
// timer la tiene vera fra un aggiornamento e l'altro. Un'ora di orologio («14:05:34»
// ) costringe a sapere che ora e' adesso; «letto 12 s fa» no.
export function elementoEta(prefisso, secondi, classe = 'eta') {
  const el = elemento('span', `${prefisso} ${eta(secondi)}`, classe);
  el.dataset.etaBase = String(Math.round(secondi));
  el.dataset.prefisso = prefisso;
  return el;
}

export function ticchettio() {
  if (S.ricevutoMs === null) return;
  const trascorso = (Date.now() - S.ricevutoMs) / 1000;
  document.querySelectorAll('[data-eta-base]').forEach((el) => {
    const testo = `${el.dataset.prefisso} ${eta(Number(el.dataset.etaBase) + trascorso)}`;
    if (el.textContent !== testo) el.textContent = testo;
  });
}

// Un guasto di rete e un errore del servizio sono due cose diverse con due rimedi
// diversi, e a chi legge serve la frase, non il nome dell'eccezione.
export class ErroreDiComunicazione extends Error {
  constructor(tipo, codice) { super(tipo); this.tipo = tipo; this.codice = codice; }
}

export async function chiama(percorso, corpo) {
  // A canale non connesso nessun comando parte: la plancia non sa se la sessione e' ancora
  // quella che ha mostrato i comandi (vedi `vista/canale.js`).
  if (S.canale && S.canale.connesso === false) throw new ErroreDiComunicazione('canale');
  let risposta;
  try {
    risposta = await fetch(percorso, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(corpo),
    });
  } catch (problema) {
    console.error('[plancia]', problema);
    throw new ErroreDiComunicazione('rete');
  }
  let esito = null;
  try { esito = await risposta.json(); } catch { /* corpo non JSON: vale il codice */ }
  if (esito === null || (risposta.status >= 500)) {
    throw new ErroreDiComunicazione('servizio', risposta.status);
  }
  return { codice: risposta.status, esito };
}

export function fraseErrore(problema, cosa) {
  if (problema instanceof ErroreDiComunicazione && problema.tipo === 'canale') {
    return `Il canale degli aggiornamenti non è connesso: ${cosa} non è stato inviato. Riprova quando il canale torna.`;
  }
  if (problema instanceof ErroreDiComunicazione && problema.tipo === 'rete') {
    return `Non riesco a raggiungere la plancia: ${cosa} potrebbe non essere partito. ` +
           'Controlla la connessione e riprova.';
  }
  if (problema instanceof ErroreDiComunicazione) {
    return `Il servizio ha risposto con un errore (${problema.codice}): ${cosa} non è stato eseguito. ` +
           'Riprova fra poco.';
  }
  console.error('[plancia]', problema);
  return `Si è verificato un errore imprevisto: ${cosa} potrebbe non essere stato eseguito. Ricarica la pagina.`;
}
