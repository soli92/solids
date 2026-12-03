#!/usr/bin/env python3
"""Check 4bq — l'approvazione di una pagina wiki copre ancora il suo contenuto (EP-127, US-480).

`/promote` a `approved` scrive `approved_at:` (ISO 8601). Una pagina `approved` che cambia dopo quel
giorno non e' piu' quella approvata: il check lo segnala, la pagina resta `approved` e decide il
maintainer (rilettura e nuovo `/promote`, o deprecazione).

- APPROVAZIONE_NON_CORRENTE (WARNING): `updated:` successivo al giorno di `approved_at:`, oppure una
  sezione `## Aggiornamenti (vYYYY-MM-DD)` con data successiva (la scrive anche `/wiki-correct`).
- APPROVAZIONE_SENZA_DATA (INFO): pagina `approved` senza `approved_at:`.
- APPROVED_AT_ILLEGGIBILE (WARNING): `approved_at:` presente ma non e' una data ISO.

Non garantisce: granularita' del giorno, quindi una modifica nello stesso giorno dell'approvazione
non si vede; non legge la history git (un corpo cambiato senza aggiornare `updated:` sfugge, e lo
segnala semmai il check di staleness 4ag); non dice se la modifica cambia il senso della pagina.

Uso:
    python3 tools/lint/check_approvazione_corrente.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding (nessun ERROR emesso).
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4bq'
DATA = re.compile(r'(\d{4}-\d{2}-\d{2})')
AGGIORNAMENTI = re.compile(r'^## Aggiornamenti \(v(\d{4}-\d{2}-\d{2})\)', re.M)


def giorno(valore):
    m = DATA.match(lc.testo_di(valore).strip().strip('"\''))
    return m.group(1) if m else None


def verifica(radice):
    stats = {'approvate': 0, 'non_correnti': 0, 'senza_data': 0}
    findings = []
    wiki = os.path.join(radice, 'wiki')
    for base, _dirs, files in os.walk(wiki):
        for nome in sorted(files):
            if not nome.endswith('.md'):
                continue
            path = os.path.join(base, nome)
            rel = os.path.relpath(path, radice).replace(os.sep, '/')
            fm = lc.frontmatter(path) or {}
            if lc.testo_di(fm.get('status')).strip().strip('"\'').lower() != 'approved':
                continue
            stats['approvate'] += 1
            grezzo = fm.get('approved_at')
            if not lc.testo_di(grezzo).strip():
                stats['senza_data'] += 1
                findings.append(lc.finding('INFO', 'APPROVAZIONE_SENZA_DATA', CHECK,
                                           '%s: approved senza approved_at:, non si sa se il contenuto e\' '
                                           'quello approvato' % rel, path=rel))
                continue
            approvata = giorno(grezzo)
            if not approvata:
                findings.append(lc.finding('WARNING', 'APPROVED_AT_ILLEGGIBILE', CHECK,
                                           '%s: approved_at: %r non e\' una data ISO' % (rel, lc.testo_di(grezzo)),
                                           path=rel))
                continue
            motivi = []
            aggiornata = giorno(fm.get('updated'))
            if aggiornata and aggiornata > approvata:
                motivi.append('updated: %s' % aggiornata)
            testo = lc.leggi(path) or ''
            dopo = sorted({d for d in AGGIORNAMENTI.findall(testo) if d > approvata})
            if dopo:
                motivi.append('Aggiornamenti del %s' % ', '.join(dopo))
            if motivi:
                stats['non_correnti'] += 1
                findings.append(lc.finding('WARNING', 'APPROVAZIONE_NON_CORRENTE', CHECK,
                                           '%s: approvata il %s, cambiata dopo (%s): rileggere e ripromuovere'
                                           % (rel, approvata, '; '.join(motivi)), path=rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = ['[%s] %d pagine approved: %d non correnti, %d senza approved_at'
            % (CHECK, stats['approvate'], stats['non_correnti'], stats['senza_data'])]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:  # console Windows cp1252 (TSK-1167)
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
