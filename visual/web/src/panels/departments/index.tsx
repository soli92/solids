import { useEffect, useMemo, useRef } from "react";
import { SourceLine } from "@/features/source-line";
import { panelAgeSeconds } from "@/lib/age";
import { announce } from "@/lib/announce";
import { keptId } from "@/lib/keys";
import { useKeptValue } from "@/lib/kept-ui";
import type { ChannelView } from "@/lib/use-channel";
import { useMediaQuery } from "@/lib/use-media-query";
import type { PanelDefinition } from "@/panels/registry";
import { Detail } from "./detail";
import { DepartmentList } from "./list";
import { ClockContext } from "./parts";
import { compose, initialChoice, readDetails, readList } from "./read";

const SCOPE = "departments";
/** Wide and tall enough for the list and the detail to sit side by side. */
const SIDE_BY_SIDE = "(min-width: 64rem) and (min-height: 35rem)";

/**
 * Departments: the list of the eight departments plus «Senza reparto» and, beside it, the detail of the chosen
 * one. Two readings feed it: the departments list (agents, who is running, coordination readings, the
 * provisional rules) and the detail readings (threshold, outcomes, release check, documents), which is slow
 * and arrives «in lettura» first. A source that cannot be read is «non osservabile» (or «spenta») with its
 * reason, never a zero, and the structure of the panel stays the same in every state.
 */
function DepartmentsPanel({ channel }: { channel: ChannelView }) {
  const panels = channel.snapshot?.panels;
  const [chosen, setChosen] = useKeptValue(keptId(SCOPE, "selected"));
  const sideBySide = useMediaQuery(SIDE_BY_SIDE);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const focusDetail = useRef(false);

  const read = useMemo(() => {
    if (!panels) return null;
    const list = readList(panels);
    const details = readDetails(panels);
    const items = list.ok ? list.detail.departments.map((d) => compose(d, list, details)) : [];
    return { list, details, items };
  }, [panels]);

  const items = read?.items ?? [];
  const selected = items.length ? (items.some((c) => c.entry.slug === chosen) ? chosen : initialChoice(items)) : null;
  const current = items.find((c) => c.entry.slug === selected) ?? null;

  const clock = {
    nowMs: channel.nowMs,
    listAtMs: (read?.list.panel as { receivedAtMs?: number } | null)?.receivedAtMs ?? channel.nowMs,
    shapeAtMs: (read?.details.panel as { receivedAtMs?: number } | null)?.receivedAtMs ?? channel.nowMs,
  };

  useEffect(() => {
    if (!focusDetail.current) return;
    focusDetail.current = false;
    // On a phone the detail sits under the list: the focus follows it.
    headingRef.current?.scrollIntoView({ block: "start" });
    headingRef.current?.focus({ preventScroll: true });
  }, [selected]);

  const choose = (slug: string) => {
    const name = items.find((c) => c.entry.slug === slug)?.entry.name ?? slug;
    setChosen(slug);
    if (sideBySide) {
      announce(`Dettaglio mostrato: ${name}, nel pannello a destra.`);
    } else {
      focusDetail.current = slug !== selected;
      announce(`Dettaglio mostrato: ${name}, sotto l’elenco.`);
      if (slug === selected) {
        headingRef.current?.scrollIntoView({ block: "start" });
        headingRef.current?.focus({ preventScroll: true });
      }
    }
  };

  const back = () => {
    const button = document.getElementById(`department-${selected}`);
    button?.scrollIntoView({ block: "center" });
    button?.focus({ preventScroll: true });
  };

  const stale = channel.commandsEnabled
    ? undefined
    : `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
  const failed = read && !read.list.ok ? read.list : null;
  const okList = read && read.list.ok ? read.list : null;

  return (
    <ClockContext.Provider value={clock}>
      <div
        id="departments-body"
        data-reparti-pronto={read ? "" : undefined}
        data-dettaglio={read ? (read.details.kind === "ready" ? "ready" : read.details.kind === "loading" ? "in_lettura" : "non_osservabile") : undefined}
        data-stantio-canale={stale}
        className="flex flex-col gap-3"
      >
        {!read ? (
          <p className="sd-type-body-medium text-on-surface">Lettura in corso…</p>
        ) : failed ? (
          <div className="flex flex-col gap-1" data-non-osservabile>
            <p className="sd-type-body-large font-bold text-on-surface">non osservabile</p>
            <p className="sd-type-body-medium text-on-surface">{`Reparti non osservabili: ${failed.reason}`}</p>
            <SourceLine source={failed.panel?.source} ageS={null} note={stale} />
          </div>
        ) : okList ? (
          <SourceLine source={okList.panel.source} ageS={panelAgeSeconds(okList.panel, channel.nowMs)} note={stale} />
        ) : null}
        <div className="grid min-w-0 gap-4 lg:grid-cols-[minmax(20rem,0.95fr)_minmax(0,1.3fr)]">
          <DepartmentList items={read ? items : null} selected={selected} onChoose={choose} />
          <Detail
            c={current}
            list={okList}
            details={okList && read ? read.details : null}
            onBack={back}
            headingRef={headingRef}
          />
        </div>
        {okList && items.length === 0 ? (
          <p className="sd-type-body-medium text-on-surface">Nessun reparto da mostrare finché la fonte non si legge.</p>
        ) : null}
        {failed ? (
          <p className="sd-type-body-medium text-on-surface">Nessun reparto da mostrare finché la fonte non si legge.</p>
        ) : null}
      </div>
    </ClockContext.Provider>
  );
}

export const panel: PanelDefinition = {
  id: "departments",
  sector: "departments",
  order: 10,
  title: "Reparti",
  Component: DepartmentsPanel,
};
