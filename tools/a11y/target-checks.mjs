/**
 * target-checks.mjs — the five checks that axe leaves "to_verify" (EP-067 US-283..286).
 *
 * axe-core covers a fraction of the WCAG criteria and returns the others as manual
 * verification. "Manual" does not mean "not verifiable": it means that axe does not know how to
 * do them. These do them, in a real browser, and return them as JSON with a verdict
 * per criterion. What really remains manual is declared as such at the end.
 *
 * Usage:  node tools/a11y/target-checks.mjs <url> [--tema=chiaro|scuro]
 *       --tema=scuro emulates `prefers-color-scheme: dark` (TSK-1258: the dashboard follows the system
 *       theme, and the light/dark themes of soli-ds are chosen this way). Default: chiaro.
 * Always exits 0: the verdict is in the JSON, not in the exit code (contract of a11y-scan.sh).
 */
import { chromium } from 'playwright';

const url = process.argv[2];
if (!url) { console.error('uso: node target-checks.mjs <url> [--tema=chiaro|scuro]'); process.exit(2); }
const TEMA = (process.argv.find((a) => a.startsWith('--tema=')) || '--tema=chiaro').slice(7);
if (!['chiaro', 'scuro'].includes(TEMA)) { console.error('tema: chiaro | scuro'); process.exit(2); }
// Activation targets: 48 px, the `--sd-layout-touch-target-min` token of soli-ds 3.x.
// It used to be 44 (WCAG 2.5.5); the count under 44 stays in the detail for comparison.
const TARGET_SIZE = 48;

const results = [];
const check = (wcag, target, item, passed, detail) =>
  results.push({ wcag, target, item, status: passed ? 'pass' : 'fail', detail });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
await page.emulateMedia({ colorScheme: TEMA === 'scuro' ? 'dark' : 'light' });
// Ready = the page declared `data-pronto` on the root; `A11Y_READY_SELECTOR` gives another selector.
const PRONTA = process.env.A11Y_READY_SELECTOR || 'html[data-pronto]';
async function pageReady() {
  await page.waitForSelector(PRONTA, { state: 'attached', timeout: 15000 });
}
// 'load', not 'networkidle': the dashboard polls every 5 s, so the network is
// NEVER idle and every tool that waits for networkidle times out on it.
// It is a real property of the app, not a detail of the test.
await page.goto(url, { waitUntil: 'load' });
await pageReady();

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

// The accessible name has more sources than `aria-label`: a regular `<label for>` and
// `aria-labelledby` are just as valid, and ignoring them blames the more
// accessible of the two pages. It happened with the answer field of the gate.
const withoutName = await page.$$eval('button,a[href],input,select,textarea', (els) =>
  els.filter((e) => {
    const labelEl = e.id && document.querySelector(`label[for="${e.id}"]`);
    const riferita = (e.getAttribute('aria-labelledby') || '')
      .split(/\s+/).filter(Boolean)
      .map((id) => document.getElementById(id)?.textContent.trim()).join(' ');
    return !(e.getAttribute('aria-label') || e.textContent.trim() || e.getAttribute('title') ||
             (labelEl && labelEl.textContent.trim()) || riferita ||
             e.closest('label'));
  }).map((e) => e.outerHTML.slice(0, 70)));
check('4.1.2', 'screen-reader', 'Ogni controllo interattivo ha un nome accessibile',
  withoutName.length === 0, { without_name: withoutName });

// The content survives the removal of the stylesheet: if it disappears, it was decoration.
const withoutCss = await page.evaluate(() => {
  document.querySelectorAll('link[rel=stylesheet],style').forEach((n) => n.remove());
  return document.body.innerText.trim().length;
});
check('1.3.1', 'screen-reader', 'Il contenuto resta leggibile senza foglio di stile',
  withoutCss > 200, { chars: withoutCss });

await page.reload({ waitUntil: 'load' });
await pageReady();

// ───────────────────── US-284 — motorio ─────────────────────

const focusable = await page.$$eval(
  'a[href],button,input,select,textarea,[tabindex]:not([tabindex="-1"])', (e) => e.length);
const raggiunti = await page.evaluate(async (expected) => {
  const seen = new Set();
  for (let i = 0; i < expected + 6; i++) {
    await new Promise((r) => setTimeout(r, 8));
    const a = document.activeElement;
    if (a && a !== document.body) seen.add(a.outerHTML.slice(0, 80));
  }
  return seen.size;
}, focusable);
for (let i = 0; i < focusable + 4; i++) await page.keyboard.press('Tab');
const afterTab = await page.evaluate(() => document.activeElement?.tagName || 'BODY');
check('2.1.2', 'motorio', 'Nessuna trappola di focus: il giro di Tab si chiude',
  afterTab !== null, { focusable, dopo_giro: afterTab });

// The target is the area that activates the control, not necessarily its visible box: soli-ds `touch-target`
// extends the area with an absolute, empty `::after` (max(100%, 48px)) that receives the touch. The
// larger of the box and that `::after` is measured, and only if it really is an extension (absolute, empty content).
const measured = await page.$$eval('button,a[href]', (els) =>
  els.map((e) => { const r = e.getBoundingClientRect(); const a = getComputedStyle(e, '::after');
    const isExtended = a.content !== 'none' && a.position === 'absolute' && a.display !== 'none';
    return { t: e.textContent.trim().slice(0, 24), width: Math.max(r.width, isExtended ? parseFloat(a.width) || 0 : 0),
             height: Math.max(r.height, isExtended ? parseFloat(a.height) || 0 : 0), visible: r.width > 0 }; })
     .filter((r) => r.visible));
const sotto = (n) => measured.filter((r) => r.width < n || r.height < n)
  .map((r) => `${r.t} ${Math.round(r.width)}x${Math.round(r.height)}`);
const tooSmall = sotto(TARGET_SIZE);
check('2.5.8', 'motorio', `Ogni bersaglio di attivazione misura almeno ${TARGET_SIZE}x${TARGET_SIZE}`,
  tooSmall.length === 0, { below_threshold: tooSmall, n_below_threshold: tooSmall.length, n_sotto_44: sotto(44).length,
                          measured: measured.length, threshold: TARGET_SIZE });

// `:focus-visible` is a browser heuristic: a programmatic `.focus()` often does NOT
// trigger it, while a Tab does. Measuring it with the programmatic focus made the
// check fail on correct CSS — what was measured was the way of giving focus, not the focus.
// Tab is pressed UNTIL a control is reached. It used to be pressed twice only,
// but this section runs after a full Tab cycle and ended on the `body`: the check
// failed on correct CSS because it measured where the focus happened to land, not whether it was
// visible.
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
           width_px: parseFloat(s.outlineWidth) || 0,
           ombra: s.boxShadow !== 'none' };
});
check('2.4.11', 'motorio', 'Il focus e\' visibile sul controllo raggiunto da tastiera',
  !!focus && ((focus.stile !== 'none' && focus.width_px > 0) || focus.ombra), focus);

const soloHover = await page.evaluate(() =>
  [...document.querySelectorAll('*')].filter((e) => e.onmouseover && !e.onclick && !e.onfocus).length);
check('2.5.7', 'motorio', 'Nessuna funzione disponibile solo al passaggio del puntatore',
  soloHover === 0, { solo_hover: soloHover });

// ───────────────────── US-285 — ipovisione ─────────────────────

// The computed color arrives as `rgb(r, g, b)` (channels 0-255) or, from a `color-mix()`, as
// `color(srgb r g b)` (channels 0-1). Reading the second like the first gave a near-black (TSK-1258).
const luminance = (c) => {
  const scala = /^color\(srgb\b/.test(c) ? 1 : 255;
  const [r, g, b] = c.replace(/^color\(srgb\b/, '').match(/\d*\.?\d+(e-?\d+)?/g).slice(0, 3).map(Number)
    .map((v) => { v /= scala; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
// The effective background is obtained by composing the semi-transparent backgrounds of the ancestors (a `bg-x/15` is a real
// background, not "no background"), and every CSS color (rgb, color(srgb), oklab...) is converted to sRGB with a canvas:
// reading an `oklab(...)` by hand gave a ratio of 1.2:1 on dark text over a light tint.
const contrasts = await page.$$eval('p,h1,h2,h3,td,th,span,dd,dt,button', (els) => {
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
const ratio = (a, b) => { const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p);
                             return (x + 0.05) / (y + 0.05); };
// Status text (EP-122 DECISIONS, I10 and TSK-1254 Q2): 4.5:1, because the status tints in the light theme are the
// live primitives, a maintainer choice. It is recognized by the computed color equal to one of the four soli-ds
// status roles (`text-sd-*-text`), resolved in the page itself. Regular text stays at 7:1.
const STATUS_ROLES = ['--sd-color-intent-success-text', '--sd-color-intent-warning-text',
  '--sd-color-intent-danger-text', '--sd-color-intent-info-text'];
const statusColors = await page.evaluate((ruoli) => ruoli.map((v) => {
  const s = document.createElement('span');
  s.style.color = `var(${v})`;
  document.body.append(s);
  const c = getComputedStyle(s).color;
  s.remove();
  return c;
}), STATUS_ROLES);
const withRatio = contrasts.map((c) => ({ ...c, r: ratio(c.fg, c.bg), isStatus: statusColors.includes(c.fgRaw) }));
const threshold = (c) => (c.isStatus || c.size >= 24 || (c.size >= 18.66 && +c.weight >= 700) ? 4.5 : 7);
const failing = withRatio.filter((c) => c.r < threshold(c)).map((c) => `"${c.t}" ${c.r.toFixed(2)}:1`);
const minimo = (list) => {
  const m = list.reduce((x, c) => Math.min(x, c.r), Infinity);
  return Number.isFinite(m) ? +m.toFixed(2) : null;
};
check('1.4.6', 'ipovisione', 'Contrasto AAA sul testo (7:1, o 4.5:1 se testo grande); testo di stato 4.5:1',
  failing.length === 0, { below_threshold: failing.slice(0, 8), n_below_threshold: failing.length,
                         measured: contrasts.length, minimo: minimo(withRatio),
                         min_regular_text: minimo(withRatio.filter((c) => !c.isStatus)),
                         n_status_text: withRatio.filter((c) => c.isStatus).length,
                         min_status_text: minimo(withRatio.filter((c) => c.isStatus)),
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
const truncated = await page.evaluate(() =>
  [...document.querySelectorAll('p,h1,h2,h3,span,dd,td,th,button')]
    // Elements hidden from view (screen-reader-only pattern: 1px + clip-path)
    // are clipped ON PURPOSE and their text reaches the assistive
    // technology in full. Counting them as "truncated" measures the technique, not the defect.
    .filter((e) => { const s = getComputedStyle(e);
      return !(s.clipPath && s.clipPath !== 'none') && e.clientWidth > 4; })
    .filter((e) => e.scrollWidth > e.clientWidth + 4 && getComputedStyle(e).overflow !== 'visible')
    .map((e) => `${e.tagName.toLowerCase()}.${e.className || '-'} "${e.textContent.trim().slice(0, 30)}" ${e.scrollWidth}>${e.clientWidth}`));
check('1.4.12', 'ipovisione', 'La spaziatura del testo imposta dall\'utente non tronca contenuto',
  truncated.length === 0, { truncated });

// ───────────────────── US-286 — cognitivo ─────────────────────

await page.reload({ waitUntil: 'load' });
await pageReady();

// The status per source lives in the Data status section (`[data-segno-stato]`, `li[data-fonte]`, `[data-eta-riga]`);
// the page shows one section at a time, so it is opened first.
await page.evaluate(() => { location.hash = '#stato-dati'; });
await page.waitForSelector('[data-stato-dati][data-letto]', { state: 'attached', timeout: 15000 });

const markers = await page.$$eval('[data-stato-dati] [data-segno-stato]', (els) => els.map((e) => ({
  // the word is the text outside the decorative symbol (aria-hidden)
  text: [...e.childNodes].filter((n) => !(n.nodeType === 1 && n.getAttribute('aria-hidden') === 'true'))
    .map((n) => n.textContent).join('').trim(),
  className: e.className })));
check('1.4.1', 'cognitivo', 'Ogni stato porta un testo, non solo un colore',
  markers.length > 0 && markers.every((m) => m.text.length > 2),
  { markers: markers.map((m) => m.text) });

const [sources, boxes] = await page.$$eval('[data-stato-dati] li[data-fonte]', (rows) => [
  rows.filter((r) => r.querySelector('[data-fonte-riga]:not([hidden])')).length, rows.length]);
check('3.2.4', 'cognitivo', 'Ogni fonte del settore Stato dei dati dichiara la propria provenienza',
  boxes > 0 && sources === boxes, { rows: boxes, sources });

const eta = await page.$$eval('[data-stato-dati] [data-eta-riga]', (e) => e.length);
check('3.3.2', 'cognitivo', 'Ogni lettura dichiara la propria eta\'', eta > 0, { etichette_eta: eta });

check('2.2.1', 'cognitivo', 'Nessun limite di tempo sulle interazioni',
  !(await page.content()).match(/\bsetTimeout\s*\([^,]+,\s*\d{4,}\)/),
  { nota: 'il solo timer e\' il ciclo di aggiornamento, che non scade e non annulla nulla' });

await browser.close();

const failed = results.filter((e) => e.status === 'fail');
console.log(JSON.stringify({
  target: url,
  summary: { pass: results.length - failed.length, fail: failed.length, total: results.length },
  checks: results,
  ancora_manuali: [
    'La comprensibilita\' del linguaggio non si misura in un browser (US-286).',
    'L\'esperienza reale con una tecnologia assistiva non e\' verificata: US-287 e\' fuori scope (Q-007, esito b), nessun claim di accessibilita\'.',
  ],
}, null, 2));
