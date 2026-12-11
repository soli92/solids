import type { HeldPanel, Reading } from "@/lib/channel-types";
import { panelAgeSeconds } from "@/lib/age";
import { SourceLine } from "@/features/source-line";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";

const FRAGMENT = "flusso-agenti";

/** The `rilievi` reading of the channel (collector of the candidate findings) with the panel that carries it. */
function findReading(panels: HeldPanel[] | undefined): { reading: Reading; panel: HeldPanel } | null {
  for (const panel of panels ?? []) {
    for (const reading of panel.readings ?? []) if (reading.key === "rilievi") return { reading, panel };
  }
  return null;
}

/**
 * After the sector changes the shell moves focus to the sector title; this runs after it and puts focus on
 * the heading of the findings panel, which appears in that same render.
 */
function focusPanelAfterNavigation(): void {
  window.addEventListener(
    "hashchange",
    () => {
      let frames = 0;
      const seek = () => {
        const heading = document.getElementById("panel-rilievi");
        if (heading) {
          if (!heading.hasAttribute("tabindex")) heading.tabIndex = -1;
          heading.focus({ preventScroll: true });
          heading.scrollIntoView({ block: "start" });
        } else if (frames++ < 30) requestAnimationFrame(seek);
      };
      requestAnimationFrame(seek);
    },
    { once: true },
  );
}

/**
 * The overview points at the findings panel when there are candidates to decide: how many and since when
 * (the time the first one still open was said). It reads the `rilievi` reading of the channel, not a second
 * `/api/rilievi`. Not readable says so with the reason: «non so» is not «zero».
 */
function FindingsNotice({ channel }: { channel: ChannelView }) {
  const found = findReading(channel.snapshot?.panels);
  const reading = found?.reading;
  let text: string;
  let kind: "pending" | "none" | "unreadable" | "reading";
  let count = 0;
  if (!found || !reading) {
    kind = "reading";
    text = "Lettura dei rilievi in corso.";
  } else if (found.panel.disabled === true) {
    kind = "unreadable";
    text = "Rilievi: spenta per configurazione.";
  } else if (reading.available === false) {
    kind = "unreadable";
    text = `Rilievi: non osservabile: ${reading.reason ?? "motivo non dichiarato"}`;
  } else {
    count = Number(reading.value) || 0;
    const detail = (reading.detail ?? {}) as { first_proposed_now?: string | null };
    const since = detail.first_proposed_now ? `, il primo detto alle ${detail.first_proposed_now}` : "";
    kind = count > 0 ? "pending" : "none";
    text = count === 0
      ? "Nessun rilievo candidato da decidere."
      : `${count === 1 ? "1 rilievo candidato da decidere" : `${count} rilievi candidati da decidere`}${since}.`;
  }
  return (
    <div data-avviso={kind} data-rilievi-da-decidere={kind === "pending" ? count : undefined} className="flex flex-col gap-1">
      <p role="status" id="avviso-rilievi-frase" className="sd-type-body-medium text-on-surface">
        {text}
        {kind === "pending" ? (
          <>
            {" "}
            <a
              id="avviso-rilievi-apri"
              href={`#${FRAGMENT}`}
              onClick={focusPanelAfterNavigation}
              className="sd-type-label-large inline-flex min-h-12 items-center text-on-surface underline focus-ring"
            >
              Apri i rilievi
            </a>
          </>
        ) : null}
      </p>
      {found ? (
        <SourceLine
          source={reading?.source ?? found.panel.source}
          ageS={reading ? panelAgeSeconds(found.panel, channel.nowMs) : null}
          note={channel.commandsEnabled ? null : "stantio: canale non connesso"}
        />
      ) : null}
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "rilievi-notice",
  sector: "overview",
  order: 30,
  title: "Rilievi da decidere",
  Component: FindingsNotice,
};
