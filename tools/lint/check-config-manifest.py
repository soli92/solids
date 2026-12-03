#!/usr/bin/env python3
"""Check 4e — coerenza manifest / filesystem di `raw/` (always-on se esiste `raw/.extraction-manifest.json`).

Esecuzione a script della specifica in `.claude/skills/lint-checks-config.md` §4e (migrazione dei check LLM
a script, EP-101). Il manifest e' sola lettura: il formato (e il driver di merge) non cambiano.

| Codice | Sev. | Condizione |
|---|---|---|
| `manifest-source-implicit` | WARNING | entry senza `source` (si assume `pdf`) |
| `manifest-primary-missing` | ERROR | `primary_artifact` assente dall'entry o file inesistente |
| `manifest-shape-mismatch` | ERROR | `pdf` con primary diverso da `raw/<key>.txt`; `figma` diverso da `raw/<key>.kb.json` o JSON non valido (sub `kb-json-invalid`) |
| `kb-schema-incomplete` | WARNING | KB figma senza uno dei top-level project, screens, components, flows, features, tokens |
| `manifest-secondary-missing` | WARNING | un `secondary_artifacts[]` inesistente |
| `manifest-bad-timestamp` | WARNING | `extracted_at` presente ma non ISO-8601 |
| `orphan-raw-artifact` | WARNING | `raw/*.txt` o `raw/*.kb.json` senza entry (il `.kb.json` richiede `source: figma`) |
| `sync-adapter-collision` | ERROR | `raw/<key>.txt` con entry `figma`; `raw/<key>.kb.json` con entry `pdf` |

Non garantisce: i `source` diversi da `pdf` e `figma` (`md`, `session`, `notion`, ...) hanno solo il
controllo di esistenza di primary e secondary, perche' la specifica non ne fissa la forma; che il contenuto
del primary corrisponda alla sorgente; `extractor_version` (assenza accettata in silenzio). Un file in
`raw/` e' coperto se una entry lo ha come chiave (con o senza estensione) o come `primary_artifact`. Le
sottocartelle di `raw/` (es. `images/`) non si scandiscono.

Uso: python3 tools/lint/check-config-manifest.py [--root <factory>] [--json] [--strict]
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4e'
MANIFEST = 'raw/.extraction-manifest.json'
KB_TOP = ('project', 'screens', 'components', 'flows', 'features', 'tokens')


def _iso(v):
    s = str(v).strip()
    if s.endswith(('Z', 'z')):
        s = s[:-1] + '+00:00'
    try:
        datetime.fromisoformat(s)
        return True
    except ValueError:
        return False


def verifica(radice):
    path = os.path.join(radice, MANIFEST)
    if not os.path.isfile(path):
        return [], {'manifest': False}
    findings = []

    def f(sev, codice, msg, **extra):
        findings.append(lc.finding(sev, codice, '4e', msg, path=MANIFEST, **extra))

    try:
        with open(path, encoding='utf-8') as fh:
            manifest = json.load(fh)
    except ValueError as e:
        f('ERROR', 'manifest-shape-mismatch', 'il manifest non e\' JSON valido: %s' % e)
        return findings, {'manifest': True, 'entry': 0}
    if not isinstance(manifest, dict):
        f('ERROR', 'manifest-shape-mismatch', 'il manifest non e\' un oggetto chiave -> entry')
        return findings, {'manifest': True, 'entry': 0}
    entry = {k: v for k, v in manifest.items() if isinstance(v, dict)}
    for key in sorted(entry):
        e = entry[key]
        src = e.get('source')
        if not src:
            f('WARNING', 'manifest-source-implicit', "%s: manca `source` (assunto pdf): esplicitarlo." % key)
            src = 'pdf'
        primary = e.get('primary_artifact')
        if not primary or not os.path.isfile(os.path.join(radice, primary)):
            f('ERROR', 'manifest-primary-missing', "%s: primary_artifact %s non esiste." % (key, repr(primary) if primary else 'assente'))
        else:
            if src == 'pdf' and primary != 'raw/%s.txt' % key:
                f('ERROR', 'manifest-shape-mismatch', "%s: source pdf richiede primary_artifact raw/%s.txt (trovato %s)." % (key, key, primary))
            if src == 'figma':
                if primary != 'raw/%s.kb.json' % key:
                    f('ERROR', 'manifest-shape-mismatch', "%s: source figma richiede primary_artifact raw/%s.kb.json (trovato %s)." % (key, key, primary))
                else:
                    try:
                        with open(os.path.join(radice, primary), encoding='utf-8') as fh:
                            kb = json.load(fh)
                    except ValueError:
                        f('ERROR', 'manifest-shape-mismatch', "%s: %s non e' JSON valido." % (key, primary), sub='kb-json-invalid')
                    else:
                        mancanti = [k for k in KB_TOP if not isinstance(kb, dict) or k not in kb]
                        if mancanti:
                            f('WARNING', 'kb-schema-incomplete', "%s: KB senza top-level %s." % (key, ', '.join(mancanti)))
        sec = e.get('secondary_artifacts') or []
        for s in sec if isinstance(sec, list) else []:
            if not os.path.exists(os.path.join(radice, s)):
                f('WARNING', 'manifest-secondary-missing', "%s: secondary_artifact %s non esiste." % (key, s))
        if e.get('extracted_at') is not None and not _iso(e['extracted_at']):
            f('WARNING', 'manifest-bad-timestamp', "%s: extracted_at %r non e' ISO-8601." % (key, e['extracted_at']))
    # filesystem -> manifest
    coperti = set(entry) | {e.get('primary_artifact') for e in entry.values()}
    raw = os.path.join(radice, 'raw')
    for nome in sorted(os.listdir(raw)) if os.path.isdir(raw) else []:
        rel = 'raw/' + nome
        if not os.path.isfile(os.path.join(raw, nome)):
            continue
        if nome.endswith('.kb.json'):
            key, ext = nome[:-8], 'kb'
        elif nome.endswith('.txt'):
            key, ext = nome[:-4], 'txt'
        else:
            continue
        e = entry.get(key)
        if e is None and rel not in coperti and nome not in entry:
            f('WARNING', 'orphan-raw-artifact', "%s non ha una entry nel manifest (rieseguire la sync)." % rel)
        elif e is not None:
            src = e.get('source') or 'pdf'
            if ext == 'txt' and src == 'figma':
                f('ERROR', 'sync-adapter-collision', "%s: file .txt con entry source figma." % rel)
            if ext == 'kb' and src == 'pdf':
                f('ERROR', 'sync-adapter-collision', "%s: file .kb.json con entry source pdf." % rel)
            if ext == 'kb' and src != 'figma' and src != 'pdf':
                f('WARNING', 'orphan-raw-artifact', "%s: .kb.json la cui entry non e' source figma." % rel)
    return findings, {'manifest': True, 'entry': len(entry)}


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = [] if findings else ['[%s] OK — %d entry del manifest coerenti con raw/' % (CHECK, stats.get('entry', 0))]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
