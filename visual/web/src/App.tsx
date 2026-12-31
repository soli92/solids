import { useEffect, useRef, useState } from "react";
import { Menu } from "lucide-react";
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { ChannelChip, ChannelReason } from "@/features/channel-status";
import { Announcer } from "@/features/announcer";
import { SectorNav } from "@/features/sector-nav";
import { FactoryStatus } from "@/features/factory-status";
import { ConversationSheet } from "@/features/conversation/conversation-sheet";
import { SettingsSheet } from "@/features/settings/settings-sheet";
import { usePageReady } from "@/lib/page-ready";
import { panelsFor } from "@/panels/registry";
import type { Sector } from "@/lib/sectors";
import { useChannelAnnouncements, useSourceAnnouncements } from "@/lib/use-announcements";
import { useChannel, type ChannelView } from "@/lib/use-channel";
import { useMediaQuery } from "@/lib/use-media-query";
import { useSector } from "@/lib/use-sector";

/** Below this width the sector list is a modal drawer; from it up it sits beside the content. */
const DRAWER_QUERY = "(width < 64rem)";

/** A stable empty list: a new `[]` at every render would re-run the effects that read the panels. */
const NO_PANELS: never[] = [];

function SectorPlaceholder({
  sector,
  titleRef,
  channel,
}: {
  sector: Sector;
  titleRef: React.Ref<HTMLHeadingElement>;
  channel: ChannelView;
}) {
  const panels = panelsFor(sector.id);
  return (
    <section
      data-sector={sector.id}
      data-comp-id={sector.fragment}
      aria-labelledby="sector-title"
      className="flex flex-col gap-4"
    >
      <h2 id="sector-title" ref={titleRef} tabIndex={-1} className="sd-type-headline-small text-on-surface">
        {sector.label}
      </h2>
      <p className="sd-type-body-large text-on-surface-variant">{sector.subtitle}</p>
      {panels.length === 0 ? (
        <>
          <p className="sd-type-body-medium text-on-surface">Questo settore non mostra ancora dati in questa versione della plancia.</p>
          <div aria-hidden="true" className="grid gap-3 sm:grid-cols-2">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
        </>
      ) : (
        panels.map(({ id, title, Component }) => (
          <section key={id} data-panel={id} aria-labelledby={`panel-${id}`} className="flex flex-col gap-3">
            <h3 id={`panel-${id}`} className="sd-type-title-medium text-on-surface">
              {title}
            </h3>
            <Component channel={channel} />
          </section>
        ))
      )}
    </section>
  );
}

export function App() {
  const { sector, open, moveFocus } = useSector();
  const isDrawer = useMediaQuery(DRAWER_QUERY);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const titleRef = useRef<HTMLHeadingElement>(null);

  const channel = useChannel();

  // Raised only when the sectors have their starting content: the first state, from the channel or from
  // the fallback read.
  usePageReady(channel.startingContentSettled);
  useChannelAnnouncements(channel.status);
  useSourceAnnouncements(channel.snapshot?.panels ?? NO_PANELS);

  // Crossing the threshold must not leave a modal open over a layout that no longer needs it.
  useEffect(() => {
    if (!isDrawer) setDrawerOpen(false);
  }, [isDrawer]);

  // After a change of sector made by the person, focus lands on the new title.
  useEffect(() => {
    if (moveFocus) titleRef.current?.focus({ preventScroll: true });
  }, [sector.id, moveFocus]);

  const select = (next: Sector) => {
    open(next);
    setDrawerOpen(false);
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      <Announcer />
      {/* Says where the person arrived, also to those who do not follow focus. */}
      <p role="status" aria-live="polite" id="annuncio-compartimento" className="sr-only">
        {moveFocus ? `Aperto il settore ${sector.label}` : ""}
      </p>
      <header className="flex min-h-16 flex-wrap items-center gap-3 border-b border-outline-variant px-4 py-2">
        {isDrawer && (
          <Sheet open={drawerOpen} onOpenChange={setDrawerOpen}>
            <SheetTrigger asChild>
              <button
                type="button"
                id="nav-btn"
                aria-controls="menu"
                aria-label="Settori"
                className="inline-flex size-12 items-center justify-center rounded-corner-full text-on-surface state-layer focus-ring"
              >
                <Menu aria-hidden="true" className="size-6" />
              </button>
            </SheetTrigger>
            <SheetContent side="left" closeLabel="Chiudi i settori" className="flex flex-col gap-4">
              <SheetTitle>Settori</SheetTitle>
              <SheetDescription className="sr-only">Scegli il settore da aprire.</SheetDescription>
              <SectorNav current={sector} onSelect={select} />
            </SheetContent>
          </Sheet>
        )}
        <div className="flex min-w-0 flex-1 flex-col">
          <h1 className="sd-type-title-large text-on-surface">Plancia</h1>
          <p id="nav-corrente" className="sd-type-body-medium text-on-surface-variant">
            {sector.label}
          </p>
        </div>
        <FactoryStatus channel={channel} />
        <ChannelChip channel={channel} />
        <ConversationSheet channel={channel} />
        <SettingsSheet channel={channel} />
      </header>
      <div className="px-4 pt-2">
        <ChannelReason channel={channel} />
      </div>
      <div className="flex">
        {!isDrawer && (
          <aside className="w-72 shrink-0 p-4">
            <SectorNav current={sector} onSelect={select} />
          </aside>
        )}
        <main id="contenuto" className="min-w-0 flex-1 p-4 md:p-6">
          <SectorPlaceholder sector={sector} titleRef={titleRef} channel={channel} />
        </main>
      </div>
    </div>
  );
}
