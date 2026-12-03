#!/usr/bin/env python3
"""Check 4bp — ogni agente dichiara il proprio `reparto:` e il valore e' uno degli otto reparti.

La mappa agente -> reparto vive nel campo `reparto:` del frontmatter di `.claude/agents/*.md`.
L'elenco degli otto reparti (slug -> nome esteso) sta in `REPARTI`, in questo file e in nessun
altro posto: chi ne ha bisogno (il collettore dei reparti della plancia) lo importa da qui.

- REPARTO_ASSENTE (ERROR): agente senza `reparto:` nel frontmatter (o con valore vuoto).
- REPARTO_IGNOTO (ERROR): `reparto:` che non e' nessuno degli otto slug.

Non garantisce: che il reparto assegnato sia quello giusto per l'agente (la scelta e' di chi
compila la mappa); che l'agente sia effettivamente in uso.

Uso:
    python3 tools/lint/check-agent-reparto.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4bp'

#: slug -> nome esteso. Fonte unica dei reparti.
REPARTI = {
    'prodotto': 'Prodotto e pianificazione',
    'sviluppo': 'Sviluppo',
    'qualita': 'Qualità',
    'design': 'Design',
    'conoscenza': 'Conoscenza',
    'esercizio': 'Esercizio',
    'rilascio': 'Rilascio',
    'governo': 'Governo e costi',
}


def verifica(radice):
    stats = {'agenti': 0}
    findings = []
    cartella = os.path.join(radice, '.claude', 'agents')
    nomi = sorted(f for f in os.listdir(cartella) if f.endswith('.md')) if os.path.isdir(cartella) else []
    for nome in nomi:
        rel = os.path.join('.claude', 'agents', nome)
        fm = lc.frontmatter(os.path.join(radice, rel)) or {}
        agente = lc.testo_di(fm.get('name')) or nome[:-3]
        reparto = lc.testo_di(fm.get('reparto')).strip().strip('"\'')
        stats['agenti'] += 1
        if not reparto:
            findings.append(lc.finding('ERROR', 'REPARTO_ASSENTE', CHECK,
                                       '%s: nessun `reparto:` nel frontmatter' % agente, path=rel))
        elif reparto not in REPARTI:
            findings.append(lc.finding('ERROR', 'REPARTO_IGNOTO', CHECK,
                                       '%s: `reparto: %s` non e\' uno degli otto reparti (%s)' % (
                                           agente, reparto, ', '.join(REPARTI)), path=rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not findings:
        diag.append('[%s] OK — %d agenti, ognuno con un reparto valido' % (CHECK, stats['agenti']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:  # console Windows cp1252 (TSK-1167)
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:  # script copiato da solo (test, snapshot): nessun lint_comune accanto
        pass
    sys.exit(main())
