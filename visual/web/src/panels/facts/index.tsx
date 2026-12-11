import { KeptDetails } from "@/features/kept-details";
import { ScrollRegion } from "@/features/scroll-region";
import { SourceLine } from "@/features/source-line";
import { panelAgeSeconds, readingAgeSeconds } from "@/lib/age";
import type { HeldPanel, Reading } from "@/lib/channel-types";
import { keptId, panelKey, readingKey } from "@/lib/keys";
import { useKeptValue } from "@/lib/kept-ui";
import { sourceStatus, STATUS_WORD } from "@/lib/source-status";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";

const SCOPE = "facts";

function readingWord(reading: Reading): string {
  if (reading.available === false) return "non osservabile";
  return reading.stale ? "stantio" : "letto";
}

/** One reading: its name, its state with the reason when it is not observable, its source and its age. */
function ReadingItem({ reading, panel, nowMs }: { reading: Reading; panel: HeldPanel; nowMs: number }) {
  return (
    <li className="py-2">
      <p className="sd-type-body-medium text-on-surface">
        {reading.label ?? reading.key ?? "lettura"}{" "}
        <span className="sd-type-label-large text-on-surface-variant">({readingWord(reading)})</span>
      </p>
      {reading.available === false && reading.reason ? (
        <p className="sd-type-body-small text-on-surface-variant">{reading.reason}</p>
      ) : null}
      <SourceLine source={reading.source ?? panel.source} ageS={readingAgeSeconds(reading, panel, nowMs)} />
    </li>
  );
}

/**
 * One line per panel, each with its source and age (never a bare datum). While the channel is not
 * connected every fact is marked stale with the time since the channel went away, not hidden or zeroed.
 * The readings of each panel sit in a group (open state kept) with a scrolling list (position kept), and a
 * filter field (text kept): the reference use of the re-render infrastructure.
 */
function FactsPanel({ channel }: { channel: ChannelView }) {
  const [filter, setFilter] = useKeptValue(keptId(SCOPE, "filter"));
  const panels = channel.snapshot?.panels ?? [];
  const staleNote = channel.commandsEnabled
    ? null
    : `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
  const needle = filter.trim().toLowerCase();
  const shown = needle
    ? panels.filter((p) => `${p.title ?? ""} ${p.key}`.toLowerCase().includes(needle))
    : panels;

  return (
    <div className="flex flex-col gap-3">
      {/* Always rendered, whatever the data: the field the person types in is never unmounted by a restart. */}
      <input
        type="search"
        id="fatti-filtro"
        aria-label="Filtra i riquadri"
        placeholder="Filtra i riquadri"
        value={filter}
        onChange={(event) => setFilter(event.target.value)}
        className="sd-type-body-large min-h-12 w-full max-w-md rounded-corner-small border border-outline bg-surface px-4 text-on-surface focus-ring"
      />
      {panels.length === 0 ? (
        <p className="sd-type-body-medium text-on-surface">In attesa dei riquadri: nessun dato ancora ricevuto.</p>
      ) : shown.length === 0 ? (
        <p className="sd-type-body-medium text-on-surface">Nessun riquadro corrisponde al filtro.</p>
      ) : null}
      <ul aria-label="Riquadri letti" className="flex flex-col gap-2">
        {shown.map((panel) => {
          const key = panelKey(panel);
          const readings = panel.readings ?? [];
          return (
            <li
              key={key}
              data-fatto={key}
              data-stantio-canale={staleNote ?? undefined}
              className="rounded-corner-medium bg-surface-container px-4 py-3"
            >
              <p className="sd-type-title-small text-on-surface">
                {panel.title ?? key}{" "}
                <span className="sd-type-label-large text-on-surface-variant">({STATUS_WORD[sourceStatus(panel)]})</span>
              </p>
              <SourceLine source={panel.source} ageS={panelAgeSeconds(panel, channel.nowMs)} note={staleNote} />
              <KeptDetails id={keptId(SCOPE, `group:${key}`)} summary={`Letture di ${panel.title ?? key} (${readings.length})`}>
                <ScrollRegion id={keptId(SCOPE, `scroll:${key}`)} label={`Letture di ${panel.title ?? key}`} className="max-h-48">
                  <ul className="divide-y divide-outline-variant">
                    {readings.map((reading, index) => (
                      <ReadingItem key={readingKey(reading, index)} reading={reading} panel={panel} nowMs={channel.nowMs} />
                    ))}
                  </ul>
                </ScrollRegion>
              </KeptDetails>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "facts",
  sector: "overview",
  order: 10,
  title: "Fonti e riquadri letti",
  Component: FactsPanel,
};
