import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { spokenConsequence } from "./send";
import type { CommandAction } from "./types";

export interface PendingConfirmation {
  action: CommandAction;
  argument: string;
  consequence: string;
}

/**
 * Confirmation of a command that is hard to undo: it DESCRIBES the consequence (the server's text) and
 * says which command it is about. Focus starts on «Annulla» so an instinctive Enter does not confirm the
 * hard action. The consequence is read once, from the description of the dialog.
 */
export function ConfirmDialog({
  pending,
  onConfirm,
  onCancel,
  returnFocus,
}: {
  pending: PendingConfirmation | null;
  onConfirm: () => void;
  onCancel: () => void;
  /** Where focus goes when the dialog closes: the command that opened it. */
  returnFocus: () => void;
}) {
  return (
    <AlertDialog open={pending !== null} onOpenChange={(open) => !open && onCancel()}>
      <AlertDialogContent
        data-classe={pending?.action.class || ""}
        onCloseAutoFocus={(event) => {
          event.preventDefault();
          returnFocus();
        }}
      >
        <AlertDialogTitle>{`Conferma: ${pending?.action.name ?? ""}`}</AlertDialogTitle>
        <AlertDialogDescription>
          {pending
            ? pending.argument
              ? `${spokenConsequence(pending.consequence)} Argomento: «${pending.argument}».`
              : `«${pending.action.name}»: ${spokenConsequence(pending.consequence)}`
            : ""}
        </AlertDialogDescription>
        <AlertDialogFooter>
          <AlertDialogCancel id="conferma-no" aria-label={`Annulla ${pending?.action.name ?? ""}`} className="h-12 min-w-12">
            Annulla
          </AlertDialogCancel>
          <AlertDialogAction
            id="conferma-si"
            aria-label={`Procedi con ${pending?.action.name ?? ""}`}
            className="h-12 min-w-12"
            onClick={onConfirm}
          >
            Procedi
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
