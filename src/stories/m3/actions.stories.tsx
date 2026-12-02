import * as React from "react";
import {
  Bold,
  ChevronDown,
  Italic,
  Link2,
  Pencil,
  Plus,
  Underline,
} from "lucide-react";
import type { Meta, StoryObj } from "@storybook/react";

import { Button } from "@/components/ui/button";
import { ButtonGroup } from "@/components/ui/button-group";
import { Toggle } from "@/components/ui/toggle";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Fab } from "@/components/ui/fab";
import {
  SplitButton,
  SplitButtonAction,
  SplitButtonTrigger,
} from "@/components/ui/split-button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Toolbar,
  ToolbarButton,
  ToolbarSeparator,
} from "@/components/ui/toolbar";

const meta = {
  title: "SoliDS/M3/Actions",
  parameters: { layout: "padded" },
} satisfies Meta;
export default meta;

type Story = StoryObj;

const variants = [
  "default",
  "secondary",
  "elevated",
  "outline",
  "ghost",
  "link",
  "destructive",
] as const;
const sizes = ["xs", "sm", "default", "lg", "xl", "2xl"] as const;

const Section = ({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) => (
  <section className="mb-10">
    <h3 className="sd-type-title-medium mb-3 text-foreground">{title}</h3>
    <div className="flex flex-wrap items-center gap-4">{children}</div>
  </section>
);

export const Buttons: Story = {
  render: () => (
    <div>
      {(["round", "square"] as const).map((shape) => (
        <Section key={shape} title={`Varianti x size, shape ${shape}`}>
          <div className="grid items-center gap-3" style={{ gridTemplateColumns: "repeat(7, max-content)" }}>
            {sizes.flatMap((size) =>
              variants.map((variant) => (
                <Button key={`${shape}-${size}-${variant}`} variant={variant} size={size} shape={shape}>
                  {variant}
                </Button>
              ))
            )}
          </div>
        </Section>
      ))}
      <Section title="Con icona">
        {sizes.map((size) => (
          <Button key={size} size={size}>
            <Plus /> Nuovo
          </Button>
        ))}
      </Section>
      <Section title="Solo icona (icon-xs, icon-sm, icon, icon-lg)">
        {(["icon-xs", "icon-sm", "icon", "icon-lg"] as const).map((size) => (
          <Button key={size} size={size} aria-label="Aggiungi">
            <Plus />
          </Button>
        ))}
        {(["icon-xs", "icon", "icon-lg"] as const).map((size) => (
          <Button key={size} size={size} variant="outline" shape="square" aria-label="Modifica">
            <Pencil />
          </Button>
        ))}
      </Section>
      <Section title="Disabled">
        {variants.map((variant) => (
          <Button key={variant} variant={variant} disabled>
            {variant}
          </Button>
        ))}
      </Section>
      <Section title="Pressed (aria-pressed) round diventa square">
        {/* M3 toggle button: off = surface-container, on = primary + square shape (not only the radius) */}
        <Button aria-pressed="true">Attivo</Button>
        <Button aria-pressed="false" variant="tonal" className="bg-surface-container text-on-surface-variant">
          Non attivo
        </Button>
      </Section>
    </div>
  ),
};

export const Toggles: Story = {
  render: () => (
    <div>
      <Section title="Toggle: default / tonal / outline, off e on">
        {(["default", "tonal", "outline"] as const).map((variant) => (
          <React.Fragment key={variant}>
            <Toggle variant={variant}>Off</Toggle>
            <Toggle variant={variant} defaultPressed>
              On
            </Toggle>
            <Toggle variant={variant} size="icon" aria-label="Grassetto">
              <Bold />
            </Toggle>
            <Toggle variant={variant} size="icon" defaultPressed aria-label="Corsivo">
              <Italic />
            </Toggle>
            <Toggle variant={variant} disabled>
              Disabled
            </Toggle>
          </React.Fragment>
        ))}
      </Section>
      <Section title="Toggle size">
        {(["xs", "sm", "default", "lg", "xl"] as const).map((size) => (
          <Toggle key={size} size={size} defaultPressed>
            {size}
          </Toggle>
        ))}
      </Section>
      <Section title="Toggle group (connected)">
        <ToggleGroup type="single" defaultValue="b" aria-label="Allineamento">
          <ToggleGroupItem value="a">Sinistra</ToggleGroupItem>
          <ToggleGroupItem value="b">Centro</ToggleGroupItem>
          <ToggleGroupItem value="c">Destra</ToggleGroupItem>
        </ToggleGroup>
        <ToggleGroup type="multiple" variant="outline" defaultValue={["b"]} aria-label="Stile">
          <ToggleGroupItem value="b" aria-label="Grassetto"><Bold /></ToggleGroupItem>
          <ToggleGroupItem value="i" aria-label="Corsivo"><Italic /></ToggleGroupItem>
          <ToggleGroupItem value="u" aria-label="Sottolineato"><Underline /></ToggleGroupItem>
        </ToggleGroup>
        <ToggleGroup type="single" variant="tonal" defaultValue="a" orientation="vertical" aria-label="Verticale">
          <ToggleGroupItem value="a">Uno</ToggleGroupItem>
          <ToggleGroupItem value="b">Due</ToggleGroupItem>
          <ToggleGroupItem value="c" disabled>Tre</ToggleGroupItem>
        </ToggleGroup>
      </Section>
    </div>
  ),
};

export const ConnectedButtonGroup: Story = {
  render: () => (
    <div>
      <Section title="Button group (connected)">
        {(["default", "secondary", "outline"] as const).map((variant) => (
          <ButtonGroup key={variant}>
            <Button variant={variant}>Giorno</Button>
            <Button variant={variant} aria-pressed="true">Settimana</Button>
            <Button variant={variant}>Mese</Button>
          </ButtonGroup>
        ))}
        <ButtonGroup orientation="vertical">
          <Button variant="secondary">Su</Button>
          <Button variant="secondary">Giu</Button>
        </ButtonGroup>
        <ButtonGroup>
          <Button variant="outline" disabled>Disabled</Button>
          <Button variant="outline" disabled>Disabled</Button>
        </ButtonGroup>
      </Section>
    </div>
  ),
};

export const Fabs: Story = {
  render: () => (
    <div>
      <Section title="Size sm / default / lg">
        <Fab size="sm" aria-label="Aggiungi"><Plus /></Fab>
        <Fab aria-label="Aggiungi"><Plus /></Fab>
        <Fab size="lg" aria-label="Aggiungi"><Plus /></Fab>
      </Section>
      <Section title="Colori">
        {(
          [
            "primary-container",
            "secondary-container",
            "tertiary-container",
            "primary",
            "secondary",
            "tertiary",
          ] as const
        ).map((color) => (
          <Fab key={color} color={color} aria-label={color}><Pencil /></Fab>
        ))}
      </Section>
      <Section title="Extended">
        <Fab extended label="Scrivi"><Pencil /></Fab>
        <Fab extended label="Scrivi" color="tertiary-container"><Pencil /></Fab>
        <Fab extended label="Scrivi" color="primary"><Pencil /></Fab>
        <Fab extended label="Scrivi" size="sm"><Pencil /></Fab>
        <Fab extended label="Scrivi" size="lg"><Pencil /></Fab>
      </Section>
      <Section title="Disabled">
        <Fab disabled aria-label="Aggiungi"><Plus /></Fab>
        <Fab disabled extended label="Scrivi"><Pencil /></Fab>
      </Section>
    </div>
  ),
};

export const SplitButtons: Story = {
  render: () => (
    <div>
      <Section title="Varianti">
        {(["filled", "tonal", "outlined", "elevated"] as const).map((variant) => (
          <DropdownMenu key={variant}>
            <SplitButton variant={variant} aria-label={`Salva ${variant}`}>
              <SplitButtonAction>Salva</SplitButtonAction>
              <DropdownMenuTrigger asChild>
                <SplitButtonTrigger aria-label="Altre opzioni di salvataggio">
                  <ChevronDown />
                </SplitButtonTrigger>
              </DropdownMenuTrigger>
            </SplitButton>
            <DropdownMenuContent align="end">
              <DropdownMenuItem>Salva come bozza</DropdownMenuItem>
              <DropdownMenuItem>Salva e chiudi</DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        ))}
      </Section>
      <Section title="Size">
        {(["xs", "sm", "default", "lg"] as const).map((size) => (
          <SplitButton key={size} size={size}>
            <SplitButtonAction>{size}</SplitButtonAction>
            <SplitButtonTrigger aria-label="Opzioni" />
          </SplitButton>
        ))}
      </Section>
      <Section title="Disabled">
        <SplitButton>
          <SplitButtonAction disabled>Salva</SplitButtonAction>
          <SplitButtonTrigger disabled aria-label="Opzioni" />
        </SplitButton>
      </Section>
    </div>
  ),
};

export const Toolbars: Story = {
  render: () => (
    <div>
      <Section title="Floating standard / vibrant">
        <Toolbar aria-label="Formattazione testo">
          <ToolbarButton aria-label="Grassetto" aria-pressed="true"><Bold /></ToolbarButton>
          <ToolbarButton aria-label="Corsivo" aria-pressed="false"><Italic /></ToolbarButton>
          <ToolbarSeparator />
          <ToolbarButton aria-label="Link"><Link2 /></ToolbarButton>
          <ToolbarButton aria-label="Modifica" disabled><Pencil /></ToolbarButton>
        </Toolbar>
        <Toolbar variant="vibrant" aria-label="Azioni rapide">
          <ToolbarButton aria-label="Grassetto" aria-pressed="true"><Bold /></ToolbarButton>
          <ToolbarButton aria-label="Corsivo"><Italic /></ToolbarButton>
          <ToolbarSeparator />
          <ToolbarButton aria-label="Link"><Link2 /></ToolbarButton>
        </Toolbar>
      </Section>
      <Section title="Docked">
        <div className="w-full">
          <Toolbar floating={false} aria-label="Barra docked">
            <ToolbarButton aria-label="Grassetto"><Bold /></ToolbarButton>
            <ToolbarButton aria-label="Corsivo"><Italic /></ToolbarButton>
            <ToolbarButton aria-label="Sottolineato"><Underline /></ToolbarButton>
          </Toolbar>
        </div>
      </Section>
    </div>
  ),
};
