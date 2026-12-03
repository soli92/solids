// Comandi: azioni, conferma, interruttori (voce, mascotte) e canale vocale.

import { S } from '/vista/stato.js';
import { $, elemento, eta, chiama, fraseErrore } from '/vista/util.js';
import { azzeraEsito, esito } from '/vista/annunci.js';
import { riempi } from '/vista/riconcilia.js';

const SFONDO = ['.salta', 'header', 'main', 'footer', '#dati-stantii'];

function frasePerConferma(azione, esitoServer) {
  // La conseguenza arriva dal server; il nome del comando la completa, perche' «cambia lo
  // status di una pagina» detto da solo non dice di quale operazione si parla. I
  // backtick del testo sorgente non si pronunciano: diventano virgolette.
  const testo = String(esitoServer.conseguenza).replace(/`([^`]*)`/g, '«$1»');
  return `«${azione.nome}»: ${testo}`;
}

function mostraConferma(azione, esitoServer) {
  S.inSospeso = azione;
  $('conferma-titolo').textContent = `Conferma: ${azione.nome}`;
  // Con un argomento il testo dice l'argomento al posto del nome, che resta nel titolo (e nel nome accessibile
  // del dialogo): misurato a zoom 400 % (320x225), nome e argomento insieme non stanno senza scorrere.
  $('conferma-testo').textContent = azione.argomentoInviato
    ? `${String(esitoServer.conseguenza).replace(/`([^`]*)`/g, '«$1»')} Argomento: «${azione.argomentoInviato}».`
    : frasePerConferma(azione, esitoServer);
  // Classe di conferma (TSK-1267): il dialogo di un comando non classificato porta il colore di
  // pericolo (DECISIONI I8). Il testo dice gia' la differenza: il colore la rinforza.
  $('conferma').dataset.classe = azione.classe || '';
  $('conferma-si').setAttribute('aria-label', `Procedi con ${azione.nome}`);
  $('conferma-no').setAttribute('aria-label', `Annulla ${azione.nome}`);
  $('conferma').hidden = false;
  for (const sel of SFONDO) document.querySelectorAll(sel).forEach((e) => { e.inert = true; });
  // Il focus parte da «Annulla»: l'azione difficile da annullare non deve essere quella
  // che un Invio istintivo conferma. Il dialogo si legge UNA volta, dal suo nome e dalla
  // sua descrizione: niente annuncio duplicato in una regione live.
  $('conferma-no').focus();
}

export function nascondiConferma({ tornaAlComando = true } = {}) {
  S.inSospeso = null;
  $('conferma').hidden = true;
  for (const sel of SFONDO) document.querySelectorAll(sel).forEach((e) => { e.inert = false; });
  if (tornaAlComando && S.innesco && S.innesco.isConnected) S.innesco.focus();
}

export function annullaConferma() {
  nascondiConferma();
  esito('Azione annullata.');
}

// La risposta dell'invio e lo stato «in lavorazione» del canale arrivano in un ordine che
// nessuno controlla. `S.invio` tiene il nome del comando in volo, cosi' chi arriva per primo
// (anche il canale: vedi `turno.js`) dice QUALE comando e' partito, e chi arriva dopo non lo ripete.
export const fraseAvviato = (nome, inLavorazione) =>
  `Avviato: ${nome}${inLavorazione ? ' — la factory sta lavorando' : ''}. ` +
  'Il risultato comparirà in «Lavoro in corso», in alto nella pagina; ' +
  'ti avviso qui quando il lavoro è concluso.';

export function dichiaraAvvio(invio, inLavorazione) {
  if (invio.detto) return;
  invio.detto = true;
  azzeraEsito();
  esito(fraseAvviato(invio.nome, inLavorazione));
}

// ── Argomento del comando (TSK-1253 D2, dal catalogo di TSK-1266) ─────────────────────────
// Il catalogo dichiara per ogni comando `argomento` ({nome, descrizione}) e `obbligatorio`. Il
// campo ha un'etichetta visibile (3.3.2); un obbligatorio vuoto non parte: il messaggio sta sotto
// il campo, legato con `aria-describedby` (3.3.1), e il fuoco va nel campo. Il server rifiuta
// comunque (`argomento-mancante`): il controllo qui risparmia solo il giro.
const idSicuro = (testo) => String(testo).replace(/\W+/g, '');

// Il DOM si riconcilia per posizione e il renderer ridisegna a ogni lettura: valore ed errore di ogni
// campo stanno qui, per id del campo, e il renderer li riproduce. Altrimenti un errore sparirebbe al
// ridisegno successivo e, filtrando l'elenco, il testo scritto passerebbe al campo di un altro comando.
const valori = new Map();
const errori = new Map();

export function campoArgomento(azione, prefisso) {
  const base = `${prefisso}-${idSicuro(azione.direttiva)}`;
  const blocco = elemento('div', null, 'argomento');
  const etichetta = elemento('label', null);
  etichetta.htmlFor = `${base}-arg`;
  // In parole (F6 del critico): «Argomento», poi il nome dichiarato dal comando con le alternative lette «o».
  etichetta.append(`Argomento: ${String(azione.argomento.nome).replace(/\s*\|\s*/g, ' o ')}`,
    elemento('span', azione.obbligatorio ? ' (obbligatorio)' : ' (facoltativo)', 'argomento-obbligo'));
  const campo = document.createElement('input');
  campo.type = 'text';
  campo.id = `${base}-arg`;
  campo.autocomplete = 'off';
  campo.spellcheck = false;
  campo.dataset.argomento = azione.direttiva;
  if (azione.obbligatorio) campo.required = true;
  // L'aiuto e' la sintassi del comando: tutto quello che dichiara (anche le parti facoltative) va in questo campo.
  const aiuto = elemento('p', null, 'argomento-aiuto');
  aiuto.append('Sintassi: ', elemento('code', azione.argomento.descrizione),
    '. Scrivi tutto in questo campo, separato da spazi.');
  aiuto.id = `${base}-aiuto`;
  const errore = elemento('p', '', 'argomento-errore ragione');
  errore.id = `${base}-errore`;
  errore.hidden = true;
  campo.setAttribute('aria-describedby', aiuto.id);
  const messaggio = errori.get(campo.id);
  if (messaggio) {
    errore.textContent = messaggio;
    errore.hidden = false;
    campo.setAttribute('aria-invalid', 'true');
    campo.setAttribute('aria-describedby', `${errore.id} ${aiuto.id}`);
  }
  blocco.append(etichetta, campo, aiuto, errore);
  return blocco;
}

// Dopo `riempi`: ogni campo riprende il SUO valore (la proprieta' `value` sopravvive al nodo riusato,
// che puo' ora appartenere a un altro comando).
export function ripristinaArgomenti(radice) {
  radice.querySelectorAll('input[data-argomento]').forEach((campo) => {
    const v = valori.get(campo.id) || '';
    if (campo.value !== v) campo.value = v;
  });
}

export function ricordaArgomento(evento) {
  const campo = evento.target;
  if (!campo.matches || !campo.matches('input[data-argomento]')) return;
  valori.set(campo.id, campo.value);
  if (errori.has(campo.id) && campo.value.trim()) segnaErrore(campo, '');
}

function segnaErrore(campo, messaggio) {
  const errore = campo && document.getElementById(campo.id.replace(/-arg$/, '-errore'));
  if (!campo || !errore) return;
  if (messaggio) errori.set(campo.id, messaggio); else errori.delete(campo.id);
  const aiuto = campo.id.replace(/-arg$/, '-aiuto');
  if (messaggio) {
    errore.textContent = messaggio;
    errore.hidden = false;
    campo.setAttribute('aria-invalid', 'true');
    campo.setAttribute('aria-describedby', `${errore.id} ${aiuto}`);
  } else {
    errore.hidden = true;
    campo.removeAttribute('aria-invalid');
    campo.setAttribute('aria-describedby', aiuto);
  }
}

// Avvio da un pulsante di comando (in evidenza o in «Tutti i comandi»): legge il campo della stessa
// cella, controlla l'obbligatorio, poi `esegui`. Ritorna false se non e' partito niente.
export function avviaDalPulsante(azione, bottone) {
  const cella = bottone.closest('[data-cella-comando]');
  const campo = cella ? cella.querySelector('input[data-argomento]') : null;
  const argomento = campo ? campo.value.trim() : '';
  if (azione.obbligatorio && !argomento) {
    const frase = `Scrivi l'argomento: ${azione.nome} non parte senza.`;
    segnaErrore(campo, frase);
    // Una sola volta, vicino al campo (F1 del critico): il fuoco va nel campo, che ha l'errore come descrizione,
    // e il messaggio si porta in vista anche dentro un pannello che scorre. Niente copia nel log dei comandi.
    if (campo) {
      campo.focus({ preventScroll: true });
      const errore = document.getElementById(campo.id.replace(/-arg$/, '-errore'));
      (errore || campo).scrollIntoView({ block: 'nearest' });
    }
    return false;
  }
  segnaErrore(campo, '');
  S.innesco = bottone;
  esegui(azione, false, argomento);
  return true;
}

export function invioNelCampo(evento) {
  if (evento.key !== 'Enter' || !evento.target.matches('input[data-argomento]')) return;
  evento.preventDefault();
  const cella = evento.target.closest('[data-cella-comando]');
  const b = cella && cella.querySelector('button[data-direttiva]');
  if (b) b.click();
}

export async function esegui(azione, conferma, argomento = '') {
  const invio = { nome: azione.nome, detto: false };
  S.invio = invio;
  const chiudi = () => { if (S.invio === invio) S.invio = null; };
  const testo = argomento ? `${azione.direttiva} ${argomento}` : azione.direttiva;
  let risposta;
  try {
    risposta = await chiama('/api/invia', { testo, conferma });
  } catch (problema) {
    chiudi();
    if ($('conferma').hidden === false) nascondiConferma();
    esito(fraseErrore(problema, `«${azione.nome}»`), true);
    return;
  }
  const { codice, esito: esitoServer } = risposta;
  chiudi();
  if (esitoServer.stato === 'conferma-richiesta') return mostraConferma({ ...azione, argomentoInviato: argomento }, esitoServer);
  nascondiConferma();
  S.appenaAvviato = esitoServer.stato === 'avviato';
  if (esitoServer.stato === 'avviato') {
    dichiaraAvvio(invio, false);
  } else {
    const messaggi = {
      'non-disponibile': `Comandi non disponibili: ${esitoServer.ragione}`,
      'occupato': `Non posso avviarlo adesso: ${esitoServer.ragione}`,
      'argomento-mancante': `Manca l'argomento: ${esitoServer.ragione}`,
    };
    if (esitoServer.stato === 'in-coda') {
      // Non e' un errore: l'azione e' accettata e parte quando finisce quella in corso (TSK-1240).
      esito(`«${azione.nome}» è in coda (posizione ${esitoServer.posizione}): parte quando finisce l'azione in corso.`, false);
    } else {
      esito(messaggi[esitoServer.stato] || `Esito ${codice}: ${esitoServer.stato}`, true);
    }
  }
  S.aggiorna();
}

// La verifica dei comandi ha una scadenza (TSK-1263). Prima «Verifica del runtime in corso…»
// restava per sempre se lo stato non arrivava: una promessa senza esito, e con una parola di
// gergo. Ora: l'esito arriva con lo stato; se la lettura fallisce prima, o non arriva entro
// la scadenza, la nota dice «non verificabili» e perché. Il primo stato che arriva la sostituisce.
export const SCADENZA_VERIFICA_MS = 10000;
let comandiVerificati = false;

export function comandiNonVerificabili(ragione) {
  if (comandiVerificati) return;
  const nota = $('scrittura-stato');
  const r = String(ragione);
  nota.textContent = `Comandi non verificabili: ${r.charAt(0).toLowerCase()}${r.slice(1)}`;
  nota.dataset.esito = 'non-verificabile';
}

export function avviaScadenzaVerifica(ms = SCADENZA_VERIFICA_MS) {
  setTimeout(() => comandiNonVerificabili(
    `nessuna risposta dalla plancia in ${ms / 1000} s. Riprovo da solo.`), ms);
}

export function renderComandi(scrittura, concorrenza) {
  const nota = $('scrittura-stato');
  comandiVerificati = true;
  delete nota.dataset.esito;
  nota.className = 'sezione-nota';
  const inCoda = (scrittura.coda || []).filter((a) => a.stato === 'in coda').length;
  nota.textContent = scrittura.scrittura_disponibile
    ? (scrittura.turno_in_corso
        ? `Un'azione è in corso${inCoda ? `, ${inCoda} in coda` : ''}. Puoi avviarne altre: vanno in coda e partono in ordine di arrivo.`
        : 'Coda vuota: i comandi si possono avviare.')
    : `Comandi non disponibili — ${scrittura.ragione_indisponibile}`;
  renderCoda(scrittura.coda || []);

  // In evidenza solo i comandi che il server marca (`in_evidenza`, DECISIONI I7): gli altri stanno in
  // «Tutti i comandi» e nella tavolozza. Un server senza il campo (versione precedente) li mostra tutti.
  const inEvidenza = scrittura.azioni.filter((a) => a.in_evidenza !== false);
  S.azioniCorrenti = new Map(inEvidenza.map((a) => [a.direttiva, a]));
  // Un'azione in corso non blocca piu' i comandi: le nuove vanno in coda (TSK-1240).
  const bloccati = !scrittura.scrittura_disponibile;
  riempi($('azioni'), (contenitore) => {
    for (const azione of inEvidenza) {
      const cella = elemento('div', null, 'comando');
      cella.dataset.cellaComando = '';
      cella.dataset.classe = azione.classe || '';
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.direttiva = azione.direttiva;
      b.append(elemento('span', azione.nome));
      // Il nome accessibile e' il testo visibile e basta («Controllo di salute»): la
      // descrizione e il motivo di un eventuale blocco si leggono dopo, come descrizione.
      const pastiglia = pastigliaClasse(azione);
      if (pastiglia) b.append(pastiglia);
      const idDescrizione = `descrizione-${azione.direttiva.replace(/\W+/g, '')}`;
      b.setAttribute('aria-describedby', bloccati ? `${idDescrizione} scrittura-stato` : idDescrizione);
      // `aria-disabled` e non `disabled`: un pulsante disabilitato esce dall'ordine di
      // tabulazione e il fuoco che ci stava sopra va a `body`. Cosi' resta dov'e' e,
      // se lo si preme, la pagina dice perche' non succede nulla.
      if (bloccati) b.setAttribute('aria-disabled', 'true');
      const descrizione = elemento('p', `${conPunto(azione.descrizione)} ${fraseClasse(azione)}`, 'comando-descrizione');
      descrizione.id = idDescrizione;
      cella.append(b, descrizione);
      if (azione.argomento) cella.append(campoArgomento(azione, 'ev'));
      contenitore.append(cella);
    }
  });
  ripristinaArgomenti($('azioni'));

  const avviso = $('concorrenza');
  if (concorrenza && concorrenza.avvertenza) {
    avviso.textContent = `${concorrenza.avvertenza} Osservato ${eta(concorrenza.eta_osservazione_s)}.`;
    avviso.hidden = false;
  } else {
    avviso.hidden = true;
  }
}

// Le descrizioni del catalogo non sempre finiscono col punto: lo si aggiunge prima della frase della classe.
export const conPunto = (testo) => (/[.!?…]$/.test(String(testo).trim()) ? String(testo).trim() : `${String(testo).trim()}.`);

// Classe di conferma (TSK-1267): la pastiglia per chi vede, la frase per tutti.
export function fraseClasse(azione) {
  if (azione.classe === 'solo-lettura') return 'Solo lettura: parte subito.';
  if (azione.classe === 'non-classificato') return 'Non classificato: la plancia non sa cosa modifica. Chiede una conferma prima di partire.';
  return 'Chiede una conferma prima di partire.';
}

export function pastigliaClasse(azione) {
  if (!azione.difficile_da_annullare) return null;
  const nc = azione.classe === 'non-classificato';
  const p = elemento('span', nc ? 'non classificato' : 'conferma', `pastiglia pastiglia-${nc ? 'pericolo' : 'conferma'}`);
  p.setAttribute('aria-hidden', 'true');
  return p;
}

// Stato per azione (TSK-1240), nel pannello fisso della Panoramica (TSK-1253 D6, DECISIONI I6): le ultime
// concluse, quella in corso e la coda. Ogni stato e' una parola con il segno unico di TSK-1254 (simbolo e bordo
// rinforzano, non sostituiscono la parola). Gli annunci restano nel log dei comandi (`#esito-comando`).
const SEGNO = { 'in coda': 'spenta', 'in corso': 'in_lettura', 'fatta': 'letta', 'errore': 'guasta' };
const PAROLA = { 'in coda': 'In coda', 'in corso': 'In corso', 'fatta': 'Concluso', 'errore': 'Errore' };

function renderCoda(coda) {
  const lista = $('coda-azioni');
  const vuota = $('coda-vuota');
  lista.hidden = coda.length === 0;
  vuota.hidden = coda.length > 0;
  riempi(lista, (contenitore) => {
    for (const a of coda) {
      const voce = elemento('li', null, `coda-voce coda-${a.stato.replace(/\W+/g, '-')}`);
      voce.dataset.stato = a.stato;
      const segno = elemento('span', PAROLA[a.stato] || a.stato, 'segno-stato');
      segno.dataset.stato = SEGNO[a.stato] || 'spenta';
      // Eta' dell'invio, non l'ora (regola della plancia: un orario costringe a sapere che ora e'). Si aggiorna a
      // ogni ridisegno.
      if (a.inviato_a) voce.append(elemento('span', `inviato ${eta(Math.max(0, Date.now() / 1000 - a.inviato_a))}`, 'coda-ora'));
      voce.append(elemento('code', a.direttiva), ' ', segno);
      if (a.errore) voce.append(elemento('span', `Perché: ${a.errore}`, 'coda-ragione'));
      contenitore.append(voce);
    }
  });
}

// Etichetta STATICA + `aria-pressed` (o `aria-checked` per un `role="switch"`, le Impostazioni di TSK-1252)
// + una pastiglia che dice lo stato a chi vede.
// Cambiare etichetta e `aria-pressed` insieme e' un antipattern noto: lo screen reader
// legge «Disattiva il canale vocale, premuto» e chi ascolta non sa piu' se e' acceso.
export function interruttore(elementoBottone, etichetta, acceso, parolaOn, parolaOff) {
  // La pastiglia e' `aria-hidden`: lo stato lo dice gia' `aria-pressed`, e lasciarla
  // leggere produceva il nome accessibile «Canale vocalespento» — due informazioni
  // attaccate, una delle quali gia' ridondante. Per chi vede resta, perche' `aria-pressed`
  // non si vede.
  const pastiglia = elemento('span', acceso ? parolaOn : parolaOff, 'pastiglia');
  pastiglia.setAttribute('aria-hidden', 'true');
  elementoBottone.replaceChildren(elemento('span', etichetta), pastiglia);
  const stato = elementoBottone.getAttribute('role') === 'switch' ? 'aria-checked' : 'aria-pressed';
  elementoBottone.setAttribute(stato, String(acceso));
}

// Lo stato di un interruttore, qualunque dei due attributi porti.
export function acceso(elementoBottone) {
  return (elementoBottone.getAttribute('aria-checked') ?? elementoBottone.getAttribute('aria-pressed')) === 'true';
}

export function renderVoce(voce) {
  const b = $('voce-toggle');
  const bloccato = !voce.disponibile && !voce.attivo;
  interruttore(b, 'Canale vocale', voce.attivo, 'attivo', bloccato ? 'non disponibile' : 'spento');
  // Come per i comandi: `aria-disabled` lascia il pulsante nell'ordine di Tab, e il motivo
  // (la nota qui sotto) e' collegato come descrizione, non solo vicino.
  if (bloccato || S.voceInVolo) b.setAttribute('aria-disabled', 'true');
  else b.removeAttribute('aria-disabled');
  b.setAttribute('aria-describedby', 'voce-stato');

  const nota = $('voce-stato');
  if (!voce.disponibile && !voce.attivo) {
    nota.className = 'sezione-nota ragione';
    nota.textContent = `Il canale vocale non è disponibile: ${voce.ragione}.`;
  } else if (voce.attivo) {
    nota.className = 'sezione-nota';
    nota.textContent = `Voce ${voce.voce}: ${voce.pronunciati} frasi lette ad alta voce. ` +
      `I file prodotti non vengono mai letti (${voce.artefatti_non_pronunciati} finora).`;
  } else {
    nota.className = 'sezione-nota';
    nota.textContent = 'Il canale vocale legge ad alta voce le stesse frasi dello schermo. I file prodotti non vengono mai letti.';
  }
}
