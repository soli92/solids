---
skill: lint-checks
leaf_of: lint-checks-wiki-structure.md
section: "wiki-structure"
description: "Check 4bp: ogni agente dichiara un reparto valido nel frontmatter"
---

> Eseguito da `tools/lint/run-deterministic.py` (registrato in `CHECKS`).

# 4bp — Campo `reparto:` degli agenti (always-on, ERROR)

**Eseguibile, non interpretato.**

```bash
python3 tools/lint/check-agent-reparto.py [--root <factory>] [--json] [--strict]
```

**Cosa controlla.** Ogni `.claude/agents/*.md` ha `reparto:` e il valore e' uno degli otto slug in
`REPARTI` (prodotto, sviluppo, qualita, design, conoscenza, esercizio, rilascio, governo). L'elenco
sta in un solo posto, la costante `REPARTI` dello script.

**Non garantisce.** Che il reparto scelto sia quello giusto per l'agente.

**Codici e severita'.** `REPARTO_ASSENTE`, `REPARTO_IGNOTO` (ERROR). Nessuna chiave in `factory.config.yaml`.
