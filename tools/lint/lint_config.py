"""Lettura minima di `factory.config.yaml` per i check della famiglia config (4c, 4d, 4e, 4v).

Parser a righe, senza PyYAML: lo stesso file da' lo stesso risultato su ogni macchina.
Legge scalari top-level, blocchi top-level, sotto-chiavi di un blocco e le entry di `code_paths`.
"""
from __future__ import annotations

import re


def _pulisci(v):
    v = v.strip()
    if not v:
        return ''
    if v[0] in '"\'':
        chiusa = v.find(v[0], 1)
        return v[1:chiusa] if chiusa > 0 else v[1:]
    return v.split(' #', 1)[0].strip()


def scalare(testo, chiave):
    """Valore di `chiave:` non indentata; None se assente. Il vuoto esplicito (`""`) torna ''."""
    m = re.search(r'^%s:[ \t]*(.*)$' % re.escape(chiave), testo, re.M)
    return None if not m else _pulisci(m.group(1))


def blocco(testo, chiave):
    """Righe indentate del blocco top-level `chiave:`; None se assente (commenti inclusi)."""
    m = re.search(r'^%s:[ \t]*(?:#.*)?\n((?:[ \t]+[^\n]*\n?|[ \t]*\n)*)' % re.escape(chiave), testo, re.M)
    return None if not m else m.group(1).splitlines()


def sotto(righe, chiave):
    """Valore di `chiave:` al primo livello di indentazione del blocco; None se assente."""
    if righe is None:
        return None
    ind = [len(r) - len(r.lstrip()) for r in righe if r.strip() and not r.lstrip().startswith('#')]
    base = min(ind) if ind else 0
    for r in righe:
        m = re.match(r'^ {%d}%s:[ \t]*(.*)$' % (base, re.escape(chiave)), r)
        if m:
            return _pulisci(m.group(1))
    return None


def chiavi_sotto(righe):
    """Coppie (chiave, valore) del primo livello del blocco, commenti esclusi."""
    out = []
    ind = [len(r) - len(r.lstrip()) for r in righe or [] if r.strip() and not r.lstrip().startswith('#')]
    base = min(ind) if ind else 0
    for r in righe or []:
        m = re.match(r'^ {%d}([A-Za-z_][\w-]*):[ \t]*(.*)$' % base, r)
        if m:
            out.append((m.group(1), _pulisci(m.group(2))))
    return out


def lista_inline(v):
    if not v or not v.startswith('['):
        return []
    return [x.strip().strip('"\'') for x in v[1:v.rfind(']')].split(',') if x.strip()]


def code_paths(testo):
    """Entry di `code_paths:` come lista di dict {name, path, layers[]}."""
    righe = blocco(testo, 'code_paths') or []
    out, cur = [], None
    for r in righe:
        if r.lstrip().startswith('#'):
            continue
        m = re.match(r'^\s{2}-\s+(\w+):[ \t]*(.*)$', r)
        if m:
            cur = {}
            out.append(cur)
            r = '    %s: %s' % (m.group(1), m.group(2))
        m = re.match(r'^\s{4}(name|path|layers):[ \t]*(.*)$', r)
        if m and cur is not None:
            if m.group(1) == 'layers':
                cur['layers'] = lista_inline(m.group(2).split(' #', 1)[0].strip())
            else:
                cur[m.group(1)] = _pulisci(m.group(2))
    return out
