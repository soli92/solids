---
name: wiki-correct-protocol
description: Protocollo di /wiki-correct (EP-127) — porta un fatto corretto nella pagina autorevole e nelle pagine che lo ripetono, senza toccare le storiche, con piano in sola lettura e applicazione atomica col token. Core, su invocazione esplicita.
---
# Protocollo `/wiki-correct`

Riferimenti: `tools/wiki/wiki_correct.py` (strumento), `wiki-log-entry` (template `correct`),
`promote-status` (`approved_at`, check 4bq), PATTERN §7 r.3, r.5, r.6, r.7, r.12.

## Quando

Un fatto e' cambiato (un limite, una versione, una decisione superata) e la wiki ripete quello vecchio.
Non serve per: aggiungere conoscenza nuova (ingest), termini incoerenti o claim senza fonte
(`/sweep-reviews`), errori meccanici (`/heal`).

## Chi lo esegue

Lo strumento e' deterministico (nessuna inferenza): lo esegue la **sessione principale** per conto
dell'Analyst, come le azioni deterministiche della plancia (ADR-EP121-001). Il `wiki-keeper` non ha
Bash (check 4bk: legge contenuto non fidato): quando durante un ingest o uno sweep trova un fatto
superato, **propone** il comando con i quattro argomenti nel suo report, non lo esegue.

## Classi

| Classe | Quali file | Effetto |
|---|---|---|
| autorevole | la pagina di `--autorevole` | fatto nuovo con `[^src: <fonte>]` |
| ripetizione | pagine vive di `wiki/` che ripetono `--superato` fuori dalle parti protette | `<nuovo> ([[autorevole]])` |
| storica | `raw/`, `wiki/sources|incidents|decisions|query|lint/`, `wiki/log*.md`, `wiki/gaps.md`, data nel nome, status superseded/deprecated/done/archived | mai toccata |
| esclusa | symlink, non UTF-8, `wiki/index.md`, `wiki/purpose.md`, occorrenze solo in parti protette | mai toccata |

Parti protette: frontmatter, blocchi di codice, codice inline, `[[wikilink]]`, target dei link,
URL, commenti HTML, citazioni `[^...]`, occorrenze gia' dentro il testo nuovo.

## Regola per stato (§7 r.7)

- `draft`: correzione nel corpo, `updated:` a oggi.
- `review`, `approved` e stati fuori terna: corpo invariato; voce in `## Aggiornamenti (vYYYY-MM-DD)`
  (aggiunta o estesa) con fatto superato, nuovo e fonte. Sulle `approved` il check 4bq segnalera'
  «approvazione non corrente»: e' l'effetto voluto, la rilettura resta del maintainer.

## Procedura

1. Raccogli i quattro argomenti; chiedi quelli mancanti (mai dedurre autorevole o fonte).
2. Piano: lancia lo script senza `--applica`, mostra tabella, motivi, diff e token. **STOP.**
3. Controlla con l'utente le righe che contano: una `storica` che dovrebbe cambiare (allora il fatto va
   corretto a mano con una nuova voce, non riscrivendo la storia), una `ripetizione` che non c'entra
   (allora `--superato` e' troppo generico: allungalo).
4. Solo dopo conferma: `--applica <token>`. Exit 2 → rifai il piano e mostralo di nuovo.
5. Riporta file scritti e voce di log. Nessun commit senza richiesta.

## Exit

0 piano prodotto o applicato · 1 rifiuto (superato corto o troppo frequente, autorevole
storica/esclusa/assente/fuori da wiki/, fonte vuota) · 2 token non valido, file cambiato, I/O.

## Anti-pattern

| Anti-pattern | Correzione |
|---|---|
| Applicare senza mostrare il piano | Vietato (§7 r.6): il token esiste per legare l'applicazione al piano letto. |
| Ritentare `--applica` dopo exit 2 con lo stesso token | Vietato: rifai il piano, qualcuno ha scritto nel frattempo. |
| Sostituire il fatto col solo wikilink | Lo strumento non lo fa: la ripetizione porta sempre `--nuovo`. |
| Correggere una pagina storica a mano per «allinearla» | Vietato: la storia dice cosa si sapeva allora. |
