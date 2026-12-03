import * as React from "react";
import type { Meta, StoryObj } from "@storybook/react";

import {
  Logo,
  LogoMark,
  LogoWordmark,
  LOGO_MIN_SIZE,
  type LogoAppearance,
  type LogoProps,
} from "@/icons";

/* ── helpers di presentazione ─────────────────────────────── */

const caption: React.CSSProperties = {
  fontFamily: "var(--sd-font-mono)",
  fontSize: "var(--sd-font-size-xs)",
  color: "var(--sd-color-text-secondary)",
};

function Panel({
  theme,
  surface,
  children,
  label,
}: {
  theme: "light" | "dark" | string;
  surface?: string;
  children: React.ReactNode;
  label: string;
}) {
  return (
    <figure
      data-theme={theme}
      style={{
        margin: 0,
        display: "grid",
        gap: "var(--sd-space-xs)",
        padding: "var(--sd-space-xs)",
        borderRadius: "var(--sd-radius-lg)",
        // La didascalia segue il tema del riquadro: lo sfondo del tema la tiene leggibile.
        background: "var(--sd-color-bg-canvas)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "var(--sd-space-lg)",
          flexWrap: "wrap",
          minHeight: 140,
          padding: "var(--sd-space-lg)",
          borderRadius: "var(--sd-radius-lg)",
          border: "1px solid var(--sd-color-border-default)",
          background: surface ?? "var(--sd-color-bg-canvas)",
          color: "var(--sd-color-text-primary)",
        }}
      >
        {children}
      </div>
      <figcaption style={caption}>{label}</figcaption>
    </figure>
  );
}

type Form = "horizontal" | "vertical" | "wordmark" | "mark";

function Graphic({ form, appearance, size }: { form: Form; appearance: LogoAppearance; size?: number }) {
  if (form === "wordmark") return <LogoWordmark appearance={appearance} size={size ?? 40} />;
  if (form === "mark") return <LogoMark appearance={appearance} size={size ?? 64} />;
  return <Logo variant={form} appearance={appearance} size={size ?? (form === "vertical" ? 112 : 72)} />;
}

const FORMS: Form[] = ["horizontal", "vertical", "wordmark", "mark"];
const APPEARANCES: LogoAppearance[] = ["brand", "neutral", "inverse"];
const ALL_THEMES = [
  "light", "dark", "fantasy", "cyberpunk", "90s-party", "steampunk",
  "captain-america", "ichigo", "inuyasha", "sasuke", "vegeta", "zoro",
] as const;

/* ── meta ──────────────────────────────────────────────────── */

const meta = {
  title: "Foundations / Logo",
  component: Logo,
  parameters: {
    layout: "padded",
    docs: {
      description: {
        component:
          "Marchio «Soli» v1: `<Logo>`, `<LogoMark>`, `<LogoWordmark>` da `@soli92/solids/icons`. Regole d'uso in **Foundations / Linee guida logo**.",
      },
    },
  },
  argTypes: {
    variant: { control: "inline-radio", options: ["horizontal", "vertical"] },
    appearance: { control: "inline-radio", options: APPEARANCES },
    size: { control: { type: "range", min: 16, max: 240, step: 2 } },
    label: { control: "text" },
    decorative: { control: "boolean" },
  },
} satisfies Meta<typeof Logo>;

export default meta;

type Story = StoryObj<LogoProps>;

/* ── storie ────────────────────────────────────────────────── */

export const Playground: Story = {
  args: { variant: "horizontal", appearance: "brand", size: 96, label: "Soli", decorative: false },
  render: (args) => (
    <div
      style={{
        padding: "var(--sd-space-xl)",
        background: args.appearance === "inverse" ? "#0B0F14" : "var(--sd-color-bg-canvas)",
        borderRadius: "var(--sd-radius-lg)",
        display: "inline-flex",
      }}
    >
      <Logo {...args} />
    </div>
  ),
};

/** Ogni forma × appearance sui due temi. `inverse` va solo su fondi scuri, quindi nel tema chiaro e' mostrato su un riquadro #0B0F14. */
export const VariantiPerTema: Story = {
  name: "Varianti × appearance × tema",
  render: () => (
    <div style={{ display: "grid", gap: "var(--sd-space-xl)" }}>
      {(["light", "dark"] as const).map((theme) => (
        <section key={theme} style={{ display: "grid", gap: "var(--sd-space-md)" }}>
          <h3 style={{ margin: 0, fontFamily: "var(--sd-font-heading)" }}>data-theme=&quot;{theme}&quot;</h3>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: "var(--sd-space-md)" }}>
            {APPEARANCES.flatMap((appearance) =>
              FORMS.map((form) => (
                <Panel
                  key={`${appearance}-${form}`}
                  theme={theme}
                  surface={appearance === "inverse" && theme === "light" ? "#0B0F14" : undefined}
                  label={`${form} · appearance="${appearance}"`}
                >
                  <Graphic form={form} appearance={appearance} />
                </Panel>
              ))
            )}
          </div>
        </section>
      ))}
    </div>
  ),
};

/** `appearance="brand"` segue i token `--sd-color-logo-*` di ogni tema (Zoro: mono bianco, il punto Verderame su verde scende sotto 3:1). */
export const TuttiITemi: Story = {
  name: "Brand su tutti i temi",
  render: () => (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: "var(--sd-space-md)" }}>
      {ALL_THEMES.map((theme) => (
        <Panel key={theme} theme={theme} label={`data-theme="${theme}"`}>
          <Logo size={64} />
          <LogoMark size={40} />
        </Panel>
      ))}
    </div>
  ),
};

/** Taglie: il monogramma passa da solo alle small 16/24/32 sotto 40 px. I lockup hanno minimi propri. */
export const Taglie: Story = {
  name: "Taglie e small automatiche",
  render: () => (
    <div style={{ display: "grid", gap: "var(--sd-space-lg)" }}>
      {(["light", "dark"] as const).map((theme) => (
        <div key={theme} style={{ display: "grid", gap: "var(--sd-space-md)" }}>
          <Panel theme={theme} label={`LogoMark: sm 16 · md 20 · lg 24 · xl 32 (small 16/16/24/32) · 40 · 64 · 96 (master) — ${theme}`}>
            {(["sm", "md", "lg", "xl", 40, 64, 96] as const).map((s) => (
              <LogoMark key={String(s)} size={s} />
            ))}
          </Panel>
          <Panel theme={theme} label={`LogoWordmark: ${LOGO_MIN_SIZE.wordmark} (minimo) · 32 · 48 · 64 — ${theme}`}>
            {[LOGO_MIN_SIZE.wordmark, 32, 48, 64].map((s) => (
              <LogoWordmark key={s} size={s} />
            ))}
          </Panel>
          <Panel theme={theme} label={`Logo: ${LOGO_MIN_SIZE.horizontal} (minimo) · 72 · 96; verticale ${LOGO_MIN_SIZE.vertical} (minimo) · 112 — ${theme}`}>
            {[LOGO_MIN_SIZE.horizontal, 72, 96].map((s) => (
              <Logo key={s} size={s} />
            ))}
            {[LOGO_MIN_SIZE.vertical, 112].map((s) => (
              <Logo key={`v${s}`} variant="vertical" size={s} />
            ))}
          </Panel>
        </div>
      ))}
    </div>
  ),
};

/** Accessibilita': nome «Soli» di default, `decorative` accanto al nome in testo, nome della destinazione sul link. */
export const Accessibilita: Story = {
  name: "Accessibilità",
  render: () => (
    <div style={{ display: "grid", gap: "var(--sd-space-md)", maxWidth: 640 }}>
      <Panel theme="light" label='role="img" aria-label="Soli" (default)'>
        <Logo size={64} />
      </Panel>
      <Panel theme="light" label="In un link: il nome descrive la destinazione, il logo e' decorativo">
        <a href="https://github.com/soli92/solids" aria-label="SoliDS su GitHub" style={{ display: "inline-flex", borderRadius: "var(--sd-radius-sm)" }}>
          <Logo size={56} decorative />
        </a>
      </Panel>
      <Panel theme="light" label="Accanto al nome in testo: decorative (aria-hidden)">
        <span style={{ display: "inline-flex", alignItems: "center", gap: "var(--sd-space-sm)", fontFamily: "var(--sd-font-heading)", fontSize: 20 }}>
          <LogoMark size="xl" decorative />
          SoliDS
        </span>
      </Panel>
    </div>
  ),
};

/* ── Don'ts ────────────────────────────────────────────────── */

function Dont({ children, why, theme = "light", surface }: { children: React.ReactNode; why: string; theme?: string; surface?: string }) {
  return (
    <Panel theme={theme} surface={surface} label={`✕ ${why}`}>
      <div aria-hidden style={{ display: "contents" }}>{children}</div>
    </Panel>
  );
}

/** Usi scorretti: ogni riquadro mostra cosa NON fare. Gli esempi sono decorativi (aria-hidden). */
export const Donts: Story = {
  name: "Don'ts",
  render: () => (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: "var(--sd-space-md)" }}>
      <Dont why="Non deformare: niente stretch, scala sempre in proporzione">
        <Logo size={64} style={{ width: 200, height: 48 }} preserveAspectRatio="none" />
      </Dont>
      <Dont why="Non ricolorare il punto né il corpo con altri colori">
        <span style={{ color: "#DC2626", display: "inline-flex" }}>
          <Logo size={64} appearance="neutral" />
        </span>
      </Dont>
      <Dont why="Non usare brand su fondo scuro (corpo invisibile): usa inverse" theme="light" surface="#0B0F14">
        <Logo size={64} appearance="brand" />
      </Dont>
      <Dont why="Non usare inverse su fondo chiaro: usa brand" theme="light" surface="#FFFFFF">
        <Logo size={64} appearance="inverse" />
      </Dont>
      <Dont why="Non mettere il marchio a colori sul Verderame o sui colori semantici: usa il mono misurato" surface="#0B8673">
        <Logo size={64} appearance="brand" />
      </Dont>
      <Dont why="Non ruotare né inclinare">
        <Logo size={64} style={{ transform: "rotate(-12deg)" }} />
      </Dont>
      <Dont why="Non aggiungere ombre, contorni o effetti">
        <Logo size={64} style={{ filter: "drop-shadow(4px 4px 0 #2563EB)" }} />
      </Dont>
      <Dont why="Non scendere sotto il minimo: lockup 50 px (qui 28 px); sotto, usa il monogramma">
        <Logo size={28} />
      </Dont>
      <Dont why="Non invadere l'area di rispetto (10 u per il lockup)">
        <div style={{ display: "flex", alignItems: "center", gap: 2 }}>
          <Logo size={64} />
          <span style={{ fontFamily: "var(--sd-font-heading)", fontSize: 22, fontWeight: 700 }}>Docs</span>
        </div>
      </Dont>
      <Dont why="Non ricomporre il lockup a mano (segno e wordmark con altri rapporti o posizioni)">
        <div style={{ display: "flex", alignItems: "flex-end", gap: 24 }}>
          <LogoMark size={32} />
          <LogoWordmark size={56} />
        </div>
      </Dont>
    </div>
  ),
};
