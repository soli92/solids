#!/usr/bin/env python3
"""Check 4br — repo paths quoted in the `.claude` units exist (EP-133, US-504, TSK-1403).

v2.51 rollout: `.claude/commands/plancia.md` quoted `visual/collectors/reparti.py` and
`.claude/skills/references/contratto-di-misura.md` quoted `tools/a11y/oracoli/`, both removed in EP-129.
Check 4ai only reads skill and command references, so nobody saw them.

- UNIT_PATH_MISSING (WARNING): a path between single backticks in `.claude/{commands,skills,agents}/**.md`
  that does not exist under the root.

Candidates: a backtick token without spaces whose first segment is one of the code folders the
framework ships (`PERIMETER`); a `:line` suffix, a `::test` node id and a trailing `/` are dropped. Not
candidates: tokens with placeholders (`<x>`, `*`, `{}`, `$`, `YYYY`, `AAAA`, `…`, `my-`, ...) and runtime
data folders (`memory/`, `analytics/`, `raw/`, `wiki/`, ...), which belong to the derivative. Out of the
perimeter: the history pages of `/factory-bootstrap` (`references/factory-bootstrap/`).

Not findings:
- paths that the factory's `.gitignore` ignores (operator registries, certificates, local settings);
- paths whose line, or the next one, says they were removed or are planned (`tolto`, `rimosso`, `removed`,
  `futuro`, ...): a unit may name a file that is gone, if it says so;
- the paths of `EXPECTED_ABSENT`, each with its reason;
- in a derivative (`version_coherence.profile` other than `framework`), paths it does not receive
  (outside `SYNC_PATHS` of `tools/factory_scope.py`, or master-only).

Does not guarantee: paths written without backticks, in links or in prose; that a path that exists is
the right one; a file present only in the working tree (not committed) passes.

Usage:
    python3 tools/lint/check_unit_paths.py [--root <factory>] [--json] [--strict]
Exit code: 0 even with findings (no ERROR emitted).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4br'
UNIT_DIRS = ('.claude/commands', '.claude/skills', '.claude/agents')
HISTORY = ('.claude/commands/references/factory-bootstrap/',)
PERIMETER = ('tools', 'visual', 'voice', 'tests', '.claude', 'scripts', 'adapters', 'installers', 'schemas',
             'meta-prompts')
TOKEN = re.compile(r'(?<!`)`([^`\s]+)`(?!`)')
NOT_A_PATH = re.compile(r'[<>*{}$\[\]|?"\'(),]|\.\.\.|://')
PLACEHOLDER = re.compile(r'YYYY|AAAA|MMGG|v2-XX|/vX/|\bmy-|…|\bNNN\b|/[xy]\.md$|path/to')
MARKER = re.compile(r'\b(?:tolt[aoie]|rimoss[aoie]|cancellat[aoie]|removed|deleted|futur[oaie])\b', re.I)
EXPECTED_ABSENT = {
    '.claude/agents/.archive': 'created by /topology when it archives an agent',
    '.claude/specialists': 'layout of an external factory read by /refactor --external',
    '.claude/skills/references/dispatch-policy/preflight-locale.md': 'file of the derivative, optional',
    'tools/lint/checks_locali.py': 'file of the derivative, optional (local lint checks)',
}


def _profile(root):
    path = os.path.join(root, 'factory.config.yaml')
    text = lc.leggi(path) or ''
    m = re.search(r'^version_coherence:[^\n]*\n(?:[ \t]+[^\n]*\n|[ \t]*\n)*?[ \t]+profile:\s*"?([a-z]+)"?',
                  text, re.M)
    return m.group(1) if m else 'derived'


def _received_by_derivative(root):
    """Predicate on a repo path: True if a derivative receives it (None = no scope module)."""
    sys.path.insert(0, os.path.join(root, 'tools'))
    try:
        from factory_scope import SYNC_PATHS, is_meta_only  # noqa: PLC0415
    except ImportError:
        return lambda rel: rel.split('/')[0] in ('.claude', 'tools', 'voice', 'visual')
    finally:
        sys.path.pop(0)
    return lambda rel: not is_meta_only(rel) and any(
        rel == p or rel.startswith(p.rstrip('/') + '/') for p in SYNC_PATHS)


def _ignored(root, paths):
    if not paths:
        return set()
    probe = sorted({p for q in paths for p in (q, q + '/')})
    try:
        r = subprocess.run(['git', '-C', root, 'check-ignore', '--no-index', '--stdin'], input='\n'.join(probe),
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
    except OSError:
        return set()
    return {line.rstrip('/') for line in r.stdout.splitlines() if line.strip()}


def candidate(token):
    """The repo path a backtick token names, or None."""
    if NOT_A_PATH.search(token) or PLACEHOLDER.search(token):
        return None
    s = token.split('::')[0]
    s = re.sub(r':\d+(?:-\d+)?$', '', s).split('#')[0].rstrip('/.')
    if s.startswith('./'):
        s = s[2:]
    if '/' not in s or s.split('/')[0] not in PERIMETER:
        return None
    return s


def units(root):
    for d in UNIT_DIRS:
        for base, _dirs, files in os.walk(os.path.join(root, d)):
            for name in sorted(files):
                if name.endswith('.md'):
                    rel = os.path.relpath(os.path.join(base, name), root).replace(os.sep, '/')
                    if not rel.startswith(HISTORY):
                        yield rel


def verifica(root):
    stats = {'units': 0, 'paths': 0, 'missing': 0}
    received = None if _profile(root) == 'framework' else _received_by_derivative(root)
    missing = []
    for rel in units(root):
        stats['units'] += 1
        lines = (lc.leggi(os.path.join(root, rel)) or '').splitlines()
        for i, line in enumerate(lines):
            for m in TOKEN.finditer(line):
                path = candidate(m.group(1))
                if not path:
                    continue
                stats['paths'] += 1
                if os.path.exists(os.path.join(root, path)) or path in EXPECTED_ABSENT:
                    continue
                if received and not received(path):
                    continue
                if MARKER.search(line) or (i + 1 < len(lines) and MARKER.search(lines[i + 1])):
                    continue
                missing.append((rel, i + 1, path))
    ignored = _ignored(root, [p for _, _, p in missing])
    findings = []
    for rel, n, path in missing:
        if path in ignored:
            continue
        stats['missing'] += 1
        findings.append(lc.finding('WARNING', 'UNIT_PATH_MISSING', CHECK,
                                   '%s:%d cita `%s`, che non esiste: correggi il percorso o di\' che e\' stato tolto'
                                   % (rel, n, path), path=rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = ['[%s] %d unita\', %d percorsi citati: %d inesistenti'
            % (CHECK, stats['units'], stats['paths'], stats['missing'])]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:  # Windows cp1252 console (TSK-1167)
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
