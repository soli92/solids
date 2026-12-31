// debt.mjs — Registry of migration debts (reading and template).
//
// The registry is a factory-side, versioned markdown: it accumulates HUMAN DECISIONS and is therefore
// not regenerable. The verdict reads it as an entry gate: an entry `open` and
// `bloccante: si` that touches a file prevents the `consolidated` of that file.
//
// Format of an entry (the bold fields are those read by the tool; the field names stay Italian,
// they are the format of the registry kept by people):
//
//   ## DEBT-001 — short title
//   - **stato:** open            (open | in-analysis | resolved | wontfix)
//   - **bloccante:** si          (si | no)
//   - **categoria:** <free>
//   - **file:** src/a.ts, src/b.ts
//   - **decisione:** —           (who, when, which option: the closure is human)
//   - **verifica:** —            (command or test that proves the closure)

import fs from 'node:fs';

export const DEBT_STATES = Object.freeze(['open', 'in-analysis', 'resolved', 'wontfix']);

const FIELD_RE = /^\s*[-*]\s+\*\*([a-zA-Z_À-ſ]+):\*\*\s*(.*)$/;

function yes(v) {
  return /^(s[iì]|yes|true|y)$/i.test(String(v).trim());
}

/**
 * Parse the text of a registry.
 * @param {string} text
 * @returns {{ entries: object[], problems: string[] }}
 */
export function parseDebtRegistry(text) {
  const entries = [];
  const problems = [];
  let cur = null;
  const push = () => {
    if (!cur) return;
    if (!DEBT_STATES.includes(cur.status)) problems.push(`${cur.id}: stato non valido "${cur.status ?? ''}"`);
    if (cur.bloccante === undefined) problems.push(`${cur.id}: campo bloccante mancante`);
    if (!cur.files.length) problems.push(`${cur.id}: campo file mancante`);
    entries.push(cur);
  };
  for (const line of text.split(/\r?\n/)) {
    const h = /^##\s+(DEBT-[A-Za-z0-9-]+)\s*(?:[—\-:]\s*(.*))?$/.exec(line);
    if (h) {
      push();
      cur = { id: h[1], title: (h[2] ?? '').trim(), status: undefined, bloccante: undefined, files: [] };
      continue;
    }
    if (!cur) continue;
    const f = FIELD_RE.exec(line);
    if (!f) continue;
    const key = f[1].toLowerCase();
    const val = f[2].replace(/<!--.*?-->/g, '').trim();
    if (key === 'stato') cur.status = val.split(/\s+/)[0].toLowerCase();
    else if (key === 'bloccante') cur.bloccante = yes(val.split(/\s+/)[0]);
    else if (key === 'file') cur.files = val.split(',').map((s) => s.trim().replace(/^`|`$/g, '')).filter(Boolean);
    else cur[key] = val;
  }
  push();
  return { entries, problems };
}

/**
 * Legge un registro da disco. Fail-closed: assente o malformato e' un esito esplicito.
 * @returns {{ observable: boolean, reason?: string, entries: object[], problems: string[] }}
 */
export function readDebtRegistry(file) {
  if (!file) return { observable: false, reason: 'nessun registro dei debiti dichiarato', entries: [], problems: [] };
  let text;
  try {
    text = fs.readFileSync(file, 'utf-8');
  } catch (e) {
    return { observable: false, reason: `registro dei debiti illeggibile (${e.code ?? e.message})`, entries: [], problems: [] };
  }
  const { entries, problems } = parseDebtRegistry(text);
  if (problems.length) {
    return { observable: false, reason: `registro dei debiti malformato: ${problems.slice(0, 3).join('; ')}`, entries, problems };
  }
  return { observable: true, entries, problems };
}

/** Voci bloccanti aperte che toccano `file`. `in-analysis` conta come aperta. */
export function blockingOpenFor(entries, file) {
  return entries.filter((e) => e.bloccante && (e.status === 'open' || e.status === 'in-analysis') && e.files.includes(file));
}

/** Template of an empty registry. */
export function debtTemplate({ oracle, target }) {
  return [
    '---',
    `oracolo: ${oracle}`,
    `target: ${target}`,
    'punto_di_fork: —   # input umano: commit o data dell\'oracolo da cui il target e\' derivato',
    `aggiornato: ${new Date().toISOString().slice(0, 10)}`,
    '---',
    '',
    '# Registro dei debiti di migrazione',
    '',
    'Una voce per debito. La chiusura richiede `decisione` E `verifica` compilate: nessuna',
    'voce si chiude per deduzione di un agente.',
    '',
    '<!-- esempio',
    '## DEBT-001 — titolo breve',
    '- **stato:** open',
    '- **bloccante:** si',
    '- **categoria:** comportamento-divergente',
    '- **file:** src/esempio.ts',
    '- **evidenza_oracolo:** cosa fa l\'oracolo',
    '- **effetto:** cosa cambia nel target',
    '- **decisione:** —',
    '- **verifica:** —',
    '-->',
    '',
  ].join('\n');
}
