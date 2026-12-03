---
skill: lint-checks
leaf_of: lint-checks-wiki-structure.md
section: "wiki-structure"
description: "Check 4bq: l'approvazione di una pagina wiki copre ancora il suo contenuto"
---

> Eseguito da `tools/lint/run-deterministic.py` (registrato in `CHECKS`).

# 4bq — Approvazione corrente (always-on, WARNING/INFO, EP-127)

**Eseguibile, non interpretato.**

```bash
python3 tools/lint/check_approvazione_corrente.py [--root <factory>] [--json] [--strict]
```

**Cosa controlla.** `/promote` a `approved` scrive `approved_at:` (skill `promote-status`). Una pagina
`approved` con `updated:` successivo al giorno di `approved_at:`, o con una sezione
`## Aggiornamenti (vYYYY-MM-DD)` di data successiva, non e' piu' quella approvata.

**Codici e severita'.** `APPROVAZIONE_NON_CORRENTE` (WARNING), `APPROVED_AT_ILLEGGIBILE` (WARNING),
`APPROVAZIONE_SENZA_DATA` (INFO). La pagina resta `approved`: rilettura e nuovo `/promote`, o
deprecazione, sono del maintainer. Nessuna chiave in `factory.config.yaml`.

**Non garantisce.** Granularita' del giorno: una modifica nello stesso giorno dell'approvazione non si
vede. Non legge la history git: un corpo cambiato senza aggiornare `updated:` sfugge (lo vede semmai 4ag).
Non dice se la modifica cambia il senso della pagina.
