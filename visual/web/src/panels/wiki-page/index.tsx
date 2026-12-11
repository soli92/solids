import { useEffect, useRef } from "react";
import { ScrollRegion } from "@/features/scroll-region";
import { SourceLine } from "@/features/source-line";
import { ageSeconds } from "@/lib/age";
import { announce } from "@/lib/announce";
import { useKeptValue } from "@/lib/kept-ui";
import { keptId } from "@/lib/keys";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import { useWikiMap } from "@/panels/wiki-map/store";
import { useCitations, type CitationList, type CitationRow } from "./citations";

const SCOPE = "wiki-page";
const SELECTION = keptId("wiki-map", "selection");
/** How many rows a list shows before «Mostra tutte». */
const BLOCK = 5;

const LISTS = [
  ["cites", "Cosa cita"],
  ["cited_by", "Chi la cita"],
] as const;
type ListKey = (typeof LISTS)[number][0];

const BUTTON =
  "sd-type-body-medium inline-flex min-h-12 items-center rounded-corner-small px-3 text-left text-on-surface state-layer focus-ring [overflow-wrap:anywhere]";

function Row({ row, selectable, onChoose }: { row: CitationRow; selectable: boolean; onChoose: (id: string) => void }) {
  const detail = [
    row.type,
    row.resolution_text,
    (row.citations ?? 0) > 1 ? `${row.citations} occorrenze` : "",
    selectable || row.type === "fuori dal grafo" ? "" : "fuori dalla mappa",
  ]
    .filter(Boolean)
    .join(" · ");
  const name = row.title || row.id;
  return (
    <li className="flex flex-wrap items-center gap-x-2">
      {selectable ? (
        <button type="button" data-l-id={row.id} className={BUTTON} onClick={() => onChoose(row.id)}>
          {name}
        </button>
      ) : (
        <span className="sd-type-body-medium px-3 text-on-surface [overflow-wrap:anywhere]">{name}</span>
      )}
      <span className="sd-type-body-small text-on-surface-variant">{detail}</span>
    </li>
  );
}

function List({
  listKey,
  name,
  list,
  selectedId,
  isOnMap,
  onChoose,
}: {
  listKey: ListKey;
  name: string;
  list: CitationList;
  selectedId: string;
  isOnMap: (id: string) => boolean;
  onChoose: (id: string) => void;
}) {
  // «Mostra tutte» is kept per page and list: a restart of the data or a change of sector keeps it open.
  const [all, setAll] = useKeptValue(keptId(SCOPE, `all:${listKey}:${selectedId}`));
  const expanded = all === "1";
  const shown = expanded ? list.rows : list.rows.slice(0, BLOCK);
  const root = useRef<HTMLUListElement>(null);
  const focusFrom = useRef<number | null>(null);
  const headingId = `wiki-page-t-${listKey}`;

  // After «Mostra tutte» focus goes to the first row that appeared (or the list), never to BODY.
  useEffect(() => {
    if (focusFrom.current === null || !expanded) return;
    const first = root.current?.querySelectorAll("li")[focusFrom.current]?.querySelector("button");
    (first ?? root.current)?.focus();
    focusFrom.current = null;
  }, [expanded]);

  return (
    <section aria-labelledby={headingId} data-lista={listKey} className="flex flex-col gap-2">
      <h4 id={headingId} className="sd-type-title-medium text-on-surface">
        {name} <span data-l-n="">{list.total}</span>
      </h4>
      {list.total === 0 ? (
        <p className="sd-type-body-medium text-on-surface">Nessuna riga: il grafo è stato letto e non ci sono collegamenti di questo tipo.</p>
      ) : (
        <>
          <ScrollRegion id={keptId(SCOPE, `scroll:${listKey}`)} label={name} className="max-h-72">
            <ul ref={root} id={`wiki-page-${listKey}`} aria-labelledby={headingId} tabIndex={-1} className="flex flex-col gap-1">
              {shown.map((row) => (
                <Row key={row.id} row={row} selectable={isOnMap(row.id)} onChoose={onChoose} />
              ))}
            </ul>
          </ScrollRegion>
          {list.total > shown.length ? (
            <p>
              <button
                type="button"
                data-l-tutte={listKey}
                aria-describedby={headingId}
                className={BUTTON}
                onClick={() => {
                  focusFrom.current = Math.min(list.rows.length, BLOCK);
                  setAll("1");
                  announce(`${name}: mostrate tutte le ${list.total} righe.`);
                }}
              >
                Mostra tutte ({list.total})
              </button>
            </p>
          ) : list.total > BLOCK ? (
            <p className="sd-type-body-small text-on-surface-variant">Tutte le {list.total} righe sono mostrate.</p>
          ) : null}
        </>
      )}
    </section>
  );
}

function WikiPagePanel({ channel }: { channel: ChannelView }) {
  const [selectedId, setSelectedId] = useKeptValue(SELECTION);
  const map = useWikiMap(channel.nowMs, channel.status);
  const citations = useCitations(selectedId);
  const title = useRef<HTMLHeadingElement>(null);

  const onMap = new Set(map.payload?.status === "ok" ? (map.payload.nodes ?? []).map((n) => n.id) : []);
  const node = map.payload?.nodes?.find((n) => n.id === selectedId);
  const answerNode = citations.kind === "ok" ? citations.answer.node : undefined;
  const name = answerNode?.title || node?.title || selectedId;

  const choose = (id: string) => {
    // The row changes the page: focus goes to the title of the new page, not to BODY.
    title.current?.focus();
    setSelectedId(id);
  };

  const age = citations.kind === "ok" ? ageSeconds(citations.answer.read_age_s, citations.receivedAtMs, channel.nowMs) : null;

  return (
    <div id="wiki-page" data-state={citations.kind} data-selected={selectedId || undefined} className="flex flex-col gap-3">
      <p className="sd-type-body-medium text-on-surface-variant">Che cosa cita la pagina scelta e da quali pagine è citata.</p>
      <h4 ref={title} id="wiki-page-title" tabIndex={-1} className="sd-type-title-large text-on-surface">
        {selectedId ? `Pagina: ${name}` : "Pagina selezionata"}
      </h4>
      {citations.kind === "empty" && (
        <p id="wiki-page-body" className="sd-type-body-medium text-on-surface">
          Nessuna pagina scelta. Tocca un punto della mappa, oppure cerca una pagina per nome e scegli un risultato: qui compaiono le
          pagine che cita e quelle che la citano.
        </p>
      )}
      {citations.kind === "reading" && (
        <p id="wiki-page-body" role="status" className="sd-type-body-medium text-on-surface">
          Lettura delle citazioni in corso…
        </p>
      )}
      {(citations.kind === "off" || citations.kind === "unobservable") && (
        <p id="wiki-page-body" data-w-stato={citations.kind} className="sd-type-body-medium text-on-surface">
          <strong>{citations.heading}</strong> {citations.reason}
        </p>
      )}
      {citations.kind === "ok" && (
        <div id="wiki-page-body" className="flex flex-col gap-4">
          <p className="sd-type-body-small text-on-surface-variant">
            {selectedId} · {answerNode?.type ?? "pagina"}
          </p>
          {LISTS.map(([key, label]) => (
            <List
              key={key}
              listKey={key}
              name={label}
              list={citations.answer[key] as CitationList}
              selectedId={selectedId}
              isOnMap={(id) => onMap.has(id)}
              onChoose={choose}
            />
          ))}
          <SourceLine source={citations.answer.source} ageS={age} />
        </div>
      )}
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "wiki-page",
  sector: "wiki-graph",
  order: 20,
  title: "Pagina selezionata",
  Component: WikiPagePanel,
};
