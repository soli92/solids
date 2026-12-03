// TSK-1254 — tema della plancia: «sistema», «light» o «dark», ricordato dal browser (DECISIONI EP-122, Q4).
// `tema-iniziale.js` lo applica prima del disegno; questo modulo lo legge e lo cambia. Il controllo (tre vie,
// gruppo «Aspetto» delle Impostazioni) lo costruisce TSK-1252. Solo i temi light e dark di soli-ds.
export const CHIAVE_TEMA = 'plancia-tema';
const TEMI = ['sistema', 'light', 'dark'];

function applica(tema) {
  if (tema === 'light' || tema === 'dark') document.documentElement.setAttribute('data-theme', tema);
  else document.documentElement.removeAttribute('data-theme');
}

export function temaCorrente() {
  try {
    const t = window.localStorage.getItem(CHIAVE_TEMA);
    return t === 'light' || t === 'dark' ? t : 'sistema';
  } catch {
    const t = document.documentElement.getAttribute('data-theme');
    return t === 'light' || t === 'dark' ? t : 'sistema';
  }
}

// Cambia il tema e lo ricorda. Ritorna true se la scelta e' stata ricordata, false se vale solo per questa
// pagina (memoria del browser non disponibile): il controllo lo puo' dire accanto alla scelta.
export function impostaTema(tema) {
  if (!TEMI.includes(tema)) throw new Error(`tema sconosciuto: ${tema}`);
  applica(tema);
  try {
    if (tema === 'sistema') window.localStorage.removeItem(CHIAVE_TEMA);
    else window.localStorage.setItem(CHIAVE_TEMA, tema);
    return true;
  } catch {
    return false;
  }
}

// Le altre schede aperte della plancia seguono la scelta (evento `storage`, residuo R5 della review).
export function seguiAltreSchede(dopo) {
  window.addEventListener('storage', (e) => {
    if (e.key !== CHIAVE_TEMA && e.key !== null) return;
    const t = temaCorrente();
    applica(t);
    if (dopo) dopo(t);
  });
}
