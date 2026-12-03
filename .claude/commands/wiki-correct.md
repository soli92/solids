---
description: Corregge un fatto nella wiki — piano in sola lettura (autorevole, ripetizioni, storiche, escluse), poi applicazione atomica col token del piano. Pagine review/approved solo via ## Aggiornamenti (§7 r.7). Core, su invocazione esplicita. EP-127.
argument-hint: "--superato \"<testo>\" --nuovo \"<testo>\" --autorevole wiki/<pagina>.md --fonte <path|url>"
---

Procedura: skill `wiki-correct-protocol`. Strumento deterministico: `tools/wiki/wiki_correct.py`.

## Disponibilita'

Capability core, senza flag (decisione del maintainer 2026-12-02): l'invocazione esplicita e' la volonta'
esplicita, e il gate e' il piano mostrato e confermato, legato all'applicazione dal token.

## Argomenti (tutti obbligatori)

- `--superato "<testo>"`: il testo esatto da sostituire (minimo 4 caratteri, nessuna ricerca per parole chiave).
- `--nuovo "<testo>"`: il testo esatto che lo sostituisce; la frase deve restare di senso compiuto.
- `--autorevole wiki/<pagina>.md`: la pagina che porta il fatto. Mai dedotta: se l'utente non la indica, chiedila.
- `--fonte <path|url>`: la fonte del fatto nuovo (§7 r.3). Senza fonte il fatto e' un'ipotesi: chiedila.

## Esecuzione

1. **Piano** (mai saltato, §7 r.6):
   `python3 tools/wiki/wiki_correct.py --superato ... --nuovo ... --autorevole ... --fonte ...`
   Mostra in chat la tabella per classe, i motivi, il diff e il token. **STOP**: attendi conferma esplicita.
2. **Applicazione**, solo dopo il «si'» dell'utente sul piano mostrato:
   lo stesso comando con `--applica <token>`. Exit 2 = il piano e' cambiato o un file e' stato modificato
   da altri dopo la lettura: nessun file scritto; rifai il piano e mostralo di nuovo, non ritentare alla cieca.
3. Riporta i file scritti e la voce `correct` aggiunta in coda a `wiki/log.md`. Non committare se l'utente
   non lo chiede.

## Cosa non fa

- Non tocca le pagine storiche (raw/, sources/, incidents/, decisions/, query/, lint/, log, gaps, file datati,
  status superseded/deprecated/done) ne' `wiki/index.md` e `wiki/purpose.md`.
- Non riscrive il corpo delle pagine `review`/`approved`: aggiunge `## Aggiornamenti (vYYYY-MM-DD)`, e il
  check 4bq segnalera' che l'approvazione non e' piu' corrente.
- Non mette lock e non committa: due scritture concorrenti danno un conflitto rilevato, non risolto.
