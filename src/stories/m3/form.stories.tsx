import * as React from "react"
import { Search, AtSign } from "lucide-react"
import type { Meta, StoryObj } from "@storybook/react"

import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Checkbox } from "@/components/ui/checkbox"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Switch } from "@/components/ui/switch"
import { Slider } from "@/components/ui/slider"
import {
  InputOTP,
  InputOTPGroup,
  InputOTPSeparator,
  InputOTPSlot,
} from "@/components/ui/input-otp"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
  InputGroupText,
} from "@/components/ui/input-group"
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSet,
} from "@/components/ui/field"
import { Label } from "@/components/ui/label"

const meta = {
  title: "SoliDS/M3/Form",
  parameters: { layout: "padded" },
} satisfies Meta

export default meta
type Story = StoryObj<typeof meta>

function Section({
  title,
  note,
  children,
}: {
  title: string
  note?: string
  children: React.ReactNode
}) {
  return (
    <section className="mb-10">
      <h3 className="sd-type-title-large mb-1 text-on-surface">{title}</h3>
      {note ? (
        <p className="sd-type-body-medium mb-4 text-on-surface-variant">{note}</p>
      ) : null}
      <div className="rounded-corner-lg bg-card p-6">{children}</div>
    </section>
  )
}

function Cell({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-2">
      <span className="sd-type-label-medium text-on-surface-variant">{label}</span>
      {children}
    </div>
  )
}

const grid = "grid gap-6 sm:grid-cols-2 lg:grid-cols-4"

export const TextFields: Story = {
  render: () => (
    <>
      <Section
        title="Text field"
        note="Outlined e filled, size default (56) e sm (40). L'hover si vede passando il mouse; il focus si vede con Tab (bordo 2px primary + anello)."
      >
        {(["outlined", "filled"] as const).map((variant) => (
          <div key={variant} className="mb-8 last:mb-0">
            <h4 className="sd-type-title-small mb-3 text-on-surface">{variant}</h4>
            <div className={grid}>
              <Cell label="Enabled">
                <Input variant={variant} placeholder="Nome" aria-label={`${variant} enabled`} />
              </Cell>
              <Cell label="Con valore">
                <Input variant={variant} defaultValue="Lucia Bianchi" aria-label={`${variant} valore`} />
              </Cell>
              <Cell label="Focus (autoFocus non usato: premi Tab)">
                <Input variant={variant} placeholder="Premi Tab qui" aria-label={`${variant} focus`} />
              </Cell>
              <Cell label="Error (aria-invalid)">
                <Input variant={variant} defaultValue="x@" aria-invalid="true" aria-label={`${variant} error`} />
              </Cell>
              <Cell label="Disabled">
                <Input variant={variant} defaultValue="Bloccato" disabled aria-label={`${variant} disabled`} />
              </Cell>
              <Cell label="size sm (40)">
                <Input variant={variant} size="sm" placeholder="Cerca" aria-label={`${variant} sm`} />
              </Cell>
              <Cell label="File">
                <Input variant={variant} type="file" aria-label={`${variant} file`} />
              </Cell>
            </div>
          </div>
        ))}
      </Section>

      <Section title="Textarea">
        <div className={grid}>
          {(["outlined", "filled"] as const).map((variant) => (
            <React.Fragment key={variant}>
              <Cell label={`${variant} enabled`}>
                <Textarea variant={variant} placeholder="Messaggio" aria-label={`${variant} textarea`} />
              </Cell>
              <Cell label={`${variant} error`}>
                <Textarea variant={variant} defaultValue="Troppo corto" aria-invalid="true" aria-label={`${variant} textarea error`} />
              </Cell>
              <Cell label={`${variant} disabled`}>
                <Textarea variant={variant} defaultValue="Bloccato" disabled aria-label={`${variant} textarea disabled`} />
              </Cell>
            </React.Fragment>
          ))}
        </div>
      </Section>

      <Section title="Select (trigger)">
        <div className={grid}>
          {(["outlined", "filled"] as const).map((variant) => (
            <React.Fragment key={variant}>
              <Cell label={`${variant} placeholder`}>
                <Select>
                  <SelectTrigger variant={variant} aria-label={`${variant} select`}>
                    <SelectValue placeholder="Scegli un frutto" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="mela">Mela</SelectItem>
                    <SelectItem value="pera">Pera</SelectItem>
                    <SelectItem value="uva">Uva</SelectItem>
                  </SelectContent>
                </Select>
              </Cell>
              <Cell label={`${variant} sm, valore`}>
                <Select defaultValue="pera">
                  <SelectTrigger variant={variant} size="sm" aria-label={`${variant} select sm`}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="mela">Mela</SelectItem>
                    <SelectItem value="pera">Pera</SelectItem>
                  </SelectContent>
                </Select>
              </Cell>
              <Cell label={`${variant} error`}>
                <Select>
                  <SelectTrigger variant={variant} aria-invalid="true" aria-label={`${variant} select error`}>
                    <SelectValue placeholder="Obbligatorio" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="mela">Mela</SelectItem>
                  </SelectContent>
                </Select>
              </Cell>
              <Cell label={`${variant} disabled`}>
                <Select disabled>
                  <SelectTrigger variant={variant} aria-label={`${variant} select disabled`}>
                    <SelectValue placeholder="Bloccato" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="mela">Mela</SelectItem>
                  </SelectContent>
                </Select>
              </Cell>
            </React.Fragment>
          ))}
        </div>
      </Section>
    </>
  ),
}

export const Controls: Story = {
  render: function R() {
    const [volume, setVolume] = React.useState([40])
    return (
      <>
        <Section title="Checkbox" note="Box 18, area 48, state layer circolare 40. Hover e focus: passa il mouse / Tab.">
          <div className="flex flex-wrap gap-8">
            {[
              ["Off", {}],
              ["On", { defaultChecked: true }],
              ["Indeterminate", { checked: "indeterminate" as const }],
              ["Error off", { "aria-invalid": true }],
              ["Error on", { "aria-invalid": true, defaultChecked: true }],
              ["Disabled off", { disabled: true }],
              ["Disabled on", { disabled: true, defaultChecked: true }],
            ].map(([label, p]) => (
              <div key={label as string} className="flex items-center gap-1">
                <Checkbox id={`cb-${label}`} {...(p as object)} />
                <Label htmlFor={`cb-${label}`} className="text-on-surface">
                  {label as string}
                </Label>
              </div>
            ))}
          </div>
        </Section>

        <Section title="Radio group">
          <div className="flex flex-wrap gap-12">
            <RadioGroup defaultValue="b" aria-label="Radio normale">
              {["a", "b"].map((v) => (
                <div key={v} className="flex items-center gap-1">
                  <RadioGroupItem value={v} id={`r1-${v}`} />
                  <Label htmlFor={`r1-${v}`} className="text-on-surface">Opzione {v.toUpperCase()}</Label>
                </div>
              ))}
            </RadioGroup>
            <RadioGroup defaultValue="b" aria-label="Radio errore">
              {["a", "b"].map((v) => (
                <div key={v} className="flex items-center gap-1">
                  <RadioGroupItem value={v} id={`r2-${v}`} aria-invalid="true" />
                  <Label htmlFor={`r2-${v}`} className="text-on-surface">Errore {v.toUpperCase()}</Label>
                </div>
              ))}
            </RadioGroup>
            <RadioGroup defaultValue="b" disabled aria-label="Radio disabilitato">
              {["a", "b"].map((v) => (
                <div key={v} className="flex items-center gap-1">
                  <RadioGroupItem value={v} id={`r3-${v}`} />
                  <Label htmlFor={`r3-${v}`} className="text-on-surface">Disabilitato {v.toUpperCase()}</Label>
                </div>
              ))}
            </RadioGroup>
          </div>
        </Section>

        <Section title="Switch" note="Handle 16 (off), 24 (on), piu grande su hover, 28 su pressed; molla spatial fast.">
          <div className="flex flex-wrap gap-8">
            {[
              ["Off", {}],
              ["On", { defaultChecked: true }],
              ["On con icona", { defaultChecked: true, icons: true }],
              ["Disabled off", { disabled: true }],
              ["Disabled on", { disabled: true, defaultChecked: true, icons: true }],
            ].map(([label, p]) => (
              <div key={label as string} className="flex items-center gap-3">
                <Switch id={`sw-${label}`} {...(p as object)} />
                <Label htmlFor={`sw-${label}`} className="text-on-surface">{label as string}</Label>
              </div>
            ))}
          </div>
        </Section>

        <Section title="Slider" note="Track 16, handle 4x44 (2 su pressed), gap tra parte attiva e handle. Il value indicator compare su hover, focus e drag.">
          <div className="grid max-w-xl gap-6">
            <Cell label={`Volume: ${volume[0]}`}>
              <Slider value={volume} onValueChange={setVolume} max={100} aria-label="Volume" showValue />
            </Cell>
            <Cell label="Intervallo">
              <Slider defaultValue={[20, 70]} max={100} aria-label="Intervallo" />
            </Cell>
            <Cell label="Disabled">
              <Slider defaultValue={[60]} max={100} disabled aria-label="Slider disabilitato" />
            </Cell>
          </div>
        </Section>
      </>
    )
  },
}

export const Composites: Story = {
  render: () => (
    <>
      <Section title="Input OTP" note="Slot 56, bordo outline, slot attivo bordo 2px primary.">
        <div className="grid gap-6">
          <Cell label="Enabled">
            <InputOTP maxLength={6} aria-label="Codice">
              <InputOTPGroup>
                <InputOTPSlot index={0} />
                <InputOTPSlot index={1} />
                <InputOTPSlot index={2} />
              </InputOTPGroup>
              <InputOTPSeparator />
              <InputOTPGroup>
                <InputOTPSlot index={3} />
                <InputOTPSlot index={4} />
                <InputOTPSlot index={5} />
              </InputOTPGroup>
            </InputOTP>
          </Cell>
          <Cell label="Con valore e errore">
            <InputOTP maxLength={4} defaultValue="12" aria-invalid="true" aria-label="Codice errato">
              <InputOTPGroup>
                <InputOTPSlot index={0} />
                <InputOTPSlot index={1} />
                <InputOTPSlot index={2} />
                <InputOTPSlot index={3} />
              </InputOTPGroup>
            </InputOTP>
          </Cell>
          <Cell label="Disabled">
            <InputOTP maxLength={4} defaultValue="12" disabled aria-label="Codice disabilitato">
              <InputOTPGroup>
                <InputOTPSlot index={0} />
                <InputOTPSlot index={1} />
                <InputOTPSlot index={2} />
                <InputOTPSlot index={3} />
              </InputOTPGroup>
            </InputOTP>
          </Cell>
        </div>
      </Section>

      <Section title="Input group">
        <div className={grid}>
          <Cell label="outlined, default">
            <InputGroup>
              <InputGroupAddon><Search /></InputGroupAddon>
              <InputGroupInput placeholder="Cerca" aria-label="Cerca" />
            </InputGroup>
          </Cell>
          <Cell label="filled, default">
            <InputGroup variant="filled">
              <InputGroupAddon><AtSign /></InputGroupAddon>
              <InputGroupInput placeholder="utente" aria-label="Utente" />
              <InputGroupAddon align="inline-end"><InputGroupText>@esempio.it</InputGroupText></InputGroupAddon>
            </InputGroup>
          </Cell>
          <Cell label="outlined, sm (40)">
            <InputGroup size="sm">
              <InputGroupAddon><Search /></InputGroupAddon>
              <InputGroupInput placeholder="Filtra" aria-label="Filtra" />
              <InputGroupAddon align="inline-end"><InputGroupButton size="xs">Vai</InputGroupButton></InputGroupAddon>
            </InputGroup>
          </Cell>
          <Cell label="error">
            <InputGroup>
              <InputGroupAddon><AtSign /></InputGroupAddon>
              <InputGroupInput defaultValue="x@" aria-invalid="true" aria-label="Email errata" />
            </InputGroup>
          </Cell>
          <Cell label="disabled">
            <InputGroup>
              <InputGroupAddon><Search /></InputGroupAddon>
              <InputGroupInput defaultValue="Bloccato" disabled aria-label="Disabilitato" />
            </InputGroup>
          </Cell>
        </div>
      </Section>

      <Section title="Field" note="Label on-surface-variant, descrizione body-small, errore con icona e testo.">
        <FieldSet className="max-w-md">
          <FieldLegend>Profilo</FieldLegend>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="fl-name">Nome</FieldLabel>
              <Input id="fl-name" defaultValue="Lucia" />
              <FieldDescription>Come appari agli altri.</FieldDescription>
            </Field>
            <Field data-invalid="true">
              <FieldLabel htmlFor="fl-mail">Email</FieldLabel>
              <Input id="fl-mail" defaultValue="x@" aria-invalid="true" aria-describedby="fl-mail-err" />
              <FieldError id="fl-mail-err">Manca il dominio dopo la chiocciola.</FieldError>
            </Field>
            <Field orientation="horizontal">
              <Checkbox id="fl-news" />
              <FieldLabel htmlFor="fl-news">Ricevi la newsletter</FieldLabel>
            </Field>
            <Field data-disabled="true">
              <FieldLabel htmlFor="fl-dis">Disabilitato</FieldLabel>
              <Input id="fl-dis" disabled defaultValue="Bloccato" />
            </Field>
          </FieldGroup>
        </FieldSet>
      </Section>
    </>
  ),
}
