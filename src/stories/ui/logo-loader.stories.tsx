import * as React from "react";
import { LogoLoader } from "@/components/ui/logo-loader";
import logoMarkSvg from "../../../docs/brand-assets/soli-logo/logo-mark.svg";
import logoSvg from "../../../docs/brand-assets/soli-logo/logo.svg";
import logoMarkPng from "../../../docs/brand-assets/soli-logo/png/logo-mark.png";
import logoMarkInverseSvg from "../../../docs/brand-assets/soli-logo/logo-mark-inverse.svg";
import logoInverseSvg from "../../../docs/brand-assets/soli-logo/logo-inverse.svg";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Logo Loader",
  component: LogoLoader,
  parameters: { layout: "centered" },
  argTypes: {
    src: {
      description: "Immagine fissa: non segue il tema. Sui temi scuri usare i file -inverse.",
      control: "select",
      options: ["__default__", "logo-mark-svg", "logo-mark-png", "logo-svg", "logo-mark-inverse-svg", "logo-inverse-svg"],
      mapping: {
        __default__: undefined,
        "logo-mark-svg": logoMarkSvg,
        "logo-mark-png": logoMarkPng,
        "logo-svg": logoSvg,
        "logo-mark-inverse-svg": logoMarkInverseSvg,
        "logo-inverse-svg": logoInverseSvg
      }
    },
    size: { control: { type: "range", min: 16, max: 220, step: 4 } },
    animation: { control: "inline-radio", options: ["spin", "pulse", "none"] },
    durationMs: { control: { type: "range", min: 400, max: 4000, step: 100 } },
    appearance: { control: "inline-radio", options: ["brand", "neutral", "inverse"] },
    alt: { control: "text" }
  },
} satisfies Meta<typeof LogoLoader>;

export default meta;

type Story = StoryObj<typeof LogoLoader>;

export const Playground: Story = {
  args: {
    src: undefined,
    size: 96,
    animation: "pulse" as const,
    durationMs: 1400,
    appearance: "brand" as const,
    alt: "Caricamento"
  },
  render: (args) => <LogoLoader {...args} />,
};
