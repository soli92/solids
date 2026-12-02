/**
 * SoliDS — Tailwind preset (shadcn/ui + token bridge).
 *
 * LEGACY: for Tailwind CSS v3 only. Tailwind v4 projects use the CSS-first entry
 * instead: `@import "@soli92/solids/css/tailwind.css"` (see docs/shadcn-integration.md).
 * This preset stays published as `@soli92/solids/tailwind-preset` for existing v3
 * consumers; it receives no new features.
 *
 * Install: tailwindcss@3, tailwindcss-animate, @soli92/solids.
 * In tailwind.config: presets: [require("@soli92/solids/tailwind-preset")].
 * In globals.css: import SoliDS index.css, then Tailwind layers.
 */
const { fontFamily } = require("tailwindcss/defaultTheme");

/** @type {import("tailwindcss").Config} */
module.exports = {
  darkMode: [
    "class",
    '[data-theme="dark"]',
    '[data-theme="cyberpunk"]',
    '[data-theme="90s-party"]',
    '[data-theme="steampunk"]',
    '[data-theme="captain-america"]',
    '[data-theme="ichigo"]',
    '[data-theme="inuyasha"]',
    '[data-theme="sasuke"]',
    '[data-theme="vegeta"]',
    '[data-theme="zoro"]',
  ],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        card: {
          DEFAULT: "var(--card)",
          foreground: "var(--card-foreground)",
        },
        popover: {
          DEFAULT: "var(--popover)",
          foreground: "var(--popover-foreground)",
        },
        primary: {
          DEFAULT: "var(--primary)",
          foreground: "var(--primary-foreground)",
          container: "var(--primary-container)",
          "container-foreground": "var(--primary-container-foreground)",
        },
        secondary: {
          DEFAULT: "var(--secondary)",
          foreground: "var(--secondary-foreground)",
          solid: "var(--secondary-solid)",
          "solid-foreground": "var(--secondary-solid-foreground)",
        },
        muted: {
          DEFAULT: "var(--muted)",
          foreground: "var(--muted-foreground)",
        },
        accent: {
          DEFAULT: "var(--accent)",
          foreground: "var(--accent-foreground)",
        },
        destructive: {
          DEFAULT: "var(--destructive)",
          foreground: "var(--destructive-foreground)",
          container: "var(--destructive-container)",
          "container-foreground": "var(--destructive-container-foreground)",
        },
        /* M3 color roles not named by shadcn (EP-007), same as tailwind.css. */
        tertiary: {
          DEFAULT: "var(--tertiary)",
          foreground: "var(--tertiary-foreground)",
          container: "var(--tertiary-container)",
          "container-foreground": "var(--tertiary-container-foreground)",
        },
        surface: {
          DEFAULT: "var(--surface)",
          dim: "var(--surface-dim)",
          bright: "var(--surface-bright)",
          "container-lowest": "var(--surface-container-lowest)",
          "container-low": "var(--surface-container-low)",
          container: "var(--surface-container)",
          "container-high": "var(--surface-container-high)",
          "container-highest": "var(--surface-container-highest)",
        },
        "on-surface": {
          DEFAULT: "var(--on-surface)",
          variant: "var(--on-surface-variant)",
        },
        inverse: {
          DEFAULT: "var(--inverse)",
          foreground: "var(--inverse-foreground)",
          primary: "var(--inverse-primary)",
        },
        scrim: "var(--scrim)",
        outline: {
          DEFAULT: "var(--outline)",
          variant: "var(--outline-variant)",
        },
        border: "var(--border)",
        input: "var(--input)",
        ring: "var(--ring)",
        chart: {
          1: "var(--chart-1)",
          2: "var(--chart-2)",
          3: "var(--chart-3)",
          4: "var(--chart-4)",
          5: "var(--chart-5)",
        },
        sidebar: {
          DEFAULT: "var(--sidebar)",
          foreground: "var(--sidebar-foreground)",
          primary: "var(--sidebar-primary)",
          "primary-foreground": "var(--sidebar-primary-foreground)",
          accent: "var(--sidebar-accent)",
          "accent-foreground": "var(--sidebar-accent-foreground)",
          border: "var(--sidebar-border)",
          ring: "var(--sidebar-ring)",
        },
        "sd-primary": "var(--sd-color-primary-default)",
        "sd-success": "var(--sd-color-intent-success)",
        "sd-warning": "var(--sd-color-intent-warning)",
        "sd-danger": "var(--sd-color-intent-danger)",
        "sd-info": "var(--sd-color-intent-info)",
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
        "corner-none": "var(--sd-corner-none)",
        "corner-xs": "var(--sd-corner-extra-small)",
        "corner-sm": "var(--sd-corner-small)",
        "corner-md": "var(--sd-corner-medium)",
        "corner-lg": "var(--sd-corner-large)",
        "corner-lg-inc": "var(--sd-corner-large-increased)",
        "corner-xl": "var(--sd-corner-extra-large)",
        "corner-xl-inc": "var(--sd-corner-extra-large-increased)",
        "corner-2xl": "var(--sd-corner-extra-extra-large)",
        "corner-full": "var(--sd-corner-full)",
      },
      fontFamily: {
        sans: ["var(--sd-font-body)", ...fontFamily.sans],
        serif: ["var(--sd-font-heading)", ...fontFamily.serif],
        heading: ["var(--sd-font-heading)", ...fontFamily.serif],
        mono: ["var(--sd-font-mono)", ...fontFamily.mono],
      },
      boxShadow: {
        sm: "var(--sd-shadow-sm)",
        md: "var(--sd-shadow-md)",
        lg: "var(--sd-shadow-lg)",
        xl: "var(--sd-shadow-xl)",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};
