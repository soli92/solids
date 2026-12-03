// ============================================================
// @soli92/solids — Marchio «Soli» v1 (segno Ṡ «Spina», colore Verderame)
//
//   <Logo>          lockup orizzontale (default) o verticale
//   <LogoMark>      monogramma Ṡ; sotto 40 px usa le small 16/24/32
//   <LogoWordmark>  wordmark «Soli»
//
// Tracciati inline generati da scripts/generate-logo.mjs (niente <text>,
// niente fetch). Il marchio non ricade nella licenza MIT del codice:
// vedi Storybook, Foundations / Linee guida logo, «Marchio e licenza».
// ============================================================

import * as React from "react";
import { SOLIDS_ICON_SIZES, type SolidsIconSize } from "./solids-icon";
import { SOLI_LOGO_PATHS, type SoliLogoShape } from "./logo-paths";

/**
 * - `brand`: corpo `--sd-color-logo-ink`, punto `--sd-color-logo-accent`. Segue il tema:
 *   sui temi chiari corpo `#0B0F14` + punto Verderame `#0B8673`, sui temi scuri bianco + `#2E9A86`.
 * - `neutral`: un solo colore, `currentColor` (stampa, sfondi colorati misurati, contesti monocromi).
 * - `inverse`: bianco + punto `--sd-color-soli-brand-on-dark`, fisso, per un riquadro scuro dentro un tema chiaro.
 */
export type LogoAppearance = "brand" | "neutral" | "inverse";

export type LogoVariant = "horizontal" | "vertical";

type LogoPalette = { body: string; accent: string };

export const LOGO_APPEARANCES: Record<LogoAppearance, LogoPalette> = {
  brand: {
    body: "var(--sd-color-logo-ink, #0B0F14)",
    accent: "var(--sd-color-logo-accent, #0B8673)",
  },
  neutral: { body: "currentColor", accent: "currentColor" },
  inverse: {
    body: "var(--sd-color-white, #FFFFFF)",
    accent: "var(--sd-color-soli-brand-on-dark, #2E9A86)",
  },
};

/** Altezza minima in px (design/logo/consegna/misure.md §3). Sotto, il marchio non e' garantito leggibile. */
export const LOGO_MIN_SIZE = {
  horizontal: 50,
  vertical: 65,
  wordmark: 20,
  mark: 16,
} as const;

/** Sotto questa altezza <LogoMark> usa le small disegnate sulla griglia dei pixel (16/24/32). */
export const LOGO_MARK_SMALL_BELOW = 40;

const toPx = (size: SolidsIconSize) => (typeof size === "number" ? size : SOLIDS_ICON_SIZES[size]);

/** Monogramma per una data altezza: master sopra 40 px, altrimenti la small piu' grande che non supera `px`. */
export function soliMarkShapeFor(px: number): SoliLogoShape {
  if (px >= LOGO_MARK_SMALL_BELOW) return SOLI_LOGO_PATHS.mark;
  if (px >= 32) return SOLI_LOGO_PATHS.mark32;
  if (px >= 24) return SOLI_LOGO_PATHS.mark24;
  return SOLI_LOGO_PATHS.mark16;
}

type SvgBaseProps = Omit<React.SVGProps<SVGSVGElement>, "width" | "height" | "color" | "children" | "ref">;

type GraphicProps = SvgBaseProps & {
  shape: SoliLogoShape;
  palette: LogoPalette;
  width: number;
  height: number;
  label?: string;
  decorative?: boolean;
  /**
   * @internal Small sulla griglia dei pixel: la forma resta alla sua taglia nativa (1 unità = 1 px)
   * e il riquadro `width × height` le aggiunge margine su pixel interi, invece di scalarla.
   */
  native?: boolean;
};

/**
 * @internal Disegna una forma del marchio in un riquadro `width × height`, centrata se il riquadro
 * ha proporzioni diverse dalla forma (serve ai componenti deprecati `IconSoli*`).
 */
export const SoliLogoGraphic = React.forwardRef<SVGSVGElement, GraphicProps>(function SoliLogoGraphic(
  { shape, palette, width, height, label = "Soli", decorative = false, native = false, style, ...props },
  ref
) {
  const box = width / height;
  let vbW = shape.width;
  let vbH = shape.height;
  if (native) {
    vbW = Math.max(width, shape.width);
    vbH = Math.max(height, shape.height);
  } else if (Math.abs(box - vbW / vbH) > 0.001) {
    if (vbW / vbH > box) vbH = vbW / box;
    else vbW = vbH * box;
  }
  const r = (n: number) => Math.round(n * 100) / 100;
  // In modalità native il margine è arrotondato al pixel intero per non sfocare la small.
  const x = native ? -Math.floor((vbW - shape.width) / 2) : r(-(vbW - shape.width) / 2);
  const y = native ? -Math.floor((vbH - shape.height) / 2) : r(-(vbH - shape.height) / 2);
  const ariaHidden = props["aria-hidden"];
  const hidden = decorative || label === "" || ariaHidden === true || ariaHidden === "true";
  const a11y = hidden
    ? ({ "aria-hidden": true, focusable: "false" } as const)
    : ({ role: "img", "aria-label": label } as const);
  return (
    <svg
      ref={ref}
      xmlns="http://www.w3.org/2000/svg"
      viewBox={`${x} ${y} ${r(vbW)} ${r(vbH)}`}
      width={r(width)}
      height={r(height)}
      {...a11y}
      style={{ flexShrink: 0, ...style }}
      {...props}
    >
      <path style={{ fill: palette.body }} d={shape.body} />
      <path style={{ fill: palette.accent }} d={shape.accent} />
    </svg>
  );
});

type LogoCommonProps = SvgBaseProps & {
  /** Altezza: chiavi della scala icone SoliDS (`sm` 16, `md` 20, `lg` 24, `xl` 32) o px. */
  size?: SolidsIconSize;
  appearance?: LogoAppearance;
  /** Nome accessibile (`role="img"` + `aria-label`). Default «Soli». Non aggiungere la parola «logo». In un link, descrivi la destinazione. */
  label?: string;
  /** Solo decorativo (accanto al nome in testo, o dentro un link che ha gia' il nome): `aria-hidden`. Equivale a `label=""`. */
  decorative?: boolean;
};

export type LogoProps = LogoCommonProps & {
  /** `horizontal` (forma primaria, min 50 px) o `vertical` (slot quadrati, min 65 px). */
  variant?: LogoVariant;
};

export type LogoMarkProps = LogoCommonProps;
export type LogoWordmarkProps = LogoCommonProps;

/** Lockup «Soli»: monogramma Ṡ + wordmark. Forma primaria del marchio. */
export const Logo = React.forwardRef<SVGSVGElement, LogoProps>(function Logo(
  { variant = "horizontal", size, appearance = "brand", ...props },
  ref
) {
  const shape = SOLI_LOGO_PATHS[variant];
  const h = toPx(size ?? (variant === "vertical" ? 96 : 64));
  return (
    <SoliLogoGraphic
      ref={ref}
      shape={shape}
      palette={LOGO_APPEARANCES[appearance]}
      width={(h * shape.width) / shape.height}
      height={h}
      {...props}
    />
  );
});

/**
 * Monogramma Ṡ (quadrato). Sotto 40 px passa da solo alle small 16/24/32, disegnate alla loro taglia
 * nativa e centrate nel riquadro (es. a 20 px: small 16 con 2 px di margine), mai scalate di un fattore non intero.
 */
export const LogoMark = React.forwardRef<SVGSVGElement, LogoMarkProps>(function LogoMark(
  { size = "xl", appearance = "brand", ...props },
  ref
) {
  const px = toPx(size);
  const small = px < LOGO_MARK_SMALL_BELOW;
  const side = small ? Math.round(px) : px;
  return (
    <SoliLogoGraphic
      ref={ref}
      shape={soliMarkShapeFor(side)}
      palette={LOGO_APPEARANCES[appearance]}
      width={side}
      height={side}
      native={small}
      {...props}
    />
  );
});

/** Wordmark «Soli» da solo: il punto della i porta l'accento. Min 20 px. */
export const LogoWordmark = React.forwardRef<SVGSVGElement, LogoWordmarkProps>(function LogoWordmark(
  { size = "xl", appearance = "brand", ...props },
  ref
) {
  const shape = SOLI_LOGO_PATHS.wordmark;
  const h = toPx(size);
  return (
    <SoliLogoGraphic
      ref={ref}
      shape={shape}
      palette={LOGO_APPEARANCES[appearance]}
      width={(h * shape.width) / shape.height}
      height={h}
      {...props}
    />
  );
});
