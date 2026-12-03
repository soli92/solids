// Comandi dell'interfaccia: i listener della pagina. Si registrano all'avvio, una volta.

import { Mascotte } from '/mascotte.js';
import { S } from '/vista/stato.js';
import { $, chiama, fraseErrore } from '/vista/util.js';
import { annuncia, esito } from '/vista/annunci.js';
import { aggiorna } from '/vista/ciclo.js';
import {
  acceso, annullaConferma, avviaDalPulsante, esegui, interruttore, invioNelCampo, nascondiConferma, renderVoce,
  ricordaArgomento,
} from '/vista/comandi.js';

export function collegaEventi() {

  $('conferma-si').addEventListener('click', () => {
    if (!S.inSospeso) return;
    const azione = S.inSospeso;
    nascondiConferma();
    esegui(azione, true, azione.argomentoInviato || '');
  });
  $('conferma-no').addEventListener('click', annullaConferma);

  // Escape chiude, Tab non esce: `inert` sul resto della pagina fa gia' il grosso, ma un
  // browser senza `inert` o un'estensione che lo ignora non deve poter portare il fuoco fuori.
  document.addEventListener('keydown', (evento) => {
    if ($('conferma').hidden) return;
    if (evento.key === 'Escape') {
      evento.preventDefault();
      annullaConferma();
      return;
    }
    if (evento.key !== 'Tab') return;
    const comandi = [...$('conferma').querySelectorAll('button')];
    const primo = comandi[0];
    const ultimo = comandi[comandi.length - 1];
    const dentro = comandi.includes(document.activeElement);
    if (evento.shiftKey && (document.activeElement === primo || !dentro)) {
      evento.preventDefault(); ultimo.focus();
    } else if (!evento.shiftKey && (document.activeElement === ultimo || !dentro)) {
      evento.preventDefault(); primo.focus();
    }
  });

  // Un solo ascoltatore sul contenitore: i pulsanti sono riconciliati e non ricreati,
  // quindi un ascoltatore per pulsante resterebbe legato all'azione di quando e' nato.
  $('azioni').addEventListener('click', (evento) => {
    const b = evento.target.closest('button[data-direttiva]');
    if (!b) return;
    const azione = S.azioniCorrenti.get(b.dataset.direttiva);
    if (!azione) return;
    if (b.getAttribute('aria-disabled') === 'true') {
      esito($('scrittura-stato').textContent);
      return;
    }
    avviaDalPulsante(azione, b);
  });
  // Invio nel campo dell'argomento avvia il comando della stessa cella.
  $('azioni').addEventListener('keydown', invioNelCampo);
  $('azioni').addEventListener('input', ricordaArgomento);

  // Lo skip link sposta il fuoco davvero: l'ancora da sola scorre la pagina ma lascia il
  // fuoco dov'era, e il Tab successivo riparte dall'inizio.
  document.querySelector('.salta').addEventListener('click', (evento) => {
    evento.preventDefault();
    $('contenuto').focus();
  });

  function erroreRisposta(messaggio) {
    const campo = $('risposta-testo');
    const nota = $('risposta-errore');
    if (messaggio) {
      campo.setAttribute('aria-invalid', 'true');
      nota.hidden = false;
      nota.textContent = messaggio;
    } else {
      campo.removeAttribute('aria-invalid');
      nota.hidden = true;
      nota.textContent = '';
    }
  }
  $('risposta-testo').addEventListener('input', () => erroreRisposta(null));

  $('risposta').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    if ($('risposta').getAttribute('aria-disabled') === 'true') return;
    const campo = $('risposta-testo');
    if (!campo.value.trim()) {
      erroreRisposta('Scrivi una risposta prima di inviarla: il campo è vuoto.');
      campo.focus();
      return;
    }
    erroreRisposta(null);
    let risposta;
    try {
      risposta = await chiama('/api/rispondi', { testo: campo.value.trim() });
    } catch (problema) {
      // Il testo resta nel campo: un errore di rete non deve costare la risposta scritta.
      esito(fraseErrore(problema, 'la risposta'), true);
      return;
    }
    campo.value = '';
    const ok = risposta.esito.stato === 'avviato';
    esito(ok ? 'Risposta inviata. La nuova risposta della factory comparirà in «Lavoro in corso».'
             : `Risposta rifiutata: ${risposta.esito.ragione || risposta.esito.stato}`, !ok);
    // Il modulo sparisce mentre la factory lavora: il fuoco va dove comparira' il risultato.
    S.appenaAvviato = ok;
    $('t-turno').focus();
    aggiorna();
  });

  $('voce-toggle').addEventListener('click', async () => {
    // `evento.currentTarget` e' `null` dopo il primo `await`: la propagazione dell'evento
    // e' gia' finita quando la promessa si risolve. Il riferimento va preso PRIMA.
    const bottone = $('voce-toggle');
    if (bottone.getAttribute('aria-disabled') === 'true') {
      // Non succede nulla, e lo si dice: il motivo e' la nota collegata come descrizione.
      annuncia($('voce-stato').textContent);
      return;
    }
    const attiva = !acceso(bottone);
    S.voceInVolo = true;
    bottone.setAttribute('aria-disabled', 'true');
    let risposta;
    try {
      risposta = await chiama('/api/voce', { attiva });
    } catch (problema) {
      esito(fraseErrore(problema, 'il cambio del canale vocale'), true);
      return;
    } finally {
      S.voceInVolo = false;
      bottone.removeAttribute('aria-disabled');
    }
    const esitoVoce = risposta.esito;
    renderVoce(esitoVoce);
    annuncia(esitoVoce.attivo
      ? 'Canale vocale attivo.'
      : (esitoVoce.disponibile ? 'Canale vocale disattivato.' : `Canale vocale non disponibile: ${esitoVoce.ragione}`));
  });

  $('mascotte-toggle').addEventListener('click', (evento) => {
    const accesa = !Mascotte.attiva();
    Mascotte.imposta(accesa);
    interruttore(evento.currentTarget, 'Mascotte', accesa, 'visibile', 'nascosta');
    // Si applica SUBITO, senza aspettare il prossimo `aggiorna()`. Prima l'effetto arrivava
    // solo col fetch successivo: lo stato della mascotte e' locale al browser e non ha
    // niente da chiedere al server, ma il codice lo trattava come se lo avesse. Con cinque
    // collettori quel fetch e' abbastanza lento da far sembrare il comando rotto — e un
    // comando che sembra rotto viene premuto due volte.
    $('mascotte').hidden = !accesa;
    annuncia(accesa ? 'Mascotte mostrata.' : 'Mascotte nascosta. Nessuna informazione è andata persa.');
    aggiorna();
  });
  interruttore($('mascotte-toggle'), 'Mascotte', Mascotte.attiva(), 'visibile', 'nascosta');

  $('ricarica').addEventListener('click', aggiorna);

  // L'indice porta DAVVERO il fuoco sulla sezione: l'ancora da sola scorre ma lascia il
  // fuoco dov'era, e il Tab successivo riparte da la'.
  document.querySelectorAll('.indice a').forEach((link) => {
    link.addEventListener('click', (evento) => {
      const sezione = document.querySelector(link.getAttribute('href'));
      if (!sezione) return;
      evento.preventDefault();
      sezione.focus();
    });
  });
}
