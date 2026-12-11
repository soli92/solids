import { useState } from "react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { announce } from "@/lib/announce";
import { applyTheme, readStoredTheme, type ThemeChoice } from "@/lib/theme";

const CHOICES: { value: ThemeChoice; label: string }[] = [
  { value: "system", label: "Sistema" },
  { value: "light", label: "Chiaro" },
  { value: "dark", label: "Scuro" },
];

const THEME_WORD: Record<ThemeChoice, string> = { system: "come il sistema", light: "chiaro", dark: "scuro" };

/**
 * Three-way theme choice: follow the system, or force light or dark. The pressed button says which. It lives in
 * the settings; when the browser will not remember the choice, a note next to it says so (not only the announcement).
 */
export function ThemeControl() {
  const [choice, setChoice] = useState<ThemeChoice>(readStoredTheme);
  const [remembered, setRemembered] = useState(true);
  return (
    <div className="flex flex-col gap-2">
      <div role="group" aria-label="Tema" className="flex items-center gap-1">
        {CHOICES.map(({ value, label }) => (
          <Button
            key={value}
            type="button"
            size="default"
            variant={choice === value ? "tonal" : "ghost"}
            aria-pressed={choice === value}
            data-theme-choice={value}
            className={cn("min-h-12 min-w-12", choice !== value && "text-on-surface")}
            onClick={() => {
              setRemembered(applyTheme(value));
              setChoice(value);
              announce(`Tema ${THEME_WORD[value]}.`);
            }}
          >
            {label}
          </Button>
        ))}
      </div>
      {remembered ? null : (
        <p id="tema-nota" className="sd-type-body-small text-on-surface-variant">
          La scelta vale solo per questa pagina: il browser non la ricorda.
        </p>
      )}
    </div>
  );
}
