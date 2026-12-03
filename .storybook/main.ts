import type { StorybookConfig } from "@storybook/react-vite";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { mergeConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";
import remarkGfm from "remark-gfm";

const storybookDir = path.dirname(fileURLToPath(import.meta.url));

/** GitHub Pages project site: set SB_BASE=/solids/ in CI */
function storybookBase(): string | null {
  const raw = process.env.SB_BASE?.trim();
  if (!raw) return null;
  return raw.endsWith("/") ? raw : `${raw}/`;
}

const sbBase = storybookBase();

const config: StorybookConfig = {
  framework: "@storybook/react-vite",

  stories: ["../docs/**/*.mdx", "../src/**/*.stories.@(js|jsx|ts|tsx|mdx)"],
  staticDirs: [
    // Marchio Soli v1: favicon set, lockup per brandImage, asset scaricabili dalle linee guida.
    {
      from: "../docs/brand-assets/soli-logo",
      to: "/soli-logo",
    },
    // Deprecato (nomi soli-icon-* con il disegno nuovo): resta servito per i link esistenti.
    {
      from: "../docs/brand-assets/soli-category-icons",
      to: "/soli-category-icons",
    },
  ],

  addons: [
    {
      name: "@storybook/addon-docs",
      // GFM: tables, task lists and strikethrough in docs/**/*.mdx.
      options: { mdxPluginOptions: { mdxCompileOptions: { remarkPlugins: [remarkGfm] } } },
    },
    "@storybook/addon-essentials",
  ],

  typescript: {
    reactDocgen: false,
  },

  docs: {
    autodocs: false,
  },

  async viteFinal(config) {
    const rootDir = path.resolve(storybookDir, "..");
    const base = sbBase ?? "/";
    return mergeConfig(config, {
      base,
      plugins: [tailwindcss()],
      resolve: {
        alias: {
          "@": path.resolve(rootDir, "src"),
        },
        // Avoid two Reacts (preview + Radix / sonner / etc.); #130 "element type is invalid … undefined".
        dedupe: ["react", "react-dom"],
      },
      optimizeDeps: {
        include: ["react", "react-dom", "react/jsx-runtime"],
      },
    });
  },
};

export default config;
