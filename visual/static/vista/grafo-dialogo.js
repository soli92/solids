// «Schermo intero» della mappa: un <dialog> modale, non l'API Fullscreen del browser. La figura
// con la sua barra si sposta nel dialogo all'apertura e torna al suo posto alla chiusura.
// Il fuoco sta dentro il dialogo: la trappola nativa del modale non basta in tutti i browser (dopo
// l'ultimo elemento il fuoco puo' passare all'interfaccia del browser), quindi il giro si chiude a mano.
// Esc chiude e il fuoco torna al pulsante «Schermo intero».

const FUOCO = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),summary,[tabindex]:not([tabindex="-1"])';

function focalizzabili(radice) {
  return [...radice.querySelectorAll(FUOCO)].filter((n) => {
    if (n.closest('[hidden]') || n.getAttribute('aria-hidden') === 'true') return false;
    const r = n.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  });
}

export function montaDialogo(radice) {
  const pulsante = radice.querySelector('#w-fs-btn');
  const blocco = radice.querySelector('#w-wrap');
  if (!pulsante || !blocco) return null;

  const dialogo = document.createElement('dialog');
  dialogo.className = 'w-dlg';
  dialogo.id = 'w-dlg';
  dialogo.setAttribute('aria-labelledby', 'w-dlg-t');
  dialogo.innerHTML =
    '<div class="w-dlg-testa"><h2 id="w-dlg-t">Mappa della wiki, a schermo intero</h2>' +
    '<button type="button" id="w-dlg-esci">Chiudi</button></div><div id="w-dlg-corpo"></div>';
  // Dentro la radice del pannello: cosi' le ricerche del pannello continuano a trovare la figura.
  radice.appendChild(dialogo);
  let segnaposto = null;

  function apri() {
    if (dialogo.open) return;
    segnaposto = document.createComment('w-wrap');
    blocco.parentNode.insertBefore(segnaposto, blocco);
    dialogo.querySelector('#w-dlg-corpo').appendChild(blocco);
    dialogo.showModal();
    document.documentElement.setAttribute('data-fs', '1');
    pulsante.setAttribute('aria-pressed', 'true');
    dialogo.querySelector('#w-dlg-esci').focus();
  }

  dialogo.addEventListener('close', () => {
    if (!segnaposto) return;
    segnaposto.parentNode.insertBefore(blocco, segnaposto);
    segnaposto.remove();
    segnaposto = null;
    document.documentElement.removeAttribute('data-fs');
    pulsante.setAttribute('aria-pressed', 'false');
    pulsante.focus();
  });

  pulsante.addEventListener('click', apri);
  dialogo.querySelector('#w-dlg-esci').addEventListener('click', () => dialogo.close());

  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Tab' || !dialogo.open) return;
    const f = focalizzabili(dialogo);
    if (!f.length) return;
    const primo = f[0], ultimo = f[f.length - 1], attivo = document.activeElement;
    if (!dialogo.contains(attivo)) { e.preventDefault(); (e.shiftKey ? ultimo : primo).focus(); return; }
    if (e.shiftKey && attivo === primo) { e.preventDefault(); ultimo.focus(); }
    else if (!e.shiftKey && attivo === ultimo) { e.preventDefault(); primo.focus(); }
  }, true);

  return { apri, chiudi: () => dialogo.close() };
}
