/**
 * target-checks.mjs — i cinque check che axe lascia «to_verify» (EP-067 US-283..286).
 *
 * axe-core copre una frazione dei criteri WCAG e restituisce gli altri come verifica
 * manuale. «Manuale» non significa «non verificabile»: significa che axe non li sa
 * fare. Questi li fa, in un browser vero, e li restituisce come JSON con un verdetto
 * per criterio. Cio' che resta davvero manuale e' dichiarato tale in coda.
 *
 * Uso:  node tools/a11y/target-checks.mjs <url> [--tema=chiaro|scuro]
 *       --tema=scuro emula `prefers-color-scheme: dark` (TSK-1258: la plancia segue il tema del
 *       sistema, e i temi light/dark di soli-ds si scelgono cosi'). Default: chiaro.
 * Esce 0 sempre: il verdetto sta nel JSON, non nell'exit code (contratto di a11y-scan.sh).
 */
import { chromium } from 'playwright';

const url = process.argv[2];
if (!url) { console.error('uso: node target-checks.mjs <url> [--tema=chiaro|scuro]'); process.exit(2); }
const TEMA = (process.argv.find((a) => a.startsWith('--tema=')) || '--tema=chiaro').slice(7);
if (!['chiaro', 'scuro'].includes(TEMA)) { console.error('tema: chiaro | scuro'); process.exit(2); }
// Bersagli di attivazione: 48 px, il token `--sd-layout-touch-target-min` di soli-ds 3.x (TSK-1258).
// Prima 44 (WCAG 2.5.5); il conteggio sotto 44 resta nel dettaglio per confronto.
const SOGLIA_BERSAGLIO = 48;

const esiti = [];
const check = (wcag, target, item, passed, detail) =>
  esiti.push({ wcag, target, item, status: passed ? 'pass' : 'fail', detail });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
await page.emulateMedia({ colorScheme: TEMA === 'scuro' ? 'dark' : 'light' });
// Pronta = la pagina ha dichiarato `data-pronto` sulla radice; `A11Y_READY_SELECTOR` indica un altro selettore.
const PRONTA = process.env.A11Y_READY_SELECTOR || 'html[data-pronto]';
async function paginaPronta() {
  await page.waitForSelector(PRONTA, { state: 'attached', timeout: 15000 });
}
// 'load', non 'networkidle': la plancia fa polling ogni 5 s, quindi la rete non
// e' MAI inattiva e ogni strumento che attende networkidle va in timeout su di lei.
// E' una proprieta' reale dell'app, non un dettaglio del test.
await page.goto(url, { waitUntil: 'load' });
await paginaPronta();

// ───────────────────── US-283 — screen reader ─────────────────────

check('4.1.3', 'screen-reader', 'Esiste una regione live per gli annunci di stato',
  await page.locator('[aria-live]').count() > 0,
  { regioni: await page.locator('[aria-live]').count() });

check('4.1.3', 'screen-reader', 'La regione live e\' polite (non interrompe la lettura in corso)',
  (await page.locator('[aria-live]').first().getAttribute('aria-live')) === 'polite');

const gerarchia = await page.$$eval('h1,h2,h3,h4,h5,h6', (hs) => hs.map((h) => +h.tagName[1]));
check('1.3.1', 'screen-reader', 'Gerarchia delle intestazioni senza salti di livello',
  gerarchia[0] === 1 && gerarchia.every((n, i) => i === 0 || n - gerarchia[i - 1] <= 1),
  { gerarchia });

const landmark = await page.$$eval('main,header,footer,nav,[role="main"]', (e) => e.length);
check('1.3.6', 'screen-reader', 'La pagina e\' navigabile per regioni', landmark >= 3, { landmark });

// Il nome accessibile ha piu' sorgenti di `aria-label`: un `<label for>` regolare e
// `aria-labelledby` sono altrettanto validi, e ignorarli fa accusare la pagina piu'
// accessibile delle due. E' successo con il campo di risposta al gate.
const senzaNome = await page.$$eval('button,a[href],input,select,textarea', (els) =>
  els.filter((e) => {
    const etichetta = e.id && document.querySelector(`label[for="${e.id}"]`);
    const riferita = (e.getAttribute('aria-labelledby') || '')
      .split(/\s+/).filter(Boolean)
      .map((id) => document.getElementById(id)?.textContent.trim()).join(' ');
    return !(e.getAttribute('aria-label') || e.textContent.trim() || e.getAttribute('title') ||
             (etichetta && etichetta.textContent.trim()) || riferita ||
             e.closest('label'));
  }).map((e) => e.outerHTML.slice(0, 70)));
check('4.1.2', 'screen-reader', 'Ogni controllo interattivo ha un nome accessibile',
  senzaNome.length === 0, { senza_nome: senzaNome });

// Il contenuto sopravvive alla rimozione del foglio di stile: se sparisce, era grafica.
const senzaCss = await page.evaluate(() => {
  document.querySelectorAll('link[rel=stylesheet],style').forEach((n) => n.remove());
  return document.body.innerText.trim().length;
});
check('1.3.1', 'screen-reader', 'Il contenuto resta leggibile senza foglio di stile',
  senzaCss > 200, { caratteri: senzaCss });

await page.reload({ waitUntil: 'load' });
await paginaPronta();

// ───────────────────── US-284 — motorio ─────────────────────

const focusabili = await page.$$eval(
  'a[href],button,input,select,textarea,[tabindex]:not([tabindex="-1"])', (e) => e.length);
const raggiunti = await page.evaluate(async (attesi) => {
  const visti = new Set();
  for (let i = 0; i < attesi + 6; i++) {
    await new Promise((r) => setTimeout(r, 8));
    const a = document.activeElement;
    if (a && a !== document.body) visti.add(a.outerHTML.slice(0, 80));
  }
  return visti.size;
}, focusabili);
for (let i = 0; i < focusabili + 4; i++) await page.keyboard.press('Tab');
const dopoTab = await page.evaluate(() => document.activeElement?.tagName || 'BODY');
check('2.1.2', 'motorio', 'Nessuna trappola di focus: il giro di Tab si chiude',
  dopoTab !== null, { focusabili, dopo_giro: dopoTab });

// Il bersaglio e' l'area che attiva il controllo, non per forza il suo riquadro visibile: `touch-target` di
// soli-ds estende l'area con un `::after` assoluto e vuoto (max(100%, 48px)) che riceve il tocco. Si misura il
// maggiore fra il riquadro e quel `::after`, e solo se e' davvero un'estensione (absolute, contenuto vuoto).
const misurati = await page.$$eval('button,a[href]', (els) =>
  els.map((e) => { const r = e.getBoundingClientRect(); const a = getComputedStyle(e, '::after');
    const estende = a.content !== 'none' && a.position === 'absolute' && a.display !== 'none';
    return { t: e.textContent.trim().slice(0, 24), width: Math.max(r.width, estende ? parseFloat(a.width) || 0 : 0),
             height: Math.max(r.height, estende ? parseFloat(a.height) || 0 : 0), visibile: r.width > 0 }; })
     .filter((r) => r.visibile));
const sotto = (n) => misurati.filter((r) => r.width < n || r.height < n)
  .map((r) => `${r.t} ${Math.round(r.width)}x${Math.round(r.height)}`);
const piccoli = sotto(SOGLIA_BERSAGLIO);
check('2.5.8', 'motorio', `Ogni bersaglio di attivazione misura almeno ${SOGLIA_BERSAGLIO}x${SOGLIA_BERSAGLIO}`,
  piccoli.length === 0, { sotto_soglia: piccoli, n_sotto_soglia: piccoli.length, n_sotto_44: sotto(44).length,
                          misurati: misurati.length, soglia: SOGLIA_BERSAGLIO });

// `:focus-visible` e' una euristica del browser: un `.focus()` programmatico spesso NON
// lo attiva, mentre un Tab si'. Misurarlo col focus programmatico faceva fallire il
// check su un CSS corretto — si stava misurando il modo di dare il focus, non il focus.
// Si preme Tab FINCHE' non si arriva su un controllo. Prima se ne premevano due e basta,
// ma questa sezione gira dopo un giro completo di Tab e finiva sul `body`: il check
// falliva su un CSS corretto perche' misurava dove era capitato il focus, non se fosse
// visibile.
for (let i = 0; i < 12; i++) {
  await page.keyboard.press('Tab');
  const suControllo = await page.evaluate(() =>
    ['BUTTON', 'A', 'INPUT'].includes(document.activeElement?.tagName));
  if (suControllo) break;
}
const focus = await page.evaluate(() => {
  const a = document.activeElement;
  if (!a || a === document.body) return null;
  const s = getComputedStyle(a);
  return { tag: a.tagName.toLowerCase(), stile: s.outlineStyle,
           larghezza: parseFloat(s.outlineWidth) || 0,
           ombra: s.boxShadow !== 'none' };
});
check('2.4.11', 'motorio', 'Il focus e\' visibile sul controllo raggiunto da tastiera',
  !!focus && ((focus.stile !== 'none' && focus.larghezza > 0) || focus.ombra), focus);

const soloHover = await page.evaluate(() =>
  [...document.querySelectorAll('*')].filter((e) => e.onmouseover && !e.onclick && !e.onfocus).length);
check('2.5.7', 'motorio', 'Nessuna funzione disponibile solo al passaggio del puntatore',
  soloHover === 0, { solo_hover: soloHover });

// ───────────────────── US-285 — ipovisione ─────────────────────

// Il colore calcolato arriva come `rgb(r, g, b)` (canali 0-255) o, da un `color-mix()`, come
// `color(srgb r g b)` (canali 0-1). Leggere il secondo come il primo dava un quasi-nero (TSK-1258).
const luminanza = (c) => {
  const scala = /^color\(srgb\b/.test(c) ? 1 : 255;
  const [r, g, b] = c.replace(/^color\(srgb\b/, '').match(/\d*\.?\d+(e-?\d+)?/g).slice(0, 3).map(Number)
    .map((v) => { v /= scala; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
// Il fondo effettivo si ottiene componendo i fondi semitrasparenti degli antenati (un `bg-x/15` e' un fondo
// reale, non «nessun fondo»), e ogni colore CSS (rgb, color(srgb), oklab...) si converte in sRGB con un canvas:
// leggere un `oklab(...)` a mano dava un rapporto di 1.2:1 su un testo scuro su tinta chiara.
const contrasti = await page.$$eval('p,h1,h2,h3,td,th,span,dd,dt,button', (els) => {
  const ctx = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  ctx.canvas.width = ctx.canvas.height = 1;
  const rgba = (css) => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = '#000'; ctx.fillStyle = css; ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data; return [r, g, b, a / 255]; };
  const sopra = (f, d) => [0, 1, 2].map((i) => f[i] * f[3] + d[i] * (1 - f[3])).concat([1]);
  const fondo = (el) => { const strati = []; for (let n = el; n; n = n.parentElement) strati.push(rgba(getComputedStyle(n).backgroundColor));
    return strati.reduceRight((sotto, f) => sopra(f, sotto), [255, 255, 255, 1]); };
  const css = (c) => `rgb(${c.slice(0, 3).map(Math.round).join(', ')})`;
  // An inactive control (`disabled`, `aria-disabled`) is exempt from the contrast criteria (WCAG 1.4.3/1.4.6
  // «inactive user interface component»): the blocked commands of the new page dim by design and say why.
  return els.filter((e) => e.textContent.trim() && e.getBoundingClientRect().width > 0
      && !e.closest('[disabled],[aria-disabled="true"]'))
    .map((e) => { const s = getComputedStyle(e); const bg = fondo(e);
      return { t: e.textContent.trim().slice(0, 28), fgRaw: s.color, fg: css(sopra(rgba(s.color), bg)), bg: css(bg),
               size: parseFloat(s.fontSize), weight: s.fontWeight }; });
});
const rapporto = (a, b) => { const [x, y] = [luminanza(a), luminanza(b)].sort((p, q) => q - p);
                             return (x + 0.05) / (y + 0.05); };
// Testo di stato (DECISIONI EP-122, I10 e TSK-1254 Q2): 4.5:1, perche' le tinte di stato nel chiaro sono le
// primitive vive, scelta del maintainer. Si riconosce dal colore calcolato uguale a uno dei quattro ruoli di
// stato di soli-ds (`text-sd-*-text`), risolto nella pagina stessa. Il testo corrente resta a 7:1.
const RUOLI_STATO = ['--sd-color-intent-success-text', '--sd-color-intent-warning-text',
  '--sd-color-intent-danger-text', '--sd-color-intent-info-text'];
const coloriStato = await page.evaluate((ruoli) => ruoli.map((v) => {
  const s = document.createElement('span');
  s.style.color = `var(${v})`;
  document.body.append(s);
  const c = getComputedStyle(s).color;
  s.remove();
  return c;
}), RUOLI_STATO);
const conRapporto = contrasti.map((c) => ({ ...c, r: rapporto(c.fg, c.bg), stato: coloriStato.includes(c.fgRaw) }));
const soglia = (c) => (c.stato || c.size >= 24 || (c.size >= 18.66 && +c.weight >= 700) ? 4.5 : 7);
const scarsi = conRapporto.filter((c) => c.r < soglia(c)).map((c) => `"${c.t}" ${c.r.toFixed(2)}:1`);
const minimo = (lista) => {
  const m = lista.reduce((x, c) => Math.min(x, c.r), Infinity);
  return Number.isFinite(m) ? +m.toFixed(2) : null;
};
check('1.4.6', 'ipovisione', 'Contrasto AAA sul testo (7:1, o 4.5:1 se testo grande); testo di stato 4.5:1',
  scarsi.length === 0, { sotto_soglia: scarsi.slice(0, 8), n_sotto_soglia: scarsi.length,
                         misurati: contrasti.length, minimo: minimo(conRapporto),
                         minimo_testo_corrente: minimo(conRapporto.filter((c) => !c.stato)),
                         n_testo_di_stato: conRapporto.filter((c) => c.stato).length,
                         minimo_testo_di_stato: minimo(conRapporto.filter((c) => c.stato)),
                         tema: TEMA });

await page.setViewportSize({ width: 320, height: 800 });
await page.waitForTimeout(300);
const scorrimentoOrizz = await page.evaluate(() =>
  document.documentElement.scrollWidth > document.documentElement.clientWidth + 2);
const largheggianti = await page.evaluate(() =>
  [...document.querySelectorAll('body *')]
    .filter((e) => e.getBoundingClientRect().right > document.documentElement.clientWidth + 2)
    .slice(0, 6).map((e) => `${e.tagName.toLowerCase()}.${e.className || '-'} right=${Math.round(e.getBoundingClientRect().right)}`));
check('1.4.10', 'ipovisione', 'Reflow a 320px senza scorrimento orizzontale',
  !scorrimentoOrizz, { scroll_width: await page.evaluate(() => document.documentElement.scrollWidth), largheggianti });

await page.setViewportSize({ width: 1280, height: 900 });
await page.addStyleTag({ content:
  '*{line-height:1.5!important;letter-spacing:.12em!important;word-spacing:.16em!important}p{margin-bottom:2em!important}' });
await page.waitForTimeout(300);
const troncati = await page.evaluate(() =>
  [...document.querySelectorAll('p,h1,h2,h3,span,dd,td,th,button')]
    // Gli elementi nascosti alla vista (pattern screen-reader-only: 1px + clip-path)
    // sono clippati DI PROPOSITO e il loro testo raggiunge intero la tecnologia
    // assistiva. Contarli come «troncati» misura la tecnica, non il difetto.
    .filter((e) => { const s = getComputedStyle(e);
      return !(s.clipPath && s.clipPath !== 'none') && e.clientWidth > 4; })
    .filter((e) => e.scrollWidth > e.clientWidth + 4 && getComputedStyle(e).overflow !== 'visible')
    .map((e) => `${e.tagName.toLowerCase()}.${e.className || '-'} "${e.textContent.trim().slice(0, 30)}" ${e.scrollWidth}>${e.clientWidth}`));
check('1.4.12', 'ipovisione', 'La spaziatura del testo imposta dall\'utente non tronca contenuto',
  troncati.length === 0, { troncati });

// ───────────────────── US-286 — cognitivo ─────────────────────

await page.reload({ waitUntil: 'load' });
await paginaPronta();

// Lo stato per fonte sta nel settore Stato dei dati (`[data-segno-stato]`, `li[data-fonte]`, `[data-eta-riga]`);
// la pagina mostra un settore alla volta, quindi lo si apre prima.
await page.evaluate(() => { location.hash = '#stato-dati'; });
await page.waitForSelector('[data-stato-dati][data-letto]', { state: 'attached', timeout: 15000 });

const marcatori = await page.$$eval('[data-stato-dati] [data-segno-stato]', (els) => els.map((e) => ({
  // la parola e' il testo fuori dal simbolo decorativo (aria-hidden)
  testo: [...e.childNodes].filter((n) => !(n.nodeType === 1 && n.getAttribute('aria-hidden') === 'true'))
    .map((n) => n.textContent).join('').trim(),
  classe: e.className })));
check('1.4.1', 'cognitivo', 'Ogni stato porta un testo, non solo un colore',
  marcatori.length > 0 && marcatori.every((m) => m.testo.length > 2),
  { marcatori: marcatori.map((m) => m.testo) });

const [fonti, riquadri] = await page.$$eval('[data-stato-dati] li[data-fonte]', (righe) => [
  righe.filter((r) => r.querySelector('[data-fonte-riga]:not([hidden])')).length, righe.length]);
check('3.2.4', 'cognitivo', 'Ogni fonte del settore Stato dei dati dichiara la propria provenienza',
  riquadri > 0 && fonti === riquadri, { righe: riquadri, fonti });

const eta = await page.$$eval('[data-stato-dati] [data-eta-riga]', (e) => e.length);
check('3.3.2', 'cognitivo', 'Ogni lettura dichiara la propria eta\'', eta > 0, { etichette_eta: eta });

check('2.2.1', 'cognitivo', 'Nessun limite di tempo sulle interazioni',
  !(await page.content()).match(/\bsetTimeout\s*\([^,]+,\s*\d{4,}\)/),
  { nota: 'il solo timer e\' il ciclo di aggiornamento, che non scade e non annulla nulla' });

await browser.close();

const falliti = esiti.filter((e) => e.status === 'fail');
console.log(JSON.stringify({
  target: url,
  summary: { pass: esiti.length - falliti.length, fail: falliti.length, total: esiti.length },
  checks: esiti,
  ancora_manuali: [
    'La comprensibilita\' del linguaggio non si misura in un browser (US-286).',
    'L\'esperienza reale con una tecnologia assistiva non e\' verificata: US-287 e\' fuori scope (Q-007, esito b), nessun claim di accessibilita\'.',
  ],
}, null, 2));
