import { useRef, useState, useSyncExternalStore } from "react";
import { Settings } from "lucide-react";
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Switch } from "@/components/ui/switch";
import { ThemeControl } from "@/features/theme-control";
import { VoiceSetting, type VoiceReply } from "@/features/settings/voice-setting";
import { announce } from "@/lib/announce";
import { mascotPref, writeMascotShown } from "@/lib/mascot-pref";
import type { ChannelView } from "@/lib/use-channel";

function MascotSetting() {
  const shown = useSyncExternalStore(mascotPref.subscribe, mascotPref.getSnapshot);
  const [remembered, setRemembered] = useState(true);
  return (
    <div className="flex flex-col gap-2">
      <div className="flex min-h-12 items-center justify-between gap-4">
        <label htmlFor="mascotte-toggle" className="sd-type-title-small text-on-surface">
          Mascotte
        </label>
        <Switch
          id="mascotte-toggle"
          checked={shown}
          aria-describedby="mascotte-nota"
          onCheckedChange={(next) => {
            setRemembered(writeMascotShown(next));
            announce(next ? "Mascotte mostrata." : "Mascotte nascosta. Nessuna informazione è andata persa.");
          }}
        />
      </div>
      <p id="mascotte-nota" className="sd-type-body-small text-on-surface-variant">
        Un disegno decorativo: nasconderlo non toglie nessuna informazione.
        {remembered ? "" : " La scelta vale solo per questa pagina."}
      </p>
    </div>
  );
}

/**
 * The settings: voice channel, mascot and theme, in a modal sheet opened from the header. What each one
 * remembers: the voice channel lives on the server (it comes back with the state), the mascot and the theme
 * in this browser.
 */
export function SettingsSheet({ channel }: { channel: ChannelView }) {
  const [voiceReply, setVoiceReply] = useState<VoiceReply | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  return (
    <Sheet>
      <SheetTrigger asChild>
        <button
          type="button"
          id="impostazioni-btn"
          aria-label="Impostazioni"
          className="inline-flex size-12 items-center justify-center rounded-corner-full text-on-surface state-layer focus-ring"
        >
          <Settings aria-hidden="true" className="size-6" />
        </button>
      </SheetTrigger>
      <SheetContent
        side="right"
        id="impostazioni"
        closeLabel="Chiudi le impostazioni"
        className="flex flex-col gap-6 overflow-y-auto"
        onOpenAutoFocus={(event) => {
          event.preventDefault();
          title.current?.focus();
        }}
      >
        <SheetTitle ref={title} tabIndex={-1}>
          Impostazioni
        </SheetTitle>
        <SheetDescription className="sr-only">Canale vocale, mascotte e tema.</SheetDescription>
        <section aria-labelledby="impostazioni-lettura" className="flex flex-col gap-3">
          <h3 id="impostazioni-lettura" className="sd-type-title-medium text-on-surface">
            Lettura
          </h3>
          <VoiceSetting channel={channel} reply={voiceReply} onReply={setVoiceReply} />
        </section>
        <section aria-labelledby="impostazioni-aspetto" className="flex flex-col gap-3">
          <h3 id="impostazioni-aspetto" className="sd-type-title-medium text-on-surface">
            Aspetto
          </h3>
          <MascotSetting />
          <ThemeControl />
        </section>
      </SheetContent>
    </Sheet>
  );
}
