/**
 * Theme choice. `data-theme` on the root wins; without it the soli-ds stylesheet follows
 * `prefers-color-scheme`. The choice is remembered under the same key as the previous console and applied
 * before first paint by the inline script in `index.html` (keep the two in sync).
 */
export const THEME_STORAGE_KEY = "plancia-tema";

export type ThemeChoice = "system" | "light" | "dark";

export function readStoredTheme(): ThemeChoice {
  try {
    const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
    return stored === "light" || stored === "dark" ? stored : "system";
  } catch {
    return "system"; // storage blocked: the system theme applies
  }
}

/** Returns false when the browser would not remember the choice: it then lasts until reload. */
export function applyTheme(choice: ThemeChoice): boolean {
  const root = document.documentElement;
  if (choice === "system") root.removeAttribute("data-theme");
  else root.setAttribute("data-theme", choice);
  try {
    if (choice === "system") window.localStorage.removeItem(THEME_STORAGE_KEY);
    else window.localStorage.setItem(THEME_STORAGE_KEY, choice);
    return true;
  } catch {
    return false; // storage blocked: the choice lasts until reload
  }
}
