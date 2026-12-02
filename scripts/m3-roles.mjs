/**
 * SoliDS — M3 color roles (EP-007)
 * ---------------------------------
 * Writes the `color.role` block (Material 3 color roles: surface-container-*,
 * on-*, outline, tertiary, *-container, inverse, scrim) into
 * src/tokens/semantic.json and every src/tokens/themes/*.json.
 *
 * - light / dark: explicit tonal values (design/m3-expressive/spec.md), seed
 *   #2563EB, tonal palettes approximated in OKLCH.
 * - named themes: derived from the theme's own legacy tokens (bg, text,
 *   border, primary, …) so each theme keeps its identity, then every text
 *   pair is nudged until it reaches WCAG AA (4.5:1) and `outline` reaches the
 *   non-text 3:1 on every surface container.
 *
 * Idempotent: an existing `role` block is replaced. Run with
 *   node ./scripts/m3-roles.mjs            (write)
 *   node ./scripts/m3-roles.mjs --check    (report only, exit 1 on failure)
 *
 * The contrast helpers are exported for scripts/tokens-sanity.mjs.
 */
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const TOKENS = join(ROOT, "src", "tokens");

/* ── color math ──────────────────────────────────────────── */

export const parseHex = (h) => {
  let s = String(h).trim().replace(/^#/, "");
  if (s.length === 3) s = [...s].map((c) => c + c).join("");
  if (!/^[0-9a-fA-F]{6}$/.test(s)) throw new Error(`m3-roles: not a hex color: ${h}`);
  return [0, 2, 4].map((i) => parseInt(s.slice(i, i + 2), 16));
};
const toHex = (rgb) =>
  "#" + rgb.map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, "0")).join("").toUpperCase();
const lin = (c) => {
  const v = c / 255;
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
};
export const luminance = (hex) => {
  const [r, g, b] = parseHex(hex).map(lin);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
export const contrast = (a, b) => {
  const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
};
/** Linear sRGB mix: t = 0 → a, t = 1 → b. */
const mix = (a, b, t) => {
  const A = parseHex(a);
  const B = parseHex(b);
  return toHex(A.map((v, i) => v + (B[i] - v) * t));
};
/** Moves fg toward black or white (whichever raises contrast) until it reaches min on every bg. */
const ensure = (fg, bgs, min) => {
  const list = Array.isArray(bgs) ? bgs : [bgs];
  const worst = (c) => Math.min(...list.map((b) => contrast(c, b)));
  if (worst(fg) >= min) return fg.toUpperCase();
  const darkBg = luminance(list[0]) < 0.18;
  const target = darkBg ? "#FFFFFF" : "#000000";
  for (let t = 0.02; t <= 1.0001; t += 0.02) {
    const c = mix(fg, target, t);
    if (worst(c) >= min) return c;
  }
  return target;
};

/* ── role list ───────────────────────────────────────────── */

export const ROLE_KEYS = [
  "primary", "on-primary", "primary-container", "on-primary-container",
  "secondary", "on-secondary", "secondary-container", "on-secondary-container",
  "tertiary", "on-tertiary", "tertiary-container", "on-tertiary-container",
  "error", "on-error", "error-container", "on-error-container",
  "surface", "surface-dim", "surface-bright",
  "surface-container-lowest", "surface-container-low", "surface-container",
  "surface-container-high", "surface-container-highest",
  "on-surface", "on-surface-variant", "outline", "outline-variant",
  "inverse-surface", "inverse-on-surface", "inverse-primary",
  "scrim", "shadow",
];

export const SURFACE_KEYS = [
  "surface", "surface-container-lowest", "surface-container-low", "surface-container",
  "surface-container-high", "surface-container-highest",
];

/** Text pairs [fg, bg] that must reach 4.5:1 (non-text pairs listed separately). */
export const TEXT_PAIRS = [
  ["on-primary", "primary"], ["on-primary-container", "primary-container"],
  ["on-secondary", "secondary"], ["on-secondary-container", "secondary-container"],
  ["on-tertiary", "tertiary"], ["on-tertiary-container", "tertiary-container"],
  ["on-error", "error"], ["on-error-container", "error-container"],
  ["inverse-on-surface", "inverse-surface"],
  ...SURFACE_KEYS.flatMap((s) => [["on-surface", s], ["on-surface-variant", s]]),
  // primary and error are also text: outlined/text/elevated buttons, selected
  // tabs, menu triggers, destructive menu items, field errors (review iter2 N-01).
  ...SURFACE_KEYS.flatMap((s) => [["primary", s], ["error", s]]),
];

/* ── explicit light / dark (designer spec) ───────────────── */

const LIGHT = {
  primary: "#1C55D0", "on-primary": "#FFFFFF", "primary-container": "#D4E3FF", "on-primary-container": "#001258",
  secondary: "#535F76", "on-secondary": "#FFFFFF", "secondary-container": "#D5E3FE", "on-secondary-container": "#121B2E",
  tertiary: "#6650A4", "on-tertiary": "#FFFFFF", "tertiary-container": "#E4DFFF", "on-tertiary-container": "#260256",
  error: "#BD1017", "on-error": "#FFFFFF", "error-container": "#FEDAD5", "on-error-container": "#420001",
  surface: "#F6F9FF", "surface-dim": "#D7DADF", "surface-bright": "#F6F9FF",
  "surface-container-lowest": "#FFFFFF", "surface-container-low": "#F1F4F9", "surface-container": "#EBEEF3",
  "surface-container-high": "#E5E8EE", "surface-container-highest": "#E0E3E8",
  "on-surface": "#1A1C1F", "on-surface-variant": "#424750", outline: "#727781", "outline-variant": "#C1C7D1",
  "inverse-surface": "#2E3035", "inverse-on-surface": "#EEF1F6", "inverse-primary": "#AAC7FF",
  scrim: "#000000", shadow: "#000000",
};

const DARK = {
  primary: "#AAC7FF", "on-primary": "#002486", "primary-container": "#0239B4", "on-primary-container": "#D4E3FF",
  secondary: "#B9C7E1", "on-secondary": "#263045", "secondary-container": "#3B475D", "on-secondary-container": "#D5E3FE",
  tertiary: "#CABEFF", "on-tertiary": "#391F6F", "tertiary-container": "#4F3789", "on-tertiary-container": "#E4DFFF",
  error: "#FEB4AB", "on-error": "#690004", "error-container": "#92060D", "on-error-container": "#FEDAD5",
  surface: "#111317", "surface-dim": "#111317", "surface-bright": "#37393D",
  "surface-container-lowest": "#0C0E12", "surface-container-low": "#1A1C1F", "surface-container": "#1E2023",
  "surface-container-high": "#282A2E", "surface-container-highest": "#333539",
  "on-surface": "#E0E3E8", "on-surface-variant": "#C1C7D1", outline: "#8C919B", "outline-variant": "#424750",
  "inverse-surface": "#E0E3E8", "inverse-on-surface": "#2E3035", "inverse-primary": "#1C55D0",
  scrim: "#000000", shadow: "#000000",
};

/* ── derivation for named themes ─────────────────────────── */

const derive = (color) => {
  const canvas = color.bg.canvas;
  const isDark = luminance(canvas) < 0.18;
  const text = color.text.primary;
  const r = {};

  // Surfaces: tonal steps from canvas toward on-surface.
  r.surface = canvas.toUpperCase();
  r["surface-container-lowest"] = isDark ? mix(canvas, "#000000", 0.35) : "#FFFFFF";
  r["surface-container-low"] = mix(canvas, text, 0.03);
  r["surface-container"] = mix(canvas, text, 0.06);
  r["surface-container-high"] = mix(canvas, text, 0.09);
  r["surface-container-highest"] = mix(canvas, text, 0.12);
  r["surface-dim"] = isDark ? r.surface : mix(canvas, text, 0.14);
  r["surface-bright"] = isDark ? mix(canvas, text, 0.18) : r.surface;

  const surfaces = SURFACE_KEYS.map((k) => r[k]);
  r["on-surface"] = ensure(text, surfaces, 4.5);
  r["on-surface-variant"] = ensure(color.text.secondary, surfaces, 4.5);
  r.outline = ensure(color.border.strong, surfaces, 3);
  r["outline-variant"] = color.border.default.toUpperCase();

  const surfacesFor = () => surfaces;
  const accent = (base, on) => {
    // primary is used as text on every surface container: AA 4.5:1 on all of them.
    const main = ensure(base, surfacesFor(base), 4.5);
    const onMain = ensure(on, main, 4.5);
    const container = mix(base, canvas, isDark ? 0.62 : 0.8);
    const onContainer = ensure(mix(base, text, 0.5), container, 4.5);
    return [main, onMain, container, onContainer];
  };
  [r.primary, r["on-primary"], r["primary-container"], r["on-primary-container"]] =
    accent(color.primary.default, color.primary.foreground);
  [r.secondary, r["on-secondary"], r["secondary-container"], r["on-secondary-container"]] = [
    ensure(color.text.secondary, canvas, 4.5),
    ensure(canvas, ensure(color.text.secondary, canvas, 4.5), 4.5),
    color.secondary.default.toUpperCase(),
    ensure(color.secondary.foreground, color.secondary.default, 4.5),
  ];
  [r.tertiary, r["on-tertiary"], r["tertiary-container"], r["on-tertiary-container"]] =
    accent(color.intent.info, isDark ? canvas : "#FFFFFF");
  r.error = ensure(color.destructive.default, surfaces, 4.5);
  r["on-error"] = ensure(color.destructive.foreground, r.error, 4.5);
  r["error-container"] = color.intent["danger-bg"].toUpperCase();
  r["on-error-container"] = ensure(color.intent["danger-text"], r["error-container"], 4.5);

  r["inverse-surface"] = r["on-surface"];
  r["inverse-on-surface"] = ensure(canvas, r["inverse-surface"], 4.5);
  r["inverse-primary"] = mix(color.primary.default, isDark ? "#000000" : "#FFFFFF", 0.35);
  r.scrim = "#000000";
  r.shadow = "#000000";

  return Object.fromEntries(ROLE_KEYS.map((k) => [k, r[k]]));
};

/* ── checks ──────────────────────────────────────────────── */

export const checkRoles = (label, role) => {
  const errors = [];
  for (const k of ROLE_KEYS) if (!role?.[k]) errors.push(`${label}: color.role.${k} mancante`);
  if (errors.length) return errors;
  for (const [fg, bg] of TEXT_PAIRS) {
    const c = contrast(role[fg], role[bg]);
    if (c < 4.5) errors.push(`${label}: ${fg} su ${bg} = ${c.toFixed(2)}:1 (< 4.5)`);
  }
  for (const s of SURFACE_KEYS) {
    const c = contrast(role.outline, role[s]);
    if (c < 3) errors.push(`${label}: outline su ${s} = ${c.toFixed(2)}:1 (< 3)`);
  }
  for (const k of ["primary", "error"]) {
    const c = contrast(role[k], role.surface);
    if (c < 3) errors.push(`${label}: ${k} su surface = ${c.toFixed(2)}:1 (< 3, non-text)`);
  }
  return errors;
};

/* ── write ───────────────────────────────────────────────── */

/** Replaces (or inserts) the "role" block right after `"color": {`, keeping the rest of the file as is. */
const writeRoleBlock = (path, role) => {
  let src = readFileSync(path, "utf8");
  src = src.replace(/\n    "role": \{[^}]*\},?/, "");
  const block =
    `\n    "role": {\n` +
    `      "_comment": "Material 3 color roles (EP-007). Generated by scripts/m3-roles.mjs: edit the script, not this block.",\n` +
    ROLE_KEYS.map((k) => `      "${k}": "${role[k]}"`).join(",\n") +
    `\n    },`;
  const i = src.indexOf(`"color": {`);
  if (i < 0) throw new Error(`m3-roles: no "color" block in ${path}`);
  const at = i + `"color": {`.length;
  src = src.slice(0, at) + block + src.slice(at);
  JSON.parse(src);
  writeFileSync(path, src, "utf8");
};

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const checkOnly = process.argv.includes("--check");
  const themesDir = join(TOKENS, "themes");
  const files = readdirSync(themesDir).filter((f) => f.endsWith(".json")).sort();
  const errors = [];
  const semantic = JSON.parse(readFileSync(join(TOKENS, "semantic.json"), "utf8"));
  for (const f of files) {
    const name = basename(f, ".json");
    const path = join(themesDir, f);
    const theme = JSON.parse(readFileSync(path, "utf8"));
    // Named themes override only some keys: fall back to semantic defaults.
    const color = {};
    for (const g of ["bg", "text", "border", "primary", "secondary", "intent", "destructive"]) {
      color[g] = { ...semantic.color[g], ...(theme.color?.[g] ?? {}) };
    }
    const role = name === "light" ? LIGHT : name === "dark" ? DARK : derive(color);
    errors.push(...checkRoles(`themes.${name}`, role));
    if (!checkOnly) writeRoleBlock(path, role);
    console.log(`m3-roles: ${name.padEnd(16)} surface ${role.surface}  primary ${role.primary}  outline ${role.outline}`);
  }
  if (!checkOnly) writeRoleBlock(join(TOKENS, "semantic.json"), LIGHT);
  if (errors.length) {
    console.error(errors.join("\n"));
    process.exit(1);
  }
  console.log(`m3-roles: ${checkOnly ? "check" : "write"} OK (${files.length} temi + semantic)`);
}
