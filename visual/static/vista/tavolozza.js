// Tavolozza dei comandi (TSK-1253 D4): pulsante «Comandi» al posto 2 della barra e scorciatoia Ctrl+K (Cmd+K).
//
// Cerca nel catalogo con la stessa regola del pannello «Tutti i comandi» (`corrisponde`) e, scelto un comando,
// porta al comando nel pannello Comandi della Panoramica: li' si scrive l'argomento e si avvia. La tavolozza non
// avvia nulla da sola: l'invio resta uno solo (`avviaDalPulsante`), con il suo controllo e la sua conferma.
// `<dialog>` aperto con showModal(): il browser rende inerte il resto della pagina e Esc la chiude. Se si chiude
// senza scegliere, il fuoco torna a chi l'ha aperta.

import { $, elemento } from '/vista/util.js';
import { pastigliaClasse } from '/vista/comandi.js';
import { comandiDelCatalogo, corrisponde, portaAlComando } from '/vista/pannelli/comandi.js';

// Ordine per corrispondenza (F7 del critico): prima chi si puo' avviare, poi il comando che comincia con la
// ricerca, poi il nome, poi il resto; a parita', l'ordine del catalogo.
function punteggio(a, ricerca) {
  const q = ricerca.trim().toLowerCase().replace(/^\//, '');
  let p = a.stato === 'acceso' ? 0 : 10;
  if (!q) return p;
  const cmd = a.direttiva.toLowerCase().replace(/^\//, '');
  if (cmd === q) return p;
  if (cmd.startsWith(q)) return p + 1;
  if (a.nome.toLowerCase().includes(q)) return p + 2;
  if (cmd.includes(q)) return p + 3;
  return p + 4;
}

let daChi = null;
let scelto = null;

function disegna() {
  const ricerca = $('tavolozza-cerca').value;
  const tutti = comandiDelCatalogo();
  // Uno spento si trova lo stesso, dopo, con la parola del suo stato.
  const trovati = tutti.map((a, i) => [a, i]).filter(([a]) => corrisponde(a, ricerca))
    .sort(([a, i], [b, j]) => punteggio(a, ricerca) - punteggio(b, ricerca) || i - j).map(([a]) => a);
  const lista = $('tavolozza-risultati');
  lista.replaceChildren(...trovati.map((a) => {
    const voce = elemento('li', null);
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.direttiva = a.direttiva;
    // Forma uniforme (F7): nome, comando, classe di conferma o stato; sotto, la descrizione.
    b.append(elemento('span', a.nome, 'tavolozza-nome'), ' ', elemento('code', a.direttiva));
    if (a.stato !== 'acceso') b.append(' ', elemento('span', a.stato, `stato-comando stato-${a.stato.replace(/\W+/g, '')}`));
    else { const p = pastigliaClasse(a); if (p) b.append(' ', p); }
    if (a.descrizione) b.append(elemento('span', a.descrizione, 'tavolozza-descrizione'));
    voce.append(b);
    return voce;
  }));
  const q = ricerca.trim();
  $('tavolozza-conteggio').textContent = !tutti.length
    ? 'Il catalogo dei comandi non è ancora arrivato.'
    : (q ? (trovati.length ? `${trovati.length} comandi corrispondono a «${q}». Scegline uno per andarci.`
                           : `Nessun comando corrisponde a «${q}».`)
         : `${tutti.length} comandi. Scrivi per cercare, poi scegline uno per andarci.`);
}

export function apriTavolozza() {
  const d = $('tavolozza');
  if (d.open || $('conferma').hidden === false) return;
  daChi = document.activeElement;
  scelto = null;
  $('tavolozza-cerca').value = '';
  disegna();
  d.showModal();
  $('tavolozza-cerca').focus();
}

function scegli(direttiva) {
  scelto = direttiva;
  $('tavolozza').close();
  const vai = () => {
    if (!portaAlComando(direttiva)) $('t-comandi').focus();
  };
  // Il comando sta nella Panoramica. Se e' aperto un altro settore lo si apre: la shell, al cambio di
  // frammento, porta il fuoco sul titolo del settore; il comando si raggiunge dopo, al giro successivo.
  if ($('cp-panoramica').hidden) {
    window.addEventListener('hashchange', () => setTimeout(vai, 0), { once: true });
    location.hash = 'panoramica';
  } else {
    vai();
  }
}

$('tavolozza-apri').addEventListener('click', apriTavolozza);
$('tavolozza-chiudi').addEventListener('click', () => $('tavolozza').close());
$('tavolozza-cerca').addEventListener('input', disegna);
$('tavolozza-cerca').addEventListener('keydown', (evento) => {
  // Invio nella ricerca sceglie il primo risultato; freccia giu' porta ai risultati.
  const primo = $('tavolozza-risultati').querySelector('button');
  if (evento.key === 'Enter' && primo) { evento.preventDefault(); scegli(primo.dataset.direttiva); }
  if (evento.key === 'ArrowDown' && primo) { evento.preventDefault(); primo.focus(); }
});
$('tavolozza-risultati').addEventListener('click', (evento) => {
  const b = evento.target.closest('button[data-direttiva]');
  if (b) scegli(b.dataset.direttiva);
});
$('tavolozza').addEventListener('close', () => {
  if (!scelto && daChi && daChi.isConnected) daChi.focus();
});
document.addEventListener('keydown', (evento) => {
  if ((evento.ctrlKey || evento.metaKey) && !evento.altKey && !evento.shiftKey && evento.key.toLowerCase() === 'k') {
    evento.preventDefault();
    apriTavolozza();
  }
});
