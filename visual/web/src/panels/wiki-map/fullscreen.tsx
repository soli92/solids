import * as DialogPrimitive from "@radix-ui/react-dialog";
import type { ReactNode, RefObject } from "react";
import { Dialog, DialogDescription, DialogOverlay, DialogPortal, DialogTitle } from "@/components/ui/dialog";

const CLOSE =
  "sd-type-label-large inline-flex min-h-12 min-w-12 items-center justify-center rounded-corner-full border border-outline px-4 text-on-surface state-layer focus-ring";

/**
 * «Schermo intero» of the map: a modal dialog (Radix), not the browser's Fullscreen API. The drawing and its
 * toolbar are the children. Focus is held inside while it is open, Escape closes it and focus goes back to the
 * command that opened it. Radix hides the rest of the page from assistive technology while it is open.
 */
export function MapDialog({
  open,
  onOpenChange,
  trigger,
  children,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  trigger: RefObject<HTMLButtonElement | null>;
  children: ReactNode;
}) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogPortal>
        <DialogOverlay />
        <DialogPrimitive.Content
          id="wiki-map-dialog"
          onOpenAutoFocus={(event) => {
            event.preventDefault();
            (event.currentTarget as HTMLElement).querySelector<HTMLElement>("#wiki-map-dialog-close")?.focus();
          }}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            trigger.current?.focus();
          }}
          className="fixed inset-2 z-50 flex flex-col gap-3 overflow-auto rounded-corner-xl bg-surface-container-high p-4 text-on-surface"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <DialogTitle>Mappa della wiki, a schermo intero</DialogTitle>
            <button type="button" id="wiki-map-dialog-close" className={CLOSE} onClick={() => onOpenChange(false)}>
              Chiudi
            </button>
          </div>
          <DialogDescription className="sr-only">
            Il disegno della mappa a tutta finestra. Escape o Chiudi tornano alla pagina.
          </DialogDescription>
          {children}
        </DialogPrimitive.Content>
      </DialogPortal>
    </Dialog>
  );
}
