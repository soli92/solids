---
name: html-prototype-mapping
description: >-
  Mapping provider-specific per il backend html del Prototype Generation Layer. Genera prototipi HTML self-contained single-file dato uno spec/intent. Invocata da prototype-generation-protocol Fase 2. Fallback terminale garantito: funziona in qualsiasi ambiente, zero dipendenze esterne.
epic_id: EP-035
us_id: US-121
pattern_version: "2.25"
---
# Mapping HTML (provider-specific per backend html T0)

Riferimenti: `backend-resolver` (Fase 0 invoca html come fallback terminale),
`prototype-generation-protocol` (Fase 2 invoca questa skill), PATTERN §26 candidato
(Prototype Generation Layer), `wiki/concepts/prototype-generation-capability.md §INV-6`.

Questa skill e' **provider-specific per il backend `html`**: definisce come trasformare
uno spec/intent in un file `index.html` self-contained interattivo multi-stato. Il
`prototype-generation-protocol` non conosce i dettagli di questa skill — la invoca
passando input strutturato e riceve in output il path del file generato.

---

## Invariante assoluta INV-6 — `single_file: true`

```
INVARIANTE INV-6 (NON OVERRIDABILE):
  backends.html.single_file: true
  → un solo file index.html
  → nessun asset esterno (no CSS separato, no JS separato, no immagini remote)
  → apribile offline in qualsiasi browser standard senza server
```

Questa invariante non puo' essere disabilitata via config. Qualunque tentativo di
generare asset esterni (file `.css` separato, `<link href="cdn-remoto">`, `<script
src="file-esterno">`, immagini `<img src="http://...">`) viola INV-6 e deve essere
prevenuto in Fase 3 (`prototype-generation-protocol §Self-contain check`).

**Unica eccezione ammessa per Tailwind CDN**: la strategy `tailwind-cdn` usa un
`<script src="https://cdn.tailwindcss.com">` inline nel `<head>`. Questo e' l'unico
URL esterno consentito e solo se `css_strategy: tailwind-cdn` (default). Il prototipo
deve comunque essere apribile offline tramite fallback CSS inline nel `<noscript>` o
con uno strato di stile base `<style>` che preserva la leggibilita'.

---

## Input

Ricevuto da `prototype-generation-protocol` Fase 2:

```yaml
spec_source: <path>          # path al design-spec.md dell'ui-designer, oppure null
intent_text: <stringa>       # testo libero dell'utente se spec_source e' null
us_id: <US-NNN | null>       # US di riferimento se presente
tsk_id: <TSK-NNN | null>     # TSK di riferimento se presente
slug: <stringa>              # identificatore slug per il path di output
output_path: <path>          # prototyping.output_path di factory.config.yaml
css_strategy: <stringa>      # tailwind-cdn (default) | inline | vanilla
art_director_active: <bool>  # true se design_intelligence.art_director: true (EP-019)
art_director_tokens:         # presente solo se art_director_active: true
  palette: [...]
  font_family: "..."
  spacing_unit: "..."
  border_radius: "..."
  shadow: "..."
states_hint: [...]           # lista di stati UI richiesti dalla spec (opzionale)
variants: <1..5>             # default 1; > 1 → varianti nello STESSO index.html (INV-6),
                             # vedi references/prototype-generation-protocol/varianti.md
```

Se `spec_source` e' valorizzato, leggi il file e estrai: titolo/scopo, componenti
UI descritti, stati (default/hover/error/empty/ecc.), layout, palette (se presente).
Se `spec_source` e' null, usa `intent_text` come descrizione di alto livello e genera
stati di default ragionevoli.

---

## Output

```yaml
output_file: <output_path>/<slug>/index.html   # file generato
backend: html
marker: HTML_GENERATED                         # sempre emesso a successo
single_file_verified: true                     # confermato da self-contain check
states_covered: [...]                          # lista degli stati implementati
css_strategy_used: <tailwind-cdn|inline|vanilla>
art_director_applied: <bool>
size_bytes: <int>                              # dimensione file generato
```

Il marker `HTML_GENERATED` e' emesso solo dopo la verifica INV-6 (nessun asset
esterno). In caso di violazione rilevata durante la generazione, il generatore deve
correggere inline prima di emettere il marker.

---

## Fase A — Lettura spec/intent

1. Se `spec_source` e' valorizzato:
   - Leggi il file `spec_source` (read-only, INV-3 — non modificarlo).
   - Estrai: titolo componente/schermata, descrizione funzionale, lista stati UI,
     layout (griglia, colonne, aree principali), palette colori (se presente),
     tipografia (se presente), interazioni descritte.
   - Se il file non esiste o e' vuoto: procedi con `intent_text` come fallback.
2. Se `spec_source` e' null o mancante:
   - Usa `intent_text` come descrizione del prototipo.
   - Inferisci stati di default: `default`, `hover`, `error`, `empty` (sempre
     presenti se non diversamente indicato).
3. Combina gli `states_hint` ricevuti con gli stati estratti dallo spec. Deduplica.
   Ordine canonico: `default` → `hover` → `active` → `focus` → `disabled` →
   `error` → `empty` → `success` → stati custom dichiarati nello spec.

---

## Fase B — Selezione strategia CSS

Scegli la strategia in base a `css_strategy`:

| Valore | Comportamento |
|---|---|
| `tailwind-cdn` (default) | `<script src="https://cdn.tailwindcss.com">` nel `<head>` + classi Tailwind nel markup. Aggiungere `<style>` minimo di fallback per uso offline (colori base, spaziatura). |
| `inline` | Tutti gli stili in un unico blocco `<style>` nel `<head>`. Nessun CDN. |
| `vanilla` | `<style>` con CSS vanilla (variabili CSS custom) + classi semantiche. Nessuna utility framework. Massima compatibilita'. |

Se `art_director_active: true`, applica i `art_director_tokens` alla strategia
selezionata:
- `palette` → variabili CSS `--color-primary`, `--color-secondary`, ecc. in `:root`
- `font_family` → `font-family` su `body`
- `spacing_unit` → variabile CSS `--spacing-unit`
- `border_radius` → variabile CSS `--radius`
- `shadow` → variabile CSS `--shadow`

Se `art_director_active: false`, usa la palette di default del template di base
(vedi §Template di base).

---

## Fase C — Generazione HTML

Genera il file `index.html` seguendo il template di base (vedi §Template di base).
Principi guida:

1. **Self-contained**: tutto in un file. Nessun import esterno eccetto Tailwind CDN
   se `css_strategy: tailwind-cdn` (unica eccezione consentita per INV-6).
2. **Multi-stato con JS puro**: implementa la navigazione tra stati con un piccolo
   blocco `<script>` inline. Pattern: `data-state` sull'elemento radice + listener
   su pulsanti/link. Nessun framework JS (React, Vue, ecc.).
3. **Stati cliccabili**: ogni stato deve avere almeno un modo per raggiungere lo
   stato successivo (pulsante, link, input). Lo stato `error` puo' essere raggiunto
   via pulsante "Simula errore". Lo stato `success` via pulsante "Invia" o simile.
4. **Placeholder semantici**: usa commenti HTML `<!-- PLACEHOLDER: <descrizione> -->`
   per le aree che il generatore non puo' riempire con contenuto reale (es. testo
   dinamico, icone specifiche, immagini reali).
5. **Accessibilita' base**: `lang="it"` su `<html>`, `role` ARIA sui componenti
   interattivi, `aria-label` sui pulsanti senza testo, `aria-live` sulle aree di
   feedback.
6. **No auto-valutazione (INV-4)**: il file generato non include commenti che
   valutano la qualita' del prototipo (es. "questo e' un buon design", "miglioramento
   consigliato: ..."). I commenti sono solo segnaposto tecnici e documentazione.

---

## Fase D — Self-contain check (pre-emit)

Prima di emettere `HTML_GENERATED`, verifica:

- [ ] Nessun `<link href="http://...">` o `<link href="https://...">` eccetto
      Tailwind CDN se `css_strategy: tailwind-cdn`.
- [ ] Nessun `<script src="http://...">` o `<script src="https://...">` eccetto
      Tailwind CDN se `css_strategy: tailwind-cdn`.
- [ ] Nessun `<img src="http://...">` o `<img src="https://...">`. Immagini
      rappresentate con placeholder SVG inline o `background-color` con testo
      descrittivo.
- [ ] Nessun `@import url("http://...")` nel CSS.
- [ ] Tutti gli stati dichiarati in `states_covered` sono raggiungibili via
      interazione nel file generato (almeno un trigger per stato).
- [ ] Il file e' un singolo file (nessun file aggiuntivo creato nella stessa directory
      eccetto `index.html`).

Se una o piu' verifiche falliscono: correggi inline il file prima di proseguire.
Non emettere `HTML_GENERATED` fino a che tutte le verifiche passano.

---

## Fase E — Scrittura file

Scrivi il file in `<output_path>/<slug>/index.html`. Crea la directory se non esiste.

Path canonico: `prototyping.output_path` + `/` + `slug` + `/index.html`.

Esempio: se `output_path: "output/prototypes"` e `slug: "login-form"`, il path e':
`output/prototypes/login-form/index.html`.

Emetti l'output YAML (vedi §Output) al caller (`prototype-generation-protocol`).

---

## Template di base

Il template completo (struttura, CSS di base, nav degli stati, `setState`, segnale di pronto) sta in
`references/html-prototype-mapping/template.md`: lo si legge in Fase C e lo si espande con la spec.
Cio' che il template garantisce e che il generatore non toglie:

- `data-pronto` sulla radice `<html>` e `data-pronto-<regione>` su ogni regione che si riempie in tempi suoi
  (contratto §5). La radice passa a `true` solo quando tutte le regioni sono `true`; una regione senza segnale
  non e' misurabile e l'oracolo ricade sul contenuto fermo, dichiarando `stabile: false`.
- Un pannello per stato (`state-panel state-<nome>`) e la nav che li raggiunge tutti.

### Stati obbligatori oltre a quelli canonici

Ogni prototipo con dati vivi o una fonte esterna porta anche questi quattro stati, raggiungibili dalla nav:

| Stato | Che cosa mostra |
|---|---|
| `peggiore` | il caso peggiore dei dati (valori lunghi, molti elementi, campi vuoti) |
| `fonte-guasta` | la fonte risponde con errore o con contenuto non valido; la superficie lo dice |
| `non-osservabile` | il ramo che i dati disponibili non esercitano, dichiarato come tale (contratto §7) |
| `caduta-ritorno` | il canale cade e poi ritorna: la superficie segnala la caduta e, al ritorno, ripristina lo stato della persona |

Un solo file non vuol dire una sola pagina: INV-6 vincola l'artefatto, non le schermate. Un prototipo a piu'
regioni o a piu' viste resta un file, ma ognuna ha il suo segnale di pronto e il suo stato dichiarato.

---

## Gestione stati interattivi — linee guida

### Principio generale

Ogni stato e' un pannello `<div class="state-panel state-<nome>">` nascosto/mostro
via CSS applicato a `[data-state="<nome>"]` sull'elemento `<html>`. Il cambio di
stato avviene via `setState('<nome>')` in JS puro.

### Tipi di stato e trigger canonici

| Stato | Trigger consigliato | Note |
|---|---|---|
| `default` | Caricamento pagina / reset | Stato iniziale |
| `hover` | Pulsante nav "Hover" o `onmouseenter` su elemento | Simula hover interattivo |
| `active` | Click su CTA primaria | Transizione immediata |
| `focus` | Pulsante nav "Focus" o `onfocus` su input | Utile per a11y review |
| `disabled` | Pulsante nav "Disabled" | Form non completato, permessi assenti |
| `loading` | Click su CTA → `setState('loading')` → segnale della fonte → `setState('success')` | Simula async |
| `error` | Pulsante "Simula errore" o validazione form negativa | Mai bloccare il prototipo |
| `empty` | Pulsante nav "Empty" | Nessun dato caricato |
| `success` | Completamento azione | Conferma operazione |

### Pattern multi-step (wizard / stepper)

Per spec che descrivono un flusso multi-step:
- Usa stati `step-1`, `step-2`, ..., `step-N`.
- Ogni pannello ha pulsante "Avanti" → `setState('step-N+1')` e "Indietro" →
  `setState('step-N-1')`.
- L'ultimo step ha pulsante "Conferma" → `setState('success')`.

### Pattern form con validazione inline

- Stato `default`: form vuoto con placeholder.
- Stato `filling`: parzialmente compilato (opzionale, se la spec lo descrive).
- Stato `error`: messaggi di errore inline sotto i campi errati (classe `text-red-600`
  su `<p role="alert">`).
- Stato `success`: messaggio di conferma, form nascosto.

### Simulazione async (loading state)

```javascript
// Nella funzione trigger del pulsante:
setState('loading');
// Il passaggio a success e' guidato dal segnale della fonte, non da un tempo:
fonte.then(function() { setState('success'); pronto('principale'); },
           function() { setState('fonte-guasta'); });
// PLACEHOLDER: `fonte` e' la promessa o l'evento della spec; senza fonte simulata usa un
// pulsante "Completa" che chiama setState('success')
```

---

## Vincoli

- **INV-6 (NON OVERRIDABILE)**: `single_file: true` — un solo file, nessun asset
  esterno, apribile offline. Verificato in Fase D prima dell'emit.
- **INV-3**: read-only verso `spec_source` — il file di spec non viene mai modificato.
- **INV-4**: no self-eval — il file generato non include commenti che valutano la
  qualita' del prototipo.
- **INV-1**: questo backend e' il fallback terminale — deve sempre produrre output
  valido indipendentemente dall'ambiente. Nessun prerequisito esterno richiesto.
- **Varianti** (`variants` > 1): tutte nello stesso `index.html` (un `<template>` per
  direzione + selettore neutro); mai un file per variante. Dettaglio in `varianti.md`.
- **Nessun framework JS**: solo JS vanilla in `<script>` inline. Nessun import di
  librerie (React, Vue, Alpine.js, ecc.).
- **Path output**: sempre in `<prototyping.output_path>/<slug>/index.html`. Il
  generatore non scrive in altri path.
- **Placeholder espliciti**: i commenti `<!-- PLACEHOLDER: ... -->` sono il
  contratto di estensibilita' del template. Il generatore LI SOSTITUISCE con contenuto
  reale derivato dalla spec; NON li lascia nel file finale salvo dove il contenuto e'
  genuinamente indeterminato.

---

## Cross-link

- `references/contratto-di-misura.md` §5, §7 — segnale di pronto e rami non osservabili.
- `references/html-prototype-mapping/template.md` — template di base.

- `backend-resolver` — Fase 0 di `prototype-generation-protocol`: seleziona `html`
  come backend (BACKEND_RESOLVED o BACKEND_DEGRADED). E' il caller indiretto di questa
  skill tramite `prototype-generation-protocol`.
- `prototype-generation-protocol` — Fase 2: invoca direttamente questa skill con
  l'input strutturato descritto in §Input. Fase 3 esegue il self-contain check che
  complementa la Fase D di questa skill.
- `wiki/concepts/prototype-generation-capability.md §INV-6` — invariante di
  self-containment, source of truth normativa.
- `wiki/sources/2026-07-01-prototype-generation-capability.md §Concetto cardine` —
  descrizione del tier T0 html e del posizionamento nella cascata backend.
- Analogia strutturale: `github-mapping` (EP-035 riusa il pattern publisher:
  protocollo provider-agnostic + skill provider-specific).

[^src: wiki/concepts/prototype-generation-capability.md §INV-6]
[^src: wiki/sources/2026-07-01-prototype-generation-capability.md §2. Concetto cardine]
[^src: management/kanban/EP-035-prototype-generation-layer/US-121-backend-html-t0-mvp/US-121.md §Business Rules]
