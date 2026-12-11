---
title: Componente Chat — chat bot e console per attività agentiche
source: codice di src/components/ui/chat.tsx e story src/stories/ui/chat.stories.tsx (branch feat/chat, PR #5, commit 78b3df6), sessione del 2026-12-11
date: 2026-12-11
type: component-spec
---

# Componente Chat

## Richiesta

L'autore ha chiesto, il 2026-12-11, «una componente chat nella libreria completa stile chat bot come claude code
o chat gpt, potente, pulita snella e veloce da utilizzare anche per le console che rimangono in ascolto sulle
attività agentiche e stampano in maniera reattiva».

## Dove sta

- Sorgente: `src/components/ui/chat.tsx` (un solo file, installabile dal registry shadcn come gli altri componenti).
- Story: `SoliDS/UI/Chat`, generate da `scripts/ui-story-data.mjs` (voce `chat` in `compoundStories`):
  `Assistente`, `ConsoleAgentica`, `Stati`.
- Registry: `registry/solids/chat/chat.tsx`, incluso nel blocco `solids-ui` (`npm run registry:build`).
- Dipendenze: nessuna nuova. Usa `lucide-react` e `Button` di SoliDS.
- Consegna: PR #5 (`feat/chat` → `main`), non ancora unita al 2026-12-11.

## Varianti

Una sola API, due varianti sul root `Chat` (prop `variant`, letta dai figli via context):

- `default`: stile assistente. Messaggi dell'utente a bolla a destra (`bg-surface-container-high`), risposte
  dell'assistente a tutta larghezza, colonna centrata `max-w-3xl`, composer a card in basso.
- `console`: monospace 13 px, righe compatte, per seguire attività agentiche in tempo reale. Eventi con orario,
  livello e sorgente; tool call allineate sulla stessa colonna degli orari; prompt `❯`; marker `›` per i messaggi
  dell'utente.

## Parti esportate

| Parte | Ruolo |
|---|---|
| `Chat` | Root, imposta la variante e il context (`scrollToBottom`). |
| `ChatHeader` | Barra in alto (titolo, azioni). |
| `ChatLiveIndicator` | Pallino + etichetta, `status`: `live` (pulsa), `idle`, `error`. |
| `ChatMessages` | Lista scorrevole con auto-scroll, `role="log"`, pulsante «vai all'ultimo». |
| `ChatMessage` | Messaggio, `from`: `user` / `assistant` / `system` / `tool`; `status`: `streaming` / `complete` / `error`; scorciatoie `avatar`, `name`, `timestamp`, `actions`. |
| `ChatMessageHeader`, `ChatMessageContent`, `ChatMessageActions` | Parti del messaggio per comporlo a mano (`wrap={false}`). |
| `ChatThinking` | Tre puntini «l'agente sta lavorando», `role="status"`. |
| `ChatToolCall`, `ChatToolCallSection` | Chiamata a uno strumento (`<details>` nativo): stato `pending` / `running` / `success` / `error`, nome, riassunto, `meta` (durata), `timestamp`; sezioni input/output in monospace. |
| `ChatEvent` | Riga di log della console: `level` (`debug` / `info` / `success` / `warning` / `error`), `timestamp`, `source`. |
| `ChatCodeBlock` | Blocco di codice con linguaggio e pulsante di copia. |
| `ChatCopyButton` | Pulsante copia con conferma. |
| `ChatEmpty`, `ChatSuggestions`, `ChatSuggestion` | Stato vuoto con suggerimenti cliccabili (`onSelect`). |
| `ChatComposer` | Campo di scrittura con invio e stop. |
| `useChat`, `useStickToBottom`, `useCopyToClipboard` | Hook riusabili. |

## Comportamenti

### Auto-scroll (`ChatMessages` / `useStickToBottom`)

- Segue il contenuto nuovo finché il lettore è in fondo (soglia 48 px, configurabile con `threshold`).
- Osserva le dimensioni con `ResizeObserver`: token in streaming, output degli strumenti che si allunga e immagini
  caricate tardi tengono la vista in fondo senza codice del consumatore. Il riposizionamento avviene prima del
  paint, quindi senza scatti.
- Se il lettore scorre verso l'alto smette di seguire e compare il pulsante «vai all'ultimo» (scroll smooth).
- `ChatComposer`, all'invio, riporta la lista in fondo tramite il context di `Chat`.
- `autoScroll={false}` disattiva il follow; `scrollToBottomLabel={null}` nasconde il pulsante.

### Streaming

- `status="streaming"` su `ChatMessage` mostra un caret lampeggiante dopo l'ultimo blocco (o dopo il testo) e
  imposta `aria-busy`, così gli screen reader non leggono ogni token. Le azioni del messaggio restano nascoste
  finché lo streaming non finisce.
- `status="error"` usa `bg-destructive-container` nella variante default, testo `text-destructive` in console.

### Composer (`ChatComposer`)

- Cresce con il testo fino a `maxRows` righe (default 8, console 4), poi scorre.
- Invio invia, Maiusc+Invio va a capo, Ctrl/⌘+Invio invia sempre; con `loading` il tasto diventa stop e Esc
  chiama `onStop`. Rispetta la composizione IME.
- Controllato (`value` + `onValueChange`) o no (`defaultValue`). `onSubmit` riceve il testo già ripulito e non
  viene chiamato durante `loading`.
- Slot `toolbar` (a sinistra, per allegati o selettori) e `hint` (testo sotto).

### Contenuto e markdown

Il contenuto è un `ReactNode`: si può passare l'output di qualsiasi renderer markdown. `ChatMessageContent`
formatta titoli, paragrafi, liste, link, codice inline, `pre`, tabelle e citazioni. Nessun parser markdown è
incluso nella libreria.

### Prestazioni

- `ChatEvent` e `ChatMessage` sono memoizzati (efficaci quando i figli sono stringhe).
- `ChatEvent` usa `content-visibility: auto`: le righe fuori schermo non vengono disegnate.
- Per log oltre qualche migliaio di righe si consiglia comunque di limitare le righe tenute in memoria o di usare
  una lista virtualizzata.

## Accessibilità

- `role="log"` + `aria-live="polite"` sulla lista; lista scorrevole focalizzabile da tastiera.
- `aria-busy` durante lo streaming; `ChatThinking` con `role="status"`.
- Pulsanti solo-icona con `aria-label` (default in inglese, sovrascrivibili: `sendLabel`, `stopLabel`,
  `scrollToBottomLabel`, `label` di `ChatCopyButton`); icone di stato con `role="img"` e etichetta.
- `motion-reduce`: caret senza lampeggio, spinner rallentato, puntini e pallino senza animazione di movimento.

## Esempio

```tsx
<Chat variant="console">
  <ChatMessages>
    {events.map((e) => (
      <ChatEvent key={e.id} level={e.level} timestamp={e.at} source={e.agent}>{e.text}</ChatEvent>
    ))}
    <ChatToolCall name="bash" summary="npm test" status="running" />
    <ChatMessage from="assistant" status="streaming">{text}</ChatMessage>
  </ChatMessages>
  <ChatComposer onSubmit={send} loading={busy} onStop={abort} />
</Chat>
```

## Verifica fatta il 2026-12-11

- `tsc` pulito sui file nuovi, `npm run build` e build di Storybook riusciti.
- Prove nel browser con Playwright sulle story: lo streaming resta in fondo; lo scroll in alto sospende il follow
  e il pulsante riporta in fondo; la console resta ancorata durante il flusso; la textarea cresce fino a 8 righe;
  nessun errore in console.
- Tema scuro controllato a schermo su `Assistente`, `ConsoleAgentica` e `Stati`: leggibilità, colori di stato,
  riquadro di errore, caret e pulsante «vai all'ultimo» corretti.
- Non verificato: altri temi oltre light e dark, screen reader reali, prestazioni con molte migliaia di righe.

## Scelte di progetto

- Un solo file con tutte le parti, come gli altri componenti composti del registry: chi installa dal registry
  ottiene anche gli hook senza file aggiuntivi.
- `<details>` nativo per le tool call invece di Radix Collapsible: più leggero e accessibile di base.
- Il ruolo del messaggio si chiama `from` e non `role`, per non collidere con l'attributo HTML `role`.
- Etichette di default in inglese, coerenti con gli altri componenti (es. `Close` in `Sheet`); le story usano
  l'italiano passando le etichette.
