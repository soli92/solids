// Il ciclo di lettura: scarica lo stato, lo rende, e dice con chiarezza quando i dati
// mostrati sono vecchi.

import { INTERVALLO_MS, S } from '/vista/stato.js';
import { $, eta, ticchettio, ErroreDiComunicazione } from '/vista/util.js';
import { annuncia } from '/vista/annunci.js';
import { renderTestata } from '/vista/testata.js';
import { renderTurno } from '/vista/turno.js';
import { comandiNonVerificabili, renderComandi, renderVoce } from '/vista/comandi.js';
import { renderFonti } from '/vista/fonti.js';
import { renderizzaPannelli } from '/vista/pannelli.js';
import { conserva } from '/vista/conserva.js';

function segnaStantio(motivo) {
  const banner = $('dati-stantii');
  const quando = S.ricevutoMs !== null
    ? `dell'ultima lettura riuscita (${eta((Date.now() - S.ricevutoMs) / 1000)})`
    : 'non ancora letti';
  const frase = `${motivo} I dati mostrati sono ${quando} e potrebbero non essere aggiornati. ` +
                `Riprovo da solo ogni ${INTERVALLO_MS / 1000} s.`;
  banner.textContent = frase;
  banner.hidden = false;
  // Lettura fallita prima della prima riuscita: anche i comandi hanno un esito (TSK-1263).
  if (S.ricevutoMs === null) comandiNonVerificabili(motivo);
  if (S.ricevutoMs !== null) {
    $('aggiornamento').dataset.prefisso = 'Aggiornamento non riuscito. Ultima lettura riuscita';
    ticchettio();
  } else {
    $('aggiornamento').removeAttribute('data-eta-base');
    $('aggiornamento').textContent = 'Aggiornamento non riuscito.';
  }
  document.querySelectorAll('#turno, #fonti-sintesi').forEach((e) => e.setAttribute('data-stantio', 'true'));
  // A canale non connesso l'annuncio e' del canale (`vista/canale.js`): due frasi per la
  // stessa caduta, scritte nella stessa regione, si sovrascriverebbero a vicenda.
  if (!S.staleAttivo) {
    S.staleAnnunciato = !S.canale || S.canale.connesso !== false;
    if (S.staleAnnunciato) annuncia(frase, 'annuncio-fonti');
  }
  S.staleAttivo = true;
}

function segnaRecupero() {
  if (!S.staleAttivo) return;
  S.staleAttivo = false;
  $('dati-stantii').hidden = true;
  document.querySelectorAll('[data-stantio]').forEach((e) => e.removeAttribute('data-stantio'));
  // Il ritorno del canale lo annuncia il canale; il ripiego che riesce a canale ancora
  // non connesso, o un guasto che era stato annunciato, si annunciano qui.
  const delCanale = S.canale && S.canale.connesso === true;
  if (S.staleAnnunciato || !delCanale) annuncia('Collegamento ripristinato: i dati sono di nuovo aggiornati.', 'annuncio-fonti');
}

export async function aggiorna() {
  let stato;
  const partenza = Date.now();
  try {
    const risposta = await fetch('/api/state', { cache: 'no-store' });
    if (!risposta.ok) {
      const e = new ErroreDiComunicazione('servizio', risposta.status);
      throw e;
    }
    stato = await risposta.json();
  } catch (problema) {
    // «Il servizio non risponde» e «la resa e' rotta» sono due guasti con due rimedi: la
    // frase dice quale, il dettaglio tecnico va in console, non davanti a chi legge.
    console.error('[plancia]', problema);
    if (problema instanceof ErroreDiComunicazione) {
      segnaStantio(`Il servizio ha risposto con un errore (${problema.codice}).`);
    } else {
      segnaStantio('Non riesco a raggiungere la plancia: controlla la connessione.');
    }
    return;
  }
  // TSK-962: sotto carico una lettura chiesta prima (es. dopo l'invio di un comando) puo' arrivare
  // dopo che il canale ha gia' portato uno stato piu' nuovo («concluso»). Applicarla riporterebbe
  // indietro il turno («sta lavorando» dopo la fine) e farebbe uscire «Avviato» dal registro.
  if (typeof S.ultimoDatoCanaleMs === 'number' && S.ultimoDatoCanaleMs >= partenza) return;
  applica(stato);
}

// La resa di uno stato, da dovunque arrivi: la lettura periodica (ripiego) o il canale.
export function applica(stato) {
  try {
    conserva(() => rendi(stato));
  } catch (problema) {
    console.error('[plancia]', problema);
    segnaStantio('La pagina non riesce a mostrare i dati ricevuti: ricaricala; se capita ancora, segnalalo.');
  }
}

function rendi(stato) {
  S.ricevutoMs = Date.now();
  segnaRecupero();
  renderTestata(stato);
  renderTurno(stato.turn, stato.scrittura.turno_in_corso);
  renderComandi(stato.scrittura, stato.concorrenza);
  renderVoce(stato.voce);
  renderFonti(stato.panels);
  S.ultimoPayload = stato;
  renderizzaPannelli(stato);
  $('aggiornamento').dataset.prefisso = 'Ultima lettura riuscita';
  $('aggiornamento').dataset.etaBase = '0';
  $('aggiornamento').textContent = `Ultima lettura riuscita ${eta(0)}`;
}

S.aggiorna = aggiorna;
