// Turno: il lavoro in corso, il modulo di risposta e gli annunci di fase.

import { STATI, statoFactory } from '/mascotte.js';
import { S } from '/vista/stato.js';
import { $, elemento, elementoEta } from '/vista/util.js';
import { esito } from '/vista/annunci.js';
import { dichiaraAvvio } from '/vista/comandi.js';
import { riempi } from '/vista/riconcilia.js';

export function renderTurno(turno, attesa) {
  riempi($('turno'), (box) => disegnaTurno(box, turno, attesa));
  aggiornaModuloEAnnunci(turno);
}

function disegnaTurno(box, turno, attesa) {
  if (turno.phase === 'inattivo') {
    box.append(elemento('p', 'Nessun lavoro in corso.', 'attesa'));
    box.append(elementoEta('Stato letto', 0));
  } else {
    box.append(elemento('p', STATI[statoFactory({ turn: turno })]?.testo || turno.phase, 'valore'));
    box.append(elementoEta('Stato letto', 0));

    if (turno.question) box.append(elemento('p', `Domanda: ${turno.question}`));
    if (turno.acknowledgment) box.append(elemento('p', turno.acknowledgment));

    // Gli adapter non-streaming non emettono avanzamenti: fra l'acknowledgment e la fine non arriva
    // alcun `Progress`. La plancia non puo' inventare un avanzamento che non le e' stato
    // comunicato, ma puo' dire da quanto attende e quanto manca — e «immobile» era
    // indistinguibile da «rotta».
    if (attesa) {
      const rimane = attesa.scade_fra_secondi;
      box.append(elemento('p',
        `In attesa da ${Math.round(attesa.da_secondi)} s — scade fra ${rimane} s.`,
        rimane < 30 ? 'ragione' : 'eta'));
      const barra = document.createElement('progress');
      barra.max = attesa.da_secondi + rimane;
      barra.value = attesa.da_secondi;
      barra.setAttribute('aria-label', `attesa della risposta, ${rimane} secondi alla scadenza`);
      box.append(barra);

      // Il dettaglio viene dal transcript della sessione figlia, non dal contratto: il
      // adapter non fa streaming e fra l'acknowledgment e la fine non arriva nulla.
      // Senza questo la sezione resta su una riga sola per minuti.
      const azioni = attesa.attivita || [];
      if (azioni.length) {
        box.append(elemento('p', `Sta facendo — ${azioni.length} azioni finora`, 'etichetta'));
        const lista = document.createElement('ol');
        lista.className = 'azioni-turno';
        lista.setAttribute('aria-label', 'azioni svolte finora');
        for (const azione of azioni) {
          const voce = document.createElement('li');
          voce.append(elemento('span', azione.strumento, 'strumento'));
          if (azione.su) voce.append(elemento('span', azione.su));
          lista.append(voce);
        }
        box.append(lista);
      } else {
        box.append(elemento('p',
          'Nessuna azione ancora visibile: la sessione non ha ancora registrato il suo lavoro.',
          'eta'));
      }
    }

    if (turno.progress) {
      const barra = document.createElement('progress');
      if (!turno.progress.indeterminate) { barra.max = 1; barra.value = turno.progress.pct; }
      barra.setAttribute('aria-label', turno.progress.text || 'avanzamento');
      box.append(elemento('p', turno.progress.text || 'in corso'), barra);
    }
    if (turno.summary) box.append(elemento('p', turno.summary));
    if (turno.error) box.append(elemento('p', `Errore: ${turno.error}`, 'ragione'));
    if (turno.artifact_count) {
      box.append(elemento('p',
        `${turno.artifact_count} file prodotti — mostrati solo qui, mai letti ad alta voce.`, 'eta'));
    }
  }
}

function aggiornaModuloEAnnunci(turno) {

  // Il modulo NON dipende da `turno.question`: nessuno dei sei adapter emette mai quel
  // tipo, e una domanda dell'agente («Palla a te: approvi Wave 1?») arriva dentro la
  // sintesi, con il turno che si chiude normalmente. Legare il modulo al `Question`
  // mandava la domanda in un vicolo cieco.
  const modulo = $('risposta');
  const concluso = turno.phase === 'concluso' || turno.phase === 'errore';
  modulo.hidden = !(turno.question || concluso);

  // Dopo «Sì»/«No» dal gate la lettura puo' portare ancora la stessa domanda: il modulo per quella
  // domanda non invia piu' nulla, e lo dice. Una domanda diversa lo riattiva.
  const chiusa = Boolean(turno.question) && turno.question === S.domandaRisposta;
  const campo = $('risposta-testo');
  for (const el of [modulo, campo, modulo.querySelector('button[type="submit"]')]) {
    if (chiusa) el.setAttribute('aria-disabled', 'true'); else el.removeAttribute('aria-disabled');
  }
  $('risposta-chiusa').hidden = !chiusa;
  campo.setAttribute('aria-describedby', chiusa ? 'risposta-errore risposta-chiusa' : 'risposta-errore');

  // Il focus va sul campo solo per un `Question` esplicito, e solo alla PRIMA comparsa:
  // strapparlo a ogni ciclo a chi sta scrivendo sarebbe peggio che non darlo. Su un turno
  // concluso non si prende il focus — la conversazione la riprende l'utente quando vuole.
  if (turno.question && turno.question !== S.ultimaDomanda) {
    S.ultimaDomanda = turno.question;
    $('risposta-testo').focus();
  }
  if (!turno.question) S.ultimaDomanda = null;

  if (turno.phase !== S.ultimaFase) {
    const primaLettura = S.ultimaFase === null;
    S.ultimaFase = turno.phase;
    const frase = fraseDiFase(turno);
    // All'apertura della pagina un «nessun lavoro in corso» non e' una novita'. E
    // «sta lavorando» subito dopo «Avviato» ripeterebbe cio' che l'esito ha gia' detto.
    const ridondante = (primaLettura && ['inattivo', 'concluso'].includes(turno.phase)) ||
                       (turno.phase === 'in-lavorazione' && S.appenaAvviato);
    S.appenaAvviato = false;
    // Lo stato «sta lavorando» puo' arrivare dal canale prima della risposta dell'invio: se un
    // comando e' in volo, e' lui a partire, e il suo nome si dice adesso (la risposta non lo ripete).
    if (turno.phase === 'in-lavorazione' && S.invio && !S.invio.detto) dichiaraAvvio(S.invio, true);
    else if (frase && !ridondante) esito(frase, turno.phase === 'errore');
  }
}

// La fase interna («concluso», «in-lavorazione») non e' una frase: a chi ascolta si dice
// cosa e' successo e dove leggere il risultato.
function fraseDiFase(turno) {
  switch (turno.phase) {
    case 'attesa-risposta':
      return `La factory attende una tua risposta. ${turno.question || ''}`.trim();
    case 'concluso':
      return 'Il lavoro si è concluso. Il risultato è in «Lavoro in corso»; ' +
             'puoi rispondere con il modulo sotto il risultato.';
    case 'errore':
      return 'Il lavoro si è chiuso con un errore. Il dettaglio è in «Lavoro in corso».';
    case 'in-lavorazione':
      return 'La factory sta lavorando. Il risultato comparirà in «Lavoro in corso».';
    case 'inattivo':
      return 'Nessun lavoro in corso.';
    default:
      return STATI[turno.phase]?.testo || null;
  }
}
