/**
 * SoliDS Build Script
 * --------------------
 * Generates the `dist/` folder from `src/` sources.
 *
 * Output:
 *   dist/tokens/tokens.json          — merged token tree (base + semantic + all themes)
 *   dist/css/variables.css           — :root CSS vars from semantic (light defaults)
 *   dist/css/themes.css              — [data-theme="…"] overrides + OS dark fallback
 *   dist/css/shadcn.css              — shadcn/ui variable mapping layer
 *   dist/css/base.css                — base resets / global styles
 *   dist/css/utilities.css           — utility classes
 *   dist/css/index.css               — entrypoint that @imports all of the above
 *   dist/css/tailwind.css            — Tailwind v4 entry (index.css in @layer base + @theme bridge)
 */

import {
  mkdirSync,
  readFileSync,
  readdirSync,
  writeFileSync,
  cpSync,
  rmSync,
} from "node:fs";
import { basename, join } from "node:path";
import ts from "typescript";

const SRC = "src";
const DIST = "dist";

/* ── helpers ─────────────────────────────────────────────── */

const readJson = (p) => JSON.parse(readFileSync(p, "utf8"));
const ensureDir = (p) => mkdirSync(p, { recursive: true });
const cleanDist = () => rmSync(DIST, { recursive: true, force: true });
const transpileTs = (sourcePath, outputPath) => {
  const source = readFileSync(sourcePath, "utf8");
  const result = ts.transpileModule(source, {
    compilerOptions: {
      target: ts.ScriptTarget.ES2020,
      module: ts.ModuleKind.ESNext,
      jsx: ts.JsxEmit.ReactJSX,
      moduleResolution: ts.ModuleResolutionKind.Bundler,
      esModuleInterop: true,
      skipLibCheck: true,
    },
    fileName: sourcePath,
  });
  const withEsmExtensions = result.outputText.replace(
    /(from\s+["']\.{1,2}\/[^"']+)(["'])/g,
    (_, prefix, quote) => (prefix.endsWith(".js") ? `${prefix}${quote}` : `${prefix}.js${quote}`)
  );
  writeFileSync(outputPath, withEsmExtensions, "utf8");
};

/** Emits .d.ts for the given entry points (ESM: relative imports get .js). */
const emitDeclarations = (entries, outDir) => {
  const program = ts.createProgram(entries, {
    declaration: true,
    emitDeclarationOnly: true,
    outDir,
    rootDir: join(SRC, "scaffold"),
    target: ts.ScriptTarget.ES2020,
    module: ts.ModuleKind.ESNext,
    moduleResolution: ts.ModuleResolutionKind.Bundler,
    lib: ["lib.es2020.d.ts", "lib.dom.d.ts"],
    strict: true,
    skipLibCheck: true,
  });
  const diagnostics = ts.getPreEmitDiagnostics(program);
  if (diagnostics.length > 0) {
    const msg = ts.formatDiagnostics(diagnostics, {
      getCanonicalFileName: (f) => f,
      getCurrentDirectory: () => process.cwd(),
      getNewLine: () => "\n",
    });
    throw new Error(`SoliDS build: type errors\n${msg}`);
  }
  program.emit(undefined, (fileName, text) => {
    writeFileSync(
      fileName,
      text.replace(/(from\s+["']\.{1,2}\/[^"']+?)(["'])/g, (_, a, q) => (a.endsWith(".js") ? `${a}${q}` : `${a}.js${q}`)),
      "utf8"
    );
  });
};

const filterMetaVars = (pairs) => pairs.filter(([k]) => !k.startsWith("--sd-_"));

/** Segmenti JSON tipo "0.5" → "0-5" così il nome `--sd-space-0-5` è valido per i parser CSS (es. Turbopack). */
const cssVarKeySegment = (k) => String(k).replace(/\./g, "-");

/**
 * Recursively flatten a nested token object into CSS variable pairs.
 * { color: { text: { primary: "#111" } } }
 *  → [["--sd-color-text-primary", "#111"]]
 */
const flattenToCssVars = (obj, prefix = []) => {
  const out = [];
  for (const [k, v] of Object.entries(obj)) {
    if (k.startsWith("_")) continue; // skip _comment, _schema, etc.
    const path = [...prefix, k];
    if (v && typeof v === "object" && !Array.isArray(v)) {
      out.push(...flattenToCssVars(v, path));
    } else {
      const name = path.map(cssVarKeySegment).join("-");
      out.push([`--sd-${name}`, String(v)]);
    }
  }
  return out;
};

/** Render a CSS block: selector { --var: value; } */
const toBlock = (selector, pairs) =>
  `${selector} {\n${pairs.map(([n, v]) => `  ${n}: ${v};`).join("\n")}\n}\n`;

/* ── main ────────────────────────────────────────────────── */

const main = () => {
  cleanDist();
  ensureDir(join(DIST, "css"));
  ensureDir(join(DIST, "tokens"));
  ensureDir(join(DIST, "tailwind"));
  ensureDir(join(DIST, "icons"));
  ensureDir(join(DIST, "scaffold"));
  ensureDir(join(DIST, "brand-assets"));

  /* 1 – Read sources */
  const base = readJson(join(SRC, "tokens", "base.json"));
  const semantic = readJson(join(SRC, "tokens", "semantic.json"));

  const themesDir = join(SRC, "tokens", "themes");
  const themeFileNames = readdirSync(themesDir)
    .filter((f) => f.endsWith(".json"))
    .sort();

  /** @type {Record<string, object>} */
  const themes = {};
  for (const f of themeFileNames) {
    const name = basename(f, ".json");
    themes[name] = readJson(join(themesDir, f));
  }

  if (!themes.light || !themes.dark) {
    throw new Error("SoliDS build: themes/light.json and themes/dark.json are required.");
  }

  const light = themes.light;
  const dark = themes.dark;

  /* 2 – Merged token JSON for consumers (style-dictionary compatible) */
  const tokens = {
    $schema: "https://solids.design/tokens.schema.json",
    base,
    semantic,
    themes,
  };
  writeFileSync(
    join(DIST, "tokens", "tokens.json"),
    JSON.stringify(tokens, null, 2),
    "utf8"
  );

  /* 3 – CSS variables
   *   :root      = base tokens + semantic defaults (= light theme)
   *   :root also gets [data-theme="light"] so it can be toggled explicitly
   *   [data-theme="<name>"] = per-theme overrides (all JSON files except light, which is baked into :root)
   *   @media prefers-color-scheme: dark on :root:not([data-theme]) only — avoids clobbering fantasy/cyberpunk, etc.
   */
  const baseVars = flattenToCssVars(base);
  const semanticVars = flattenToCssVars(semantic);
  const lightVars = filterMetaVars(flattenToCssVars(light));

  const rootVars = filterMetaVars([...baseVars, ...semanticVars, ...lightVars]);

  const variablesCss =
    `/* SoliDS — CSS Variables (auto-generated, do not edit) */\n\n` +
    toBlock(":root", rootVars) +
    `\n` +
    toBlock('[data-theme="light"]', lightVars);

  let themesCss = `/* SoliDS — Theme overrides (auto-generated, do not edit) */\n\n`;
  themesCss += toBlock('[data-theme="dark"]', filterMetaVars(flattenToCssVars(dark)));

  for (const name of Object.keys(themes)) {
    if (name === "light" || name === "dark") continue;
    themesCss += `\n${toBlock(
      `[data-theme="${name}"]`,
      filterMetaVars(flattenToCssVars(themes[name]))
    )}`;
  }

  /* Motion scheme switch (M3 Expressive): :root maps --sd-motion-spring-* to the
   * expressive scheme (semantic.json); [data-motion="standard"] remaps the same
   * aliases to the standard scheme of base.json for its subtree. */
  const springAliases = flattenToCssVars({ motion: { spring: semantic.motion.spring } });
  const standardScheme = springAliases.map(([n]) => {
    const target = n.replace("--sd-motion-spring-", "--sd-motion-standard-");
    if (!baseVars.some(([b]) => b === target)) {
      throw new Error(`SoliDS build: ${target} missing in base.json motion.standard`);
    }
    return [n, `var(${target})`];
  });
  themesCss += `\n${toBlock('[data-motion="standard"]', standardScheme)}`;

  const darkFlat = filterMetaVars(flattenToCssVars(dark));
  themesCss +=
    `\n@media (prefers-color-scheme: dark) {\n` +
    `  :root:not([data-theme]) {\n` +
    darkFlat.map(([n, v]) => `    ${n}: ${v};`).join("\n") +
    `\n  }\n}\n`;

  /* 4 – index.css entrypoint */
  const indexCss =
    `/* SoliDS — Entrypoint (auto-generated, do not edit) */\n` +
    `@import "./variables.css";\n` +
    `@import "./themes.css";\n` +
    `@import "./shadcn.css";\n` +
    `@import "./base.css";\n` +
    `@import "./utilities.css";\n`;

  /* 5 – Write generated CSS */
  writeFileSync(join(DIST, "css", "variables.css"), variablesCss, "utf8");
  writeFileSync(join(DIST, "css", "themes.css"), themesCss, "utf8");
  writeFileSync(join(DIST, "css", "index.css"), indexCss, "utf8");

  /* 6 – Copy static sources */
  cpSync(join(SRC, "css", "shadcn.css"), join(DIST, "css", "shadcn.css"));
  cpSync(join(SRC, "css", "base.css"), join(DIST, "css", "base.css"));
  cpSync(join(SRC, "css", "utilities.css"), join(DIST, "css", "utilities.css"));
  cpSync(join(SRC, "css", "tailwind.css"), join(DIST, "css", "tailwind.css"));

  cpSync(join(SRC, "tailwind", "preset.cjs"), join(DIST, "tailwind", "preset.cjs"));
  for (const f of readdirSync(join(SRC, "icons")).filter((x) => /\.tsx?$/.test(x))) {
    transpileTs(join(SRC, "icons", f), join(DIST, "icons", f.replace(/\.tsx?$/, ".js")));
  }
  transpileTs(join(SRC, "scaffold", "pane-resize.ts"), join(DIST, "scaffold", "pane-resize.js"));
  transpileTs(join(SRC, "scaffold", "index.ts"), join(DIST, "scaffold", "index.js"));
  emitDeclarations([join(SRC, "scaffold", "index.ts")], join(DIST, "scaffold"));
  // Marchio Soli v1: nomi canonici (logo*.svg, png/, favicon/).
  cpSync(join("docs", "brand-assets", "soli-logo"), join(DIST, "brand-assets", "soli-logo"), {
    recursive: true,
  });
  // Deprecati dal marchio v1: stessi nomi soli-icon-*, disegno nuovo.
  cpSync(join("docs", "brand-assets", "soli-icons"), join(DIST, "brand-assets", "soli-icons"), {
    recursive: true,
  });
  cpSync(
    join("docs", "brand-assets", "soli-category-icons"),
    join(DIST, "brand-assets", "soli-category-icons"),
    {
      recursive: true,
    }
  );
  cpSync(join("docs", "brand-assets", "workspace-icons"), join(DIST, "brand-assets", "workspace-icons"), {
    recursive: true,
  });
  cpSync(
    join("docs", "brand-assets", "workspace-icons-normalized"),
    join(DIST, "brand-assets", "workspace-icons-normalized"),
    {
      recursive: true,
    }
  );
  const normalizedIndexPath = join(
    DIST,
    "brand-assets",
    "workspace-icons-normalized",
    "index.json"
  );
  const normalizedIndex = readJson(normalizedIndexPath);
  const normalizedCategories = Object.keys(normalizedIndex.categories ?? {});
  const normalizedFiles = normalizedCategories.flatMap(
    (category) => normalizedIndex.categories[category]?.files ?? []
  );
  const workspaceIconsIndexJs =
    `/* Auto-generated by scripts/build.mjs */\n` +
    `export const workspaceIconsIndex = ${JSON.stringify(normalizedIndex, null, 2)};\n` +
    `export default workspaceIconsIndex;\n`;
  writeFileSync(
    join(DIST, "brand-assets", "workspace-icons-normalized", "index.js"),
    workspaceIconsIndexJs,
    "utf8"
  );
  const categoryUnion =
    normalizedCategories.length > 0
      ? normalizedCategories.map((c) => `"${c}"`).join(" | ")
      : "never";
  const fileUnion =
    normalizedFiles.length > 0
      ? normalizedFiles.map((f) => `"${f}"`).join(" | ")
      : "never";
  const workspaceIconsIndexDts =
    `/* Auto-generated by scripts/build.mjs */\n` +
    `export type WorkspaceIconCategory = ${categoryUnion};\n` +
    `export type WorkspaceIconFile = ${fileUnion};\n` +
    `export interface WorkspaceIconsIndex {\n` +
    `  count: number;\n` +
    `  categories: Record<WorkspaceIconCategory, { count: number; files: WorkspaceIconFile[] }>;\n` +
    `}\n` +
    `export declare const workspaceIconsIndex: WorkspaceIconsIndex;\n` +
    `export default workspaceIconsIndex;\n`;
  writeFileSync(
    join(DIST, "brand-assets", "workspace-icons-normalized", "index.d.ts"),
    workspaceIconsIndexDts,
    "utf8"
  );

  console.log("✅ SoliDS build complete!");
  console.log(`   dist/tokens/tokens.json`);
  console.log(`   dist/css/index.css (variables → themes → shadcn → base → utilities)`);
  console.log(`   dist/icons/index.js`);
  console.log(`   dist/scaffold/index.{js,d.ts} (pane drag handle)`);
  console.log(`   dist/icons/logo.js (<Logo>, <LogoMark>, <LogoWordmark>)`);
  console.log(`   dist/brand-assets/soli-logo/logo*.svg, png/, favicon/`);
  console.log(`   dist/brand-assets/soli-icons/*.{svg,png} (deprecato)`);
  console.log(`   dist/brand-assets/soli-category-icons/soli-icon-{app-icon|apple-touch|favicon|logo|symbol}.{svg,png} (deprecato)`);
  console.log(`   dist/brand-assets/workspace-icons/**/*.{svg,png}`);
  console.log(`   dist/brand-assets/workspace-icons-normalized/soli-icon-*`);
  console.log(`   dist/brand-assets/workspace-icons-normalized/index.{js,d.ts,json}`);
  console.log(`   dist/css/tailwind.css (Tailwind v4 entry)`);
  console.log(`   dist/tailwind/preset.cjs (legacy, Tailwind v3)`);
};

main();
