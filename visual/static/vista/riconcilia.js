// Riconciliazione del DOM: aggiorna i nodi esistenti invece di rimpiazzarli.
// Il blocco dalla tabella degli attributi del browser al commento che precede `riempi` e' codice
// autosufficiente (nessuna dipendenza, nessun `export` al suo interno): i test lo estraggono
// per testo ed eseguono in un browser. Gli export stanno in fondo al file.

// Aggiorna il DOM esistente invece di rimpiazzarlo: un nodo ricreato a ogni lettura fa
// perdere il fuoco a chi sta navigando con la tastiera (e a chi ci mette piu' di cinque
// secondi fra un Tab e un Invio). I nodi uguali restano gli stessi.
const ATTRIBUTI_DEL_BROWSER = {
  scorrevole: ['tabindex', 'role', 'aria-label', 'data-scorre'],  // per classe
  DETAILS:    ['open'],                                            // per nodeName
};

// NON aggiungere qui `value`, `checked` o `selected`: sembrano casi uguali a `open` e non lo
// sono. Quando si digita in un campo o si spunta una casella, il browser cambia la PROPRIETA'
// (`input.value`, `input.checked`), non l'attributo: l'attributo continua a riflettere il
// valore di default. Tenerli in questa tabella non protegge nulla di cio' che la persona ha
// scritto, e lascia credere il contrario a chi legge. Cio' che protegge il testo digitato e'
// un'altra cosa, gia' garantita da `riconciliaFigli`: il nodo non viene sostituito, quindi la
// sua proprieta' sopravvive. `open` di <details> e' diverso perche' il browser scrive davvero
// l'ATTRIBUTO.

function attributiDelBrowser(nodo) {
  const elenco = [...(ATTRIBUTI_DEL_BROWSER[nodo.nodeName] || [])];
  if (nodo.classList) {
    for (const classe of nodo.classList) {
      if (Object.hasOwn(ATTRIBUTI_DEL_BROWSER, classe)) elenco.push(...ATTRIBUTI_DEL_BROWSER[classe]);
    }
  }
  return elenco;
}

function riconcilia(vecchio, nuovo) {
  if (vecchio.nodeType !== nuovo.nodeType || vecchio.nodeName !== nuovo.nodeName) {
    vecchio.replaceWith(nuovo);
    return;
  }
  if (vecchio.nodeType === Node.TEXT_NODE) {
    if (vecchio.data !== nuovo.data) vecchio.data = nuovo.data;
    return;
  }
  // Alcuni attributi non li scrive il renderer: li scrive il BROWSER (`open` di un <details>
  // aperto dalla persona) oppure una misura a runtime (`tabindex` delle regioni a scorrimento,
  // governato da `aggiornaScorrevoli`). Sul nodo appena renderizzato non ci sono mai: se li
  // togliessimo a ogni lettura, un <details> si richiuderebbe da solo entro 5 s e una regione
  // col fuoco lo perderebbe.
  // Criterio di ammissione in `ATTRIBUTI_DEL_BROWSER`: ci entra solo un attributo che il
  // browser o una nostra misura a runtime scrivono DAVVERO sul DOM come attributo, mai uno che
  // il renderer sa produrre e mai uno che in realta' vive come proprieta' (vedi la nota accanto
  // alla tabella).
  const misurati = attributiDelBrowser(vecchio);
  for (const a of [...vecchio.attributes]) {
    if (misurati.includes(a.name)) continue;
    if (!nuovo.hasAttribute(a.name)) vecchio.removeAttribute(a.name);
  }
  for (const a of nuovo.attributes) {
    if (misurati.includes(a.name)) continue;
    if (vecchio.getAttribute(a.name) !== a.value) vecchio.setAttribute(a.name, a.value);
  }
  riconciliaFigli(vecchio, nuovo);
}

function riconciliaFigli(vecchio, nuovo) {
  const v = [...vecchio.childNodes];
  const n = [...nuovo.childNodes];
  n.forEach((figlio, i) => (v[i] ? riconcilia(v[i], figlio) : vecchio.append(figlio)));
  v.slice(n.length).forEach((figlio) => figlio.remove());
}

// Il contenitore e' riempito in un frammento a parte e poi riconciliato.
function riempi(contenitore, costruisci) {
  const bozza = document.createElement(contenitore.tagName);
  costruisci(bozza);
  riconciliaFigli(contenitore, bozza);
}

export { riconcilia, riconciliaFigli, riempi };
