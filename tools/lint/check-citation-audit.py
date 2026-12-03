#!/usr/bin/env python3
"""Check 2 (meta' meccanica) — audit delle citazioni `[^src: <path> §<sez>]` in wiki/.

Esecuzione a script della sola parte «Citation audit» di `.claude/skills/lint-checks-citation.md`
§Check 2: ogni citazione esistente punta a un file che esiste e a una sezione che esiste. La
meta' semantica di Check 2, riconoscere le affermazioni normative SENZA fonte (`unsourced-claim`),
RESTA ALL'LLM e non e' coperta da questo script: richiede il giudizio su cosa sia un claim.

| Codice | Severita' | Regola |
|---|---|---|
| citation-path-missing | ERROR | il `<path>` citato non e' un file della factory |
| citation-section-mismatch | WARNING | il `.md` citato non ha un header che corrisponda a nessun pezzo di `§<sez>` |

Forma letta: dentro `[^src: ...]`, le citazioni separate da `;`; ognuna `<path>` oppure
`<path> §<sez>` con `<path>` senza spazi e con estensione. Il resto (segnaposto `...`, `<path>`,
prosa di una voce di log che parla della grammatica, `[^src:]` vuota) non e' una citazione
analizzabile: e' contato in `stats` (`non_analizzabili`), mai trattato come violazione.

Scelte dichiarate dove la specifica e' muta, tutte nella direzione di non fabbricare finding:
- l'header «corrisponde» se il testo normalizzato (minuscolo, senza `#`, backtick, `*`, `_`) di un
  header contiene il pezzo, oppure se coincidono come anchor GFM, oppure se il pezzo inizia con un
  numero (`7`, `20.4`) e un header inizia con quello stesso numero (con o senza `§`);
- `§<sez>` si scompone in pezzi (su ` §`, `,`, ` + `): basta che uno corrisponda, perche' non si distingue
  un header da un riferimento a una regola numerata (`§7 r.14`);
- il mismatch e' WARNING e non ERROR (la specifica lo classifica fra gli ERROR heal-eligible): il match
  con un header e' euristico e un ERROR su un euristico non e' un fatto;
- solo i `.md` hanno una sezione verificata; per `.txt` e' la presenza del testo; per `.json`, `.py`,
  `.jsx`, `.yaml`, `.html` ecc. si verifica il file e non il `§` (un dotted-path JSON non e' navigato).

Non garantisce: che la citazione sostenga il claim che accompagna; che il numero di riga o la
regola numerata citati dopo `§` esistano; le citazioni `[^code: ...]`; le citazioni fuori da `wiki/`
(management/, design_&_architecture/ restano alla lettura).
Le voci append-only (wiki/log.md, wiki/gaps.md, wiki/log-*.md) sono lette come le altre: un finding
li' si riporta e non si corregge (R.5).

Uso:
    python3 tools/lint/check-citation-audit.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '2'
WIKI = 'wiki'
_CIT = re.compile(r'\[\^src:([^\]]*)\]')
_PARTE = re.compile(r'^(\S+)(?:\s+§\s*(.*))?$', re.S)
_PATH = re.compile(r'^[\w./&-]+\.[A-Za-z0-9]+$')
_HEADER = re.compile(r'^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$')
_FENCE = re.compile(r'^\s*(```|~~~)')


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[`*_#]', '', s)).strip().lower()


def slug(s):
    return re.sub(r'\s', '-', re.sub(r'[^\w\s-]', '', norm(s), flags=re.U)).strip('-')


def headers(testo):
    """Header markdown fuori dai blocchi di codice, come (testo normalizzato, anchor GFM)."""
    out, dentro = [], False
    for riga in testo.splitlines():
        if _FENCE.match(riga):
            dentro = not dentro
            continue
        m = None if dentro else _HEADER.match(riga)
        if m:
            out.append((norm(m.group(1)), slug(m.group(1))))
    return out


def pezzi(sez):
    return [p.strip() for p in re.split(r'\s§\s*|,|\s\+\s', ' ' + sez) if p.strip()]


def _corrisponde(pezzo, hdrs):
    p = norm(pezzo).lstrip('§ ').strip()
    if not p:
        return True  # `§` senza testo: niente da verificare
    ps = slug(pezzo)
    num = re.match(r'^(\d+(?:\.\d+)*)\b', p)
    for h, hs in hdrs:
        hn = h.lstrip('§ ')
        if p in h or (ps and (ps == hs or ps in hs)):
            return True
        if num and re.match(r'^%s(?![\w.])' % re.escape(num.group(1)), hn):
            return True
    return False


def citazioni(testo):
    """(path, sezione|None, analizzabile) per ogni citazione `[^src: ...]` del testo."""
    out = []
    for m in _CIT.finditer(testo):
        for parte in m.group(1).split(';'):
            parte = parte.strip()
            mm = _PARTE.match(parte) if parte else None
            if not mm or not _PATH.match(mm.group(1)):
                out.append((parte, None, False))
            else:
                out.append((mm.group(1), (mm.group(2) or '').strip() or None, True))
    return out


def verifica(radice):
    base = os.path.join(radice, WIKI)
    stats = {'attivo': os.path.isdir(base), 'file': 0, 'citazioni': 0, 'non_analizzabili': 0, 'senza_sezione': 0}
    findings, cache = [], {}
    if not stats['attivo']:
        return findings, stats
    for dirpath, dirnomi, files in os.walk(base):
        dirnomi.sort()
        for f in sorted(files):
            if not f.endswith('.md'):
                continue
            rel = os.path.relpath(os.path.join(dirpath, f), radice).replace(os.sep, '/')
            stats['file'] += 1
            for path, sez, ok in citazioni(lc.leggi(os.path.join(dirpath, f))):
                if not ok:
                    stats['non_analizzabili'] += 1
                    continue
                stats['citazioni'] += 1
                destinazione = os.path.join(radice, path)
                if not os.path.isfile(destinazione):
                    findings.append(lc.finding('ERROR', 'citation-path-missing', CHECK,
                                               '%s: la citazione punta a %s, che non esiste' % (rel, path), path=rel))
                    continue
                if not sez:
                    stats['senza_sezione'] += 1
                    continue
                if path.endswith('.md'):
                    if destinazione not in cache:
                        cache[destinazione] = headers(lc.leggi(destinazione))
                    trovato = any(_corrisponde(p, cache[destinazione]) for p in pezzi(sez)) if pezzi(sez) else True
                elif path.endswith('.txt'):
                    corpo = norm(lc.leggi(destinazione))
                    trovato = any(norm(p).lstrip('§ ') in corpo for p in pezzi(sez)) if pezzi(sez) else True
                else:
                    continue
                if not trovato:
                    findings.append(lc.finding('WARNING', 'citation-section-mismatch', CHECK,
                                               '%s: %s non ha una sezione che corrisponda a «%s»' % (rel, path, sez), path=rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not stats['attivo']:
        diag.append('[2] nessuna cartella wiki/, audit delle citazioni non applicabile')
    else:
        diag.append('[2] audit citazioni: %d file, %d citazioni analizzate (%d senza §), %d non analizzabili. '
                    'I claim senza fonte (unsourced-claim) restano all\'LLM.'
                    % (stats['file'], stats['citazioni'], stats['senza_sezione'], stats['non_analizzabili']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
