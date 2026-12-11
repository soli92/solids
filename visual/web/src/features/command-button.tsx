import type { ComponentProps } from "react";
import { Button } from "@/components/ui/button";
import { REASON_ID } from "@/features/channel-status";

/**
 * A command that only works with the channel connected. Disconnected, it stays focusable and says why
 * (`aria-disabled` + the reason element), and the click does nothing.
 */
export function CommandButton({
  commandsEnabled,
  reasonId = REASON_ID,
  onBlockedClick,
  onClick,
  ...props
}: ComponentProps<typeof Button> & {
  commandsEnabled: boolean;
  /** Element that says why this command is off; the channel reason unless the command has its own. */
  reasonId?: string;
  /** Called instead of `onClick` when the command is off, so the page can say why when it is pressed. */
  onBlockedClick?: () => void;
}) {
  return (
    <Button
      {...props}
      aria-disabled={commandsEnabled ? undefined : true}
      aria-describedby={commandsEnabled ? props["aria-describedby"] : reasonId}
      data-canale-bloccato={commandsEnabled ? undefined : ""}
      onClick={(event) => {
        if (!commandsEnabled) {
          event.preventDefault();
          onBlockedClick?.();
          return;
        }
        onClick?.(event);
      }}
    />
  );
}
