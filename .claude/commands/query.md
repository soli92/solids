---
description: Risponde a una domanda NL leggendo solo wiki/. Flag --ephemeral per non salvare.
argument-hint: "<domanda> [--ephemeral] [--private] [--save-private]"
---

Se `wiki_search.enabled: true` in `factory.config.yaml`, prima di invocare l'agente cerca le pagine
pertinenti con l'indice full-text della wiki (a flag spento salta il passo: R.WS2, nessuna
directory `.wiki-search/` creata):

```bash
python3 tools/wiki-search/fts_index.py search "<domanda>" --top 8 --json --refresh
```

L'indice si costruisce da solo alla prima ricerca (pochi secondi). Se il comando fallisce, prosegui senza.

Invoca l'agente `wiki-query` via `Agent`, passando la domanda e, se la ricerca ha prodotto risultati,
l'elenco JSON delle pagine trovate (path, sezione, snippet): l'agente le legge per prime.

Default: la risposta viene salvata in `wiki/query/YYYY-MM-DD-<slug>.md`.
Con `--ephemeral`: rispondi solo in chat, nessuna scrittura su disco (l'entry su `wiki/log.md` viene comunque appesa).

## Modo `--private` (wiki privata dell'operatore)

Solo se `private_wiki` e' acceso e il profilo lo consente (`consultabile` o `custom`; `--save-private`
solo `custom`). La sessione principale (che ha Bash) lancia il punto d'ingresso deterministico, senza
modello, e **non** i passi di ricerca sopra:

```bash
python3 tools/private_wiki/query.py "<domanda>" --private [--save-private] --json
```

- l'output ha **due liste distinte**, `shared` e `private`, con `origine: shared|private` su ogni riga:
  presentale come due elenchi, mai fuse in un unico ranking; le pagine private si citano col path privato
  (campo `citazione`);
- se il comando esce con errore (path privato assente, profilo che non lo consente) riporta l'errore
  all'utente: mai presentarlo come «zero risultati»;
- la risposta e' **effimera**: non si salva in `wiki/query/` e non si appende nulla a `wiki/log.md`,
  nemmeno con un'entry anonima. `--save-private` salva solo in `<path privato>/query/<slug>.md`, con
  `derivata_da: [slug privati]`, ed e' scritto dal punto d'ingresso, non dall'agente;
- consegna all'agente `wiki-query` le due liste gia' pronte (l'agente non ha Bash e non legge il path
  privato da solo), oppure rispondi direttamente da esse.

Limite, non garanzia: la separazione e' su disco e nelle liste; che cosa si faccia poi della risposta
(incollarla in una pagina condivisa) resta fuori dal controllo di questo comando. A proteggere i commit
e' la barriera di uscita, non questo testo.

Regola assoluta: rispondi SOLO da `wiki/` (con `--private`, da `wiki/` e dalle sole liste del punto d'ingresso). Se l'informazione non c'è, dillo esplicitamente e suggerisci un ingest dei raw che la coprirebbero. Mai inventare citazioni.

Se la risposta è candidata a essere ri-asked → proponi di promuoverla a `wiki/syntheses/<question-slug>.md`.
