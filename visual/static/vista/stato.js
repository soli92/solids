// Stato condiviso della vista: l'unico posto dove vivono le variabili che attraversano
// i moduli. Un modulo ES non puo' riassegnare un `let` importato, quindi il valore sta
// in un oggetto e ognuno lo legge e lo scrive per nome.

export const INTERVALLO_MS = 5000;

export const S = {
  ultimaFase: null,
  ultimeAssenti: '',
  ultimaDomanda: null,
  domandaRisposta: null,  // la domanda a cui questa plancia ha gia' risposto dal gate: il modulo non la riapre
  inSospeso: null,
  mascotte: null,
  appenaAvviato: false,
  innesco: null,          // il comando che ha aperto la conferma: li' si torna chiudendola
  staleAttivo: false,
  ricevutoMs: null,       // quando e' arrivata l'ultima lettura riuscita
  voceInVolo: false,
  azioniCorrenti: new Map(),
  ultimoPayload: null,    // l'ultimo stato letto: un pannello montato in ritardo parte da qui
  aggiorna: () => {},     // lo imposta il ciclo; chi deve chiedere una lettura passa da qui
};
