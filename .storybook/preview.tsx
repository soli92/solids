import * as React from "react";
import type { Preview } from "@storybook/react";
import { themes } from "@storybook/theming";

import { Toaster } from "../src/components/ui/toaster";
import { TooltipProvider } from "../src/components/ui/tooltip";
// DS Sonner wrapper (M3 snackbar classes), not the raw library Toaster.
import { Toaster as SonnerToaster } from "../src/components/ui/sonner";

import "./preview.css";

const STORAGE_KEY = "solids:sb:theme";

const DS_THEMES = [
  "light",
  "dark",
  "fantasy",
  "cyberpunk",
  "90s-party",
  "steampunk",
  "captain-america",
  "ichigo",
  "inuyasha",
  "sasuke",
  "vegeta",
  "zoro",
] as const;
type DsTheme = (typeof DS_THEMES)[number];

const DARK_DS_THEMES = new Set<DsTheme>([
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

function readStoredTheme(): DsTheme {
  try {
    const v = localStorage.getItem(STORAGE_KEY);
    if (v && (DS_THEMES as readonly string[]).includes(v)) return v as DsTheme;
    return "light";
  } catch {
    return "light";
  }
}

function writeStoredTheme(theme: string) {
  try {
    localStorage.setItem(STORAGE_KEY, theme);
  } catch {
    // ignore
  }
}

const initialTheme = readStoredTheme();

const preview: Preview = {
  globalTypes: {
    theme: {
      description: "Tema SoliDS (token CSS)",
      toolbar: {
        title: "Tema DS",
        icon: "paintbrush",
        items: [
          { value: "light", title: "Light", icon: "circlehollow" },
          { value: "dark", title: "Dark", icon: "circle" },
          { value: "fantasy", title: "Fantasy", icon: "bookmark" },
          { value: "cyberpunk", title: "Cyberpunk" },
          { value: "90s-party", title: "90s party" },
          { value: "steampunk", title: "Steampunk" },
          { value: "ichigo", title: "Ichigo (Bleach)" },
          { value: "vegeta", title: "Vegeta (DB)" },
          { value: "zoro", title: "Zoro (One Piece)" },
          { value: "captain-america", title: "Captain America" },
          { value: "sasuke", title: "Sasuke (Naruto)" },
          { value: "inuyasha", title: "Inuyasha" },
        ],
        dynamicTitle: true,
      },
    },
  },

  initialGlobals: {
    theme: initialTheme,
  },

  parameters: {
    viewMode: "docs",
    previewTabs: { canvas: { hidden: false } },
    options: {
      showPanel: true,
      // Forma oggetto (Storybook 7+) — le funzioni non sono serializzabili in build statica
      storySort: {
        order: [
          "SoliDS",
          "Getting Started",
          "Design Principles",
          "Roadmap",
          "Foundations",
          ["Foundations", "*"],
          "SoliDS/UI",
          ["SoliDS/UI", "*"],
        ],
        method: "alphabetical",
        locales: "it-IT",
      },
    },
    controls: { expanded: true },
    docs: {
      theme: DARK_DS_THEMES.has(initialTheme) ? themes.dark : themes.light,
      toc: { headingSelector: "h2, h3" },
    },
  },

  decorators: [
    (Story, context) => {
      const raw = context.globals.theme;
      const theme: DsTheme =
        raw && (DS_THEMES as readonly string[]).includes(raw) ? (raw as DsTheme) : "light";

      document.documentElement.setAttribute("data-theme", theme);
      const colorScheme = DARK_DS_THEMES.has(theme) ? "dark" : "light";
      document.documentElement.style.colorScheme = colorScheme;
      document.body.setAttribute("data-theme", theme);
      document.body.style.colorScheme = colorScheme;

      writeStoredTheme(theme);

      const sonnerTheme = DARK_DS_THEMES.has(theme) ? "dark" : "light";

      return (
        <TooltipProvider delayDuration={200}>
          <Toaster />
          <SonnerToaster theme={sonnerTheme} />
          <Story />
        </TooltipProvider>
      );
    },
  ],
};

export default preview;
