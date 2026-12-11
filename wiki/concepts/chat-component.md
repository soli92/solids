---
id: chat-component
type: concept
title: "Componente Chat (chat bot e console agentiche)"
status: approved
created: 2026-12-11
updated: 2026-12-11
approved_at: 2026-12-11T12:52:08+01:00
sources:
  - "raw/2026-12-11-componente-chat.md"
---

# Componente Chat

Componente React `Chat` (`src/components/ui/chat.tsx`) per interfacce a chat bot (stile Claude Code / ChatGPT) e per console che restano in ascolto di attivita' agentiche e stampano in modo reattivo. Richiesto dall'autore il 2026-12-11; consegnato nella PR #5 (`feat/chat` → `main`), non ancora unita a quella data.[^src: raw/2026-12-11-componente-chat.md §Richiesta] Inventario generale: [[component-inventory]]. Sorgente documentale: [[sources/componente-chat]].

## Dove sta

- Sorgente: un solo file `src/components/ui/chat.tsx`, installabile dal registry shadcn come gli altri componenti.[^src: raw/2026-12-11-componente-chat.md §Dove sta]
- Story `SoliDS/UI/Chat`: `Assistente`, `ConsoleAgentica`, `Stati`, generate da `scripts/ui-story-data.mjs` (voce `chat` in `compoundStories`).[^src: raw/2026-12-11-componente-chat.md §Dove sta]
- Registry: `registry/solids/chat/chat.tsx`, nel blocco `solids-ui` (`npm run registry:build`). Nessuna dipendenza nuova: usa `lucide-react` e `Button` di SoliDS.[^src: raw/2026-12-11-componente-chat.md §Dove sta]

## Varianti

Una sola API, due varianti sul root (`variant`, letta dai figli via context):[^src: raw/2026-12-11-componente-chat.md §Varianti]

- `default`: stile assistente. Messaggi utente a bolla a destra (`bg-surface-container-high`), risposte a tutta larghezza, colonna centrata `max-w-3xl`, composer a card in basso.
- `console`: monospace 13 px, righe compatte; eventi con orario, livello e sorgente; tool call allineate alla colonna degli orari; prompt `❯`, marker `›` per l'utente.

## Parti esportate

| Parte | Ruolo |
|---|---|
| `Chat` | Root: variante e context (`scrollToBottom`) |
| `ChatHeader` | Barra in alto |
| `ChatLiveIndicator` | Pallino + etichetta; `status`: `live` (pulsa), `idle`, `error` |
| `ChatMessages` | Lista scorrevole con auto-scroll, `role="log"`, pulsante «vai all'ultimo» |
| `ChatMessage` | `from`: `user`/`assistant`/`system`/`tool`; `status`: `streaming`/`complete`/`error`; scorciatoie `avatar`, `name`, `timestamp`, `actions` |
| `ChatMessageHeader`, `ChatMessageContent`, `ChatMessageActions` | Composizione a mano (`wrap={false}`) |
| `ChatThinking` | Tre puntini, `role="status"` |
| `ChatToolCall`, `ChatToolCallSection` | `<details>` nativo; stato `pending`/`running`/`success`/`error`; sezioni input/output monospace |
| `ChatEvent` | Riga di log console: `level` (`debug`/`info`/`success`/`warning`/`error`), `timestamp`, `source` |
| `ChatCodeBlock`, `ChatCopyButton` | Codice con linguaggio e copia |
| `ChatEmpty`, `ChatSuggestions`, `ChatSuggestion` | Stato vuoto con suggerimenti (`onSelect`) |
| `ChatComposer` | Campo di scrittura con invio e stop |
| `useChat`, `useStickToBottom`, `useCopyToClipboard` | Hook riusabili |

[^src: raw/2026-12-11-componente-chat.md §Parti esportate]

## Comportamenti

- **Auto-scroll**: segue il contenuto finche' il lettore e' in fondo (soglia 48 px, `threshold`); osserva le dimensioni con `ResizeObserver` (token in streaming, output di strumenti, immagini tardive) e riposiziona prima del paint. Se il lettore sale, il follow si sospende e compare «vai all'ultimo». `autoScroll={false}` lo disattiva, `scrollToBottomLabel={null}` nasconde il pulsante; `ChatComposer` riporta in fondo all'invio.[^src: raw/2026-12-11-componente-chat.md §Auto-scroll (`ChatMessages` / `useStickToBottom`)]
- **Streaming**: `status="streaming"` mostra un caret lampeggiante e imposta `aria-busy`; le azioni restano nascoste fino alla fine. `status="error"`: `bg-destructive-container` (default), `text-destructive` (console).[^src: raw/2026-12-11-componente-chat.md §Streaming]
- **Composer**: cresce fino a `maxRows` (8; console 4). Invio invia, Maiusc+Invio va a capo, Ctrl/⌘+Invio invia sempre; con `loading` diventa stop e Esc chiama `onStop`; rispetta IME. Controllato o no; `onSubmit` non viene chiamato durante `loading`. Slot `toolbar` e `hint`.[^src: raw/2026-12-11-componente-chat.md §Composer (`ChatComposer`)]
- **Contenuto**: `ReactNode`; nessun parser markdown incluso, si passa l'output di un renderer. `ChatMessageContent` formatta titoli, liste, link, codice, tabelle, citazioni.[^src: raw/2026-12-11-componente-chat.md §Contenuto e markdown]
- **Prestazioni**: `ChatEvent` e `ChatMessage` memoizzati; `ChatEvent` usa `content-visibility: auto`. Oltre qualche migliaio di righe si consiglia di limitare le righe in memoria o virtualizzare.[^src: raw/2026-12-11-componente-chat.md §Prestazioni]

## Accessibilita'

`role="log"` + `aria-live="polite"` sulla lista, focalizzabile da tastiera; `aria-busy` in streaming; `ChatThinking` con `role="status"`; pulsanti solo-icona con `aria-label` (default in inglese, sovrascrivibili: `sendLabel`, `stopLabel`, `scrollToBottomLabel`, `label`); icone di stato `role="img"`; `motion-reduce` disattiva lampeggio e animazioni di movimento.[^src: raw/2026-12-11-componente-chat.md §Accessibilità] Principi generali: [[accessibility-and-motion]].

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

[^src: raw/2026-12-11-componente-chat.md §Esempio]

## Verifica (dichiarata dalla fonte, 2026-12-11)

`tsc` pulito sui file nuovi, `npm run build` e build Storybook riusciti; prove Playwright su story (streaming in fondo, sospensione e ripresa del follow, console ancorata, textarea fino a 8 righe, nessun errore in console); tema scuro controllato a schermo. **Non verificato**: altri temi oltre light e dark, screen reader reali, prestazioni con molte migliaia di righe (vedi [[gaps]] GAP-027).[^src: raw/2026-12-11-componente-chat.md §Verifica fatta il 2026-12-11] Esiti non rieseguiti dal keeper.

## Scelte di progetto

- Un solo file con tutte le parti, come gli altri componenti composti: dal registry si ottengono anche gli hook.
- `<details>` nativo per le tool call invece di Radix Collapsible: piu' leggero e accessibile di base.
- Il ruolo del messaggio e' `from`, non `role`, per non collidere con l'attributo HTML.
- Etichette di default in inglese, coerenti con gli altri componenti (es. `Close` in `Sheet`); le story usano l'italiano passando le etichette.

[^src: raw/2026-12-11-componente-chat.md §Scelte di progetto]

## Pagine correlate

[[component-inventory]], [[m3-expressive-shadcn]], [[registry-model-1]], [[sources/componente-chat]].

## Aggiornamenti (v2026-12-11)

- **Fatto corretto**: «`motion-reduce` disattiva lampeggio e animazioni di movimento» → «`motion-reduce` toglie il lampeggio del caret e la pulsazione dell'indicatore live, porta i puntini di `ChatThinking` da rimbalzo a pulsazione di opacità e rallenta lo spinner delle tool call in esecuzione (un giro ogni 3 s) senza fermarlo» [^src: src/components/ui/chat.tsx]. Corpo non riscritto (§7 r.7, status: approved).
