import { addons } from "@storybook/manager-api";
import { create, themes } from "@storybook/theming";

const STORAGE_KEY = "solids:sb:theme";

/** Allineato a preview.tsx: temi che usano UI Storybook “dark”. */
const DARK_CHROME_THEMES = new Set([
  "dark",
  "cyberpunk",
  "90s-party",
  "steampunk",
  "captain-america",
  "ichigo",
  "inuyasha",
  "sasuke",
  "vegeta",
  "zoro",
]);

function readStoredTheme(): "light" | "dark" {
  try {
    const t = localStorage.getItem(STORAGE_KEY);
    if (t && DARK_CHROME_THEMES.has(t)) return "dark";
    return "light";
  } catch {
    return "light";
  }
}

const chrome = readStoredTheme();

// In Storybook 8 brandTitle/brandImage/brandUrl stanno nel tema (create), non al primo livello di
// setConfig: finora erano al primo livello e il manager mostrava il logo di Storybook.
const theme = create({
  ...(chrome === "dark" ? themes.dark : themes.light),
  // brandTitle e' anche l'alt di brandImage: nome del prodotto, senza la parola «logo».
  brandTitle: "SoliDS Storybook",
  // Lockup di prodotto V8 (misure.md §4): brand sul chrome chiaro, inverse sul chrome scuro.
  // In <img> currentColor vale nero, quindi il corpo del brand esce #000 invece di #0B0F14 (scarto invisibile).
  brandImage: chrome === "dark" ? "soli-logo/logo-product-ds-inverse.svg" : "soli-logo/logo-product-ds.svg",
  brandUrl: "https://github.com/soli92/solids",
});

addons.setConfig({ theme });
