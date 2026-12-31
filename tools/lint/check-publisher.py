#!/usr/bin/env python3
"""Check 4f — coerenza del Publisher (`kanban_publish`, PATTERN §17).

Esecuzione a script della specifica in `.claude/skills/lint-checks-config.md` §4f (migrazione dei
check LLM a script). Legge il blocco `kanban_publish:` di factory.config.yaml, la presenza di
`.claude/agents/<provider>-publisher.md` e `.claude/skills/<provider>-mapping.md`, i campi
`external_id` / `status` di tutti gli artefatti del kanban e le voci `publish` di wiki/log.md.

| Codice | Severita' | Regola |
|---|---|---|
| invalid-publish-provider | ERROR | provider fuori da none/github/gitlab/jira/linear/custom (assente = fuori) |
| invalid-publish-mode | ERROR | provider != none e mode diverso da push-only (assente = diverso) |
| missing-publish-target | ERROR | provider != none e target vuoto |
| missing-publish-auth-env | ERROR | provider != none e auth_env vuoto |
| invalid-batch-limit | WARNING | batch_limit presente ma non intero >= 1 |
| invalid-publish-mapping | ERROR | epic_to / story_to / task_to / sprint_to fuori dai valori ammessi |
| publisher-agent-missing | ERROR | manca `.claude/agents/<provider>-publisher.md` |
| publisher-mapping-missing | ERROR | manca `.claude/skills/<provider>-mapping.md` |
| invalid-external-id-format | ERROR | `external_id` valorizzato non nella forma `<github|gitlab|jira|linear>:<id>` |
| orphan-external-id | WARNING | `external_id` valorizzato con provider none |
| external-id-cross-provider | WARNING | prefisso di `external_id` diverso dal provider configurato |
| unpublished-active-artifact | WARNING | provider != none e non gitlab, `status` in-progress|done, `external_id` assente |
| publish-without-summary | WARNING | una delle ultime 10 voci `publish` del log senza `provider:` o senza `created=N`/`updated=M` |

Regole di no-op: senza blocco `kanban_publish:` nessun finding. Le verifiche «se provider != none»
(target, auth_env, batch_limit, mapping, agente, skill, unpublished-active-artifact) saltano con
provider none o non valido.

Scelte dichiarate dove la specifica e' muta:
- `external_id` assente = chiave mancante, vuota, `null` o `~`. Il prefisso e' la parte prima del
  primo `:`; vale anche per ogni voce dentro `external_id`, quindi `github-milestone:2` (prefisso
  `github-milestone`) e' un formato invalido, mentre `github:milestone/4` e' valido.
- `batch_limit` assente non e' un finding (vale il default 10 dichiarato dalla specifica); presente
  e non valido, WARNING. `mode` e le quattro chiavi di `mapping` assenti sono invece fuori dominio.
- una voce `publish` e' un'intestazione `## [data] publish | ...` di wiki/log.md; il suo corpo arriva
  alla voce successiva. Senza nessuna voce `publish` non c'e' nulla da verificare: nessun finding.
- `status` in-progress si accetta anche come `in_progress`.
- provider `gitlab` (skill `gitlab-mapping`): l'identita' delle issue e' un marcatore `kanban-id:`
  nel corpo e il publisher non scrive `external_id`; unpublished-active-artifact non si applica
  (segnalerebbe ogni artefatto attivo). Un `external_id: gitlab:<n>` scritto a mano resta valido.
- `chiave:  # commento` apre un blocco, non e' un valore; `**Provider:**` del template di
  publisher-protocol vale come `provider:` (confronto senza maiuscole).

Non garantisce: che `target` o `auth_env` siano raggiungibili o che il token esista; che il mapping
sia quello giusto per il provider (solo che sta nell'enum); che i valori di `external_id` puntino a
issue reali; la tracciabilita' fra le voci `publish` e le pubblicazioni effettive.

Uso:
    python3 tools/lint/check-publisher.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4f'
PROVIDER = {'none', 'github', 'gitlab', 'jira', 'linear', 'custom'}
PREFISSI = {'github', 'gitlab', 'jira', 'linear'}
# Providers that never write external_id into the kanban (identity is a marker on the provider side).
NO_EXTERNAL_ID_PROVIDERS = {'gitlab'}
MAPPING = {
    'epic_to': {'milestone', 'issue-label', 'project-column'},
    'story_to': {'issue-label', 'issue-type-story'},
    'task_to': {'issue-label'},
    'sprint_to': {'milestone', 'project-iteration', 'cycle'},
}
ASSENTE = {'', 'null', '~'}
LOG = 'wiki/log.md'


def _valore(grezzo):
    g = grezzo.strip()
    if g.startswith('#'):  # `key:  # comment` opens a block, it is not a value
        return ''
    if g[:1] in ('"', "'"):
        m = re.match(r'^(["\'])(.*?)\1', g)
        return m.group(2) if m else g.strip('"\'')
    return re.split(r'\s+#', g, 1)[0].strip()


def blocco_config(radice, nome):
    """Il blocco `nome:` di factory.config.yaml come dict piatto «chiave.sotto» -> valore (stringa).
    None se il blocco non esiste. Scansione a indentazione: niente PyYAML."""
    path = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(path):
        return None
    out, dentro, pila = {}, False, []
    for riga in lc.leggi(path).splitlines():
        if not dentro:
            if re.match(r'^%s:\s*(#.*)?$' % re.escape(nome), riga):
                dentro, out = True, {}
            continue
        if not riga.strip() or riga.lstrip().startswith('#'):
            continue
        ind = len(riga) - len(riga.lstrip())
        if ind == 0:
            break
        m = re.match(r'^\s*([A-Za-z_][\w-]*):(.*)$', riga)
        if not m:
            continue
        while pila and pila[-1][0] >= ind:
            pila.pop()
        val = _valore(m.group(2))
        chiave = '.'.join([k for _, k in pila] + [m.group(1)])
        if val == '':
            pila.append((ind, m.group(1)))
        else:
            out[chiave] = val
    return out if dentro else None


def _voci_publish(radice):
    path = os.path.join(radice, LOG)
    if not os.path.isfile(path):
        return []
    voci, corrente = [], None
    for riga in lc.leggi(path).splitlines():
        if riga.startswith('## '):
            corrente = None
            if re.match(r'^##\s+\[[^\]]*\]\s+publish\b', riga):
                corrente = [riga]
                voci.append(corrente)
        elif corrente is not None:
            corrente.append(riga)
    return ['\n'.join(v) for v in voci]


def verifica(radice):
    cfg = blocco_config(radice, 'kanban_publish')
    if cfg is None:
        return [], {'attivo': False}
    f = []
    cfgp = 'factory.config.yaml'
    provider = cfg.get('provider', '')
    if provider not in PROVIDER:
        f.append(lc.finding('ERROR', 'invalid-publish-provider', CHECK,
                            'kanban_publish.provider = %r, atteso uno di %s' % (provider, ', '.join(sorted(PROVIDER))), path=cfgp))
    attivo = provider in PROVIDER and provider != 'none'
    # mode conta solo con un publisher attivo: con provider none (derivata appena installata) non si pubblica nulla
    if attivo and cfg.get('mode', '') != 'push-only':
        f.append(lc.finding('ERROR', 'invalid-publish-mode', CHECK,
                            "kanban_publish.mode = %r, atteso 'push-only'" % cfg.get('mode', ''), path=cfgp))
    if attivo:
        if cfg.get('target', '') in ASSENTE:
            f.append(lc.finding('ERROR', 'missing-publish-target', CHECK, 'kanban_publish.target vuoto o assente', path=cfgp))
        if cfg.get('auth_env', '') in ASSENTE:
            f.append(lc.finding('ERROR', 'missing-publish-auth-env', CHECK, 'kanban_publish.auth_env vuoto o assente', path=cfgp))
        if 'batch_limit' in cfg and not (re.fullmatch(r'\d+', cfg['batch_limit']) and int(cfg['batch_limit']) >= 1):
            f.append(lc.finding('WARNING', 'invalid-batch-limit', CHECK,
                                'kanban_publish.batch_limit = %r, atteso intero >= 1 (vale il default 10)' % cfg['batch_limit'], path=cfgp))
        for chiave, ammessi in MAPPING.items():
            v = cfg.get('mapping.' + chiave, '')
            if v not in ammessi:
                f.append(lc.finding('ERROR', 'invalid-publish-mapping', CHECK,
                                    'kanban_publish.mapping.%s = %r, atteso uno di %s' % (chiave, v, ', '.join(sorted(ammessi))), path=cfgp))
        agente = '.claude/agents/%s-publisher.md' % provider
        if not os.path.isfile(os.path.join(radice, agente)):
            f.append(lc.finding('ERROR', 'publisher-agent-missing', CHECK, 'manca %s' % agente, path=cfgp))
        skill = '.claude/skills/%s-mapping.md' % provider
        if not os.path.isfile(os.path.join(radice, skill)):
            f.append(lc.finding('ERROR', 'publisher-mapping-missing', CHECK, 'manca %s' % skill, path=cfgp))

    arts = lc.raccogli_kanban(radice)
    con_ext = 0
    for a in arts:
        fm = a.fm or {}
        ext = lc.testo_di(fm.get('external_id')).strip().strip('"\'')
        if ext.lower() in ASSENTE:
            stato = lc.testo_di(fm.get('status')).strip().replace('_', '-')
            if attivo and provider not in NO_EXTERNAL_ID_PROVIDERS and stato in ('in-progress', 'done'):
                f.append(lc.finding('WARNING', 'unpublished-active-artifact', CHECK,
                                    '%s: %s ma mai pubblicato (external_id assente); /kanban-publish run' % (a.id, stato), path=a.rel))
            continue
        con_ext += 1
        prefisso = ext.split(':', 1)[0] if ':' in ext else ''
        if prefisso not in PREFISSI or not ext.split(':', 1)[1].strip():
            f.append(lc.finding('ERROR', 'invalid-external-id-format', CHECK,
                                '%s: external_id %r non e\' nella forma <github|gitlab|jira|linear>:<id>' % (a.id, ext), path=a.rel))
        elif provider == 'none':
            f.append(lc.finding('WARNING', 'orphan-external-id', CHECK,
                                '%s: external_id %r con kanban_publish.provider none' % (a.id, ext), path=a.rel))
        elif attivo and prefisso != provider:
            f.append(lc.finding('WARNING', 'external-id-cross-provider', CHECK,
                                '%s: external_id %r di un provider diverso da %s (il publisher lo saltera\')' % (a.id, ext, provider),
                                path=a.rel))

    voci = _voci_publish(radice)[-10:]
    for v in voci:
        manca = [n for n, rx in (('provider:', r'provider:'), ('created=N', r'created=\d+'), ('updated=M', r'updated=\d+'))
                 if not re.search(rx, v, re.I)]  # the publisher-protocol template writes **Provider:**
        if manca:
            f.append(lc.finding('WARNING', 'publish-without-summary', CHECK,
                                'voce publish senza %s: %s' % (', '.join(manca), v.splitlines()[0]), path=LOG))
    return f, {'attivo': True, 'provider': provider, 'artefatti': len(arts), 'con_external_id': con_ext, 'voci_publish': len(voci)}


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = ['[%s] %s' % (CHECK, 'nessun blocco kanban_publish: nessun controllo' if not stats['attivo'] else
                         'provider %s, %d artefatti, %d con external_id, %d voci publish esaminate' % (
                             stats['provider'], stats['artefatti'], stats['con_external_id'], stats['voci_publish']))]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:  # console Windows cp1252
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
