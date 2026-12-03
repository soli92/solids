// Le regioni live. Ogni transizione di stato passa da qui, senza spostare il focus, e
// annuncia solo i CAMBIAMENTI.

import { $, elemento } from '/vista/util.js';

// Due regioni live distinte: `annuncio` per le azioni (esito di un comando, un canale
// acceso o spento), `annuncio-fonti` per lo stato delle fonti e del collegamento. Con una
// sola, un annuncio sovrascriveva l'altro prima che fosse letto.
export function annuncia(messaggio, regione = 'annuncio', { flusso = false } = {}) {
  if (flusso) { annunciaRiassunto(messaggio, regione); return; }
  scrivi(regione, messaggio);
}

function scrivi(regione, messaggio) {
  const el = $(regione);
  if (el.textContent !== messaggio) el.textContent = messaggio;
}

// ── Annunci di un flusso ─────────────────────────────────────────────────────────────
// Lo stato delle fonti cambia a ogni lettura, e in una raffica (server appena riavviato:
// i riquadri passano da «in lettura» a «non osservabile» uno dopo l'altro) una regione live
// che annuncia ogni passo legge la stessa frase corretta venti volte. Per un FLUSSO vale
// una finestra: il primo annuncio esce subito; quelli che arrivano entro `FINESTRA_ANNUNCI_MS`
// si raccolgono e escono insieme alla fine della finestra, in un solo messaggio: l'ultimo
// stato, con il numero di variazioni. Un annuncio uguale a quello gia' scritto non conta.
// Chi agisce (esito di un comando, cambio di compartimento) non e' un flusso: parla subito.
export const FINESTRA_ANNUNCI_MS = 15000;

const flussi = new Map();   // regione -> { scrittoMs, inAttesa: [], timer }

// Quando cio' che era in attesa non e' piu' vero (la fonte e' tornata), si ritira: annunciarlo
// dopo sarebbe dire una cosa falsa.
export function ritiraInAttesa(regione) {
  const f = flussi.get(regione);
  if (f) f.inAttesa.length = 0;
}

function annunciaRiassunto(messaggio, regione) {
  const f = flussi.get(regione) || { scrittoMs: -Infinity, inAttesa: [], timer: null };
  flussi.set(regione, f);
  const adesso = Date.now();
  if (f.timer === null && adesso - f.scrittoMs >= FINESTRA_ANNUNCI_MS) {
    f.scrittoMs = adesso;
    scrivi(regione, messaggio);
    return;
  }
  if (f.inAttesa[f.inAttesa.length - 1] !== messaggio) f.inAttesa.push(messaggio);
  if (f.timer !== null) return;
  f.timer = setTimeout(() => {
    f.timer = null;
    const attesa = f.inAttesa.splice(0);
    const ultimo = attesa[attesa.length - 1];
    if (ultimo === undefined || ultimo === $(regione).textContent) return;
    f.scrittoMs = Date.now();
    scrivi(regione, attesa.length > 1
      ? `${ultimo} Riassunto: ${attesa.length} variazioni negli ultimi ${FINESTRA_ANNUNCI_MS / 1000} secondi.`
      : ultimo);
  }, Math.max(0, FINESTRA_ANNUNCI_MS - (adesso - f.scrittoMs)));
}

// Esito dei comandi e fine del turno: una regione `log` VISIBILE accanto ai comandi.
// Le voci si aggiungono (le ultime tre restano), cosi' un annuncio non cancella il
// precedente e chi ingrandisce la pagina lo vede dove ha premuto.
// Un comando che parte apre un esito nuovo: cio' che il registro diceva del lavoro
// precedente («si e' concluso») non deve restare in pagina come se fosse di questo.
export function azzeraEsito() {
  $('esito-comando').replaceChildren();
}

export function esito(messaggio, problema = false) {
  const log = $('esito-comando');
  const ultimo = log.lastElementChild;
  if (ultimo && ultimo.textContent === messaggio) return;
  log.append(elemento('p', messaggio, problema ? 'ragione' : null));
  while (log.children.length > 3) log.firstElementChild.remove();
}
