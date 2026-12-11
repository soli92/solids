/**
 * Mirrors src/lib, src/hooks, src/components/ui → registry/solids/*
 * and writes registry.json: solids-utils, solids-icons, the solids-ui kit and one item per
 * component (`solids-<name>`, e.g. `npx shadcn add @solids/solids-chat`).
 *
 * A component item is derived from the imports of its file: npm packages become `dependencies`
 * (ranges from solids-ui-npm-deps.json, then package.json), `@/components/ui/<x>` becomes
 * `@solids/solids-<x>`, `@/lib/utils|initials|pane-resize` becomes `@solids/solids-utils`,
 * `@/lib/icons` becomes `@solids/solids-icons`, and the `@/hooks/<x>` it uses ship in its files
 * (their own imports resolved the same way).
 */
import {
  cpSync,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const REG = join(ROOT, "registry", "solids");

/* reset registry/solids (rebuild from src) */
rmSync(REG, { recursive: true, force: true });
mkdirSync(join(REG, "utils"), { recursive: true });

cpSync(join(ROOT, "src", "lib", "utils.ts"), join(REG, "utils", "utils.ts"));
cpSync(join(ROOT, "src", "lib", "initials.ts"), join(REG, "utils", "initials.ts"));
// Drag handle of the layout scaffold: standalone source, installed as lib/pane-resize.ts.
cpSync(join(ROOT, "src", "scaffold", "pane-resize.ts"), join(REG, "utils", "pane-resize.ts"));

const hooksSrc = join(ROOT, "src", "hooks");
const hooksDest = join(REG, "hooks");
const hookFiles = [];
if (existsSync(hooksSrc)) {
  mkdirSync(hooksDest, { recursive: true });
  for (const f of readdirSync(hooksSrc)) {
    cpSync(join(hooksSrc, f), join(hooksDest, f));
    hookFiles.push({ path: `registry/solids/hooks/${f}`, type: "registry:hook" });
  }
}

const uiSrc = join(ROOT, "src", "components", "ui");
for (const f of readdirSync(uiSrc).filter((x) => x.endsWith(".tsx"))) {
  const name = basename(f, ".tsx");
  const dir = join(REG, name);
  mkdirSync(dir, { recursive: true });
  cpSync(join(uiSrc, f), join(dir, f));
}

const uiNpm = JSON.parse(
  readFileSync(join(ROOT, "scripts", "solids-ui-npm-deps.json"), "utf8")
);
const deps = Object.entries(uiNpm).map(([name, range]) => `${name}@${range}`);

const uiFiles = readdirSync(uiSrc)
  .filter((x) => x.endsWith(".tsx"))
  .map((f) => ({
    path: `registry/solids/${basename(f, ".tsx")}/${f}`,
    type: "registry:ui",
  }));

const iconsSrc = join(ROOT, "src", "icons");
const iconFiles = [];
if (existsSync(iconsSrc)) {
  const iconsDest = join(REG, "icons");
  mkdirSync(iconsDest, { recursive: true });
  for (const f of readdirSync(iconsSrc)) {
    if (f.endsWith(".ts") || f.endsWith(".tsx")) {
      cpSync(join(iconsSrc, f), join(iconsDest, f));
      iconFiles.push({ path: `registry/solids/icons/${f}`, type: "registry:lib" });
    }
  }
}

const blockFiles = [...hookFiles, ...uiFiles];

/* ---------------------------------------------------------------- component items */

const pkg = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
const RANGES = { ...pkg.devDependencies, ...pkg.dependencies, ...uiNpm };
const PEERS = new Set(["react", "react-dom"]);
const UTILS = new Set(["@/lib/utils", "@/lib/initials", "@/lib/pane-resize"]);
const ANIMATE = /\b(?:animate-(?:in|out)|fade-(?:in|out)|zoom-(?:in|out)|slide-(?:in|out)-from)/;

function importsOf(text) {
  return [...text.matchAll(/(?:from|import)\s+["']([^"']+)["']/g)].map((m) => m[1]);
}

function npmName(spec) {
  const parts = spec.split("/");
  return spec.startsWith("@") ? parts.slice(0, 2).join("/") : parts[0];
}

function hookFile(name) {
  return readdirSync(hooksSrc).find((f) => f.replace(/\.tsx?$/, "") === name);
}

function title(name) {
  return name.split("-").map((w) => w[0].toUpperCase() + w.slice(1)).join(" ");
}

function componentItem(file) {
  const name = basename(file, ".tsx");
  const deps = new Set();
  const regDeps = new Set();
  const files = [{ path: `registry/solids/${name}/${file}`, type: "registry:ui" }];
  const seenHooks = new Set();
  let animated = false;
  const visit = (text) => {
    animated ||= ANIMATE.test(text);
    for (const spec of importsOf(text)) {
      if (spec.startsWith("@/components/ui/")) {
        const other = spec.slice("@/components/ui/".length);
        if (other !== name) regDeps.add(`@solids/solids-${other}`);
      } else if (UTILS.has(spec)) {
        regDeps.add("@solids/solids-utils");
      } else if (spec === "@/lib/icons" || spec.startsWith("@/lib/icons/")) {
        regDeps.add("@solids/solids-icons");
      } else if (spec.startsWith("@/hooks/")) {
        const hook = hookFile(spec.slice("@/hooks/".length));
        if (!hook) throw new Error(`${file}: hook not found for ${spec}`);
        if (!seenHooks.has(hook)) {
          seenHooks.add(hook);
          files.push({ path: `registry/solids/hooks/${hook}`, type: "registry:hook" });
          visit(readFileSync(join(hooksSrc, hook), "utf8"));
        }
      } else if (spec.startsWith("@/") || spec.startsWith(".")) {
        throw new Error(`${file}: unsupported import ${spec}`);
      } else {
        const dep = npmName(spec);
        if (!PEERS.has(dep)) deps.add(RANGES[dep] ? `${dep}@${RANGES[dep]}` : dep);
      }
    }
  };
  visit(readFileSync(join(uiSrc, file), "utf8"));
  const item = {
    name: `solids-${name}`,
    type: "registry:ui",
    title: `SoliDS ${title(name)}`,
    description: `Solo ${title(name)}, con le sue dipendenze.`,
    dependencies: [...deps].sort(),
    registryDependencies: [...regDeps].sort(),
    files,
  };
  if (animated) {
    item.dependencies = [...new Set([...item.dependencies, `tw-animate-css@${RANGES["tw-animate-css"]}`])].sort();
    item.css = { '@import "tw-animate-css"': {} };
  }
  return item;
}

function componentItems() {
  return readdirSync(uiSrc).filter((x) => x.endsWith(".tsx")).sort().map(componentItem);
}

const registry = {
  $schema: "https://ui.shadcn.com/schema/registry.json",
  name: "solids",
  homepage: "https://github.com/soli92/solids",
  items: [
    {
      name: "solids-utils",
      type: "registry:lib",
      title: "SoliDS utils",
      description: "Helper cn() (clsx + tailwind-merge), getInitials() (grafemi con Intl.Segmenter) e attachPaneResize() (drag handle dello scaffold M3).",
      dependencies: ["clsx", "tailwind-merge@^3.0.0"],
      files: [
        { path: "registry/solids/utils/utils.ts", type: "registry:lib" },
        { path: "registry/solids/utils/initials.ts", type: "registry:lib" },
        { path: "registry/solids/utils/pane-resize.ts", type: "registry:lib" },
      ],
    },
    {
      name: "solids-icons",
      type: "registry:lib",
      title: "SoliDS — icone SVG",
      description:
        "Set di icone stroke allineate ai token `--sd-color-icon-*` (varianti default, muted, primary, on-primary) e marchio Soli v1 (`Logo`, `LogoMark`, `LogoWordmark`, token `--sd-color-logo-*`; gli `IconSoli*` sono deprecati). Richiede @solids/solids-utils.",
      registryDependencies: ["@solids/solids-utils"],
      dependencies: ["react"],
      files: iconFiles,
    },
    {
      name: "solids-ui",
      type: "registry:block",
      title: "SoliDS — kit shadcn/ui completo",
      description:
        "Tutti i componenti UI + hooks installabili in un colpo. Richiede @solids/solids-utils. Dipendenze npm come da package.json del DS.",
      registryDependencies: ["@solids/solids-utils", "@solids/solids-icons"],
      dependencies: deps,
      css: { '@import "tw-animate-css"': {} },
      files: blockFiles,
    },
    ...componentItems(),
  ],
};

writeFileSync(join(ROOT, "registry.json"), JSON.stringify(registry, null, 2), "utf8");

console.log("✅ registry/solids mirrored from src/ + registry.json written");
