import * as React from "react"
import type { Meta, StoryObj } from "@storybook/react"

import { CircularProgress, Progress } from "@/components/ui/progress"
import { LoadingIndicator } from "@/components/ui/loading-indicator"
import { Spinner } from "@/components/ui/spinner"

const meta = {
  title: "SoliDS/M3/Progress",
  component: Progress,
  parameters: { layout: "padded" },
} satisfies Meta<typeof Progress>

export default meta

type Story = StoryObj<typeof meta>

function Cell({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-2">
      <span className="sd-type-label-medium text-muted-foreground">{label}</span>
      {children}
    </div>
  )
}

const VALUES = [0, 30, 60, 100]

export const LinearFlat: Story = {
  render: () => (
    <div className="grid max-w-xl gap-6">
      {VALUES.map((v) => (
        <Cell key={v} label={`flat ${v}%`}>
          <Progress value={v} aria-label={`Avanzamento ${v}%`} />
        </Cell>
      ))}
      <Cell label="flat indeterminato">
        <Progress aria-label="Caricamento" />
      </Cell>
    </div>
  ),
}

export const LinearWavy: Story = {
  render: () => (
    <div className="grid max-w-xl gap-6">
      {VALUES.map((v) => (
        <Cell key={v} label={`wavy ${v}%`}>
          <Progress variant="wavy" value={v} aria-label={`Avanzamento ${v}%`} />
        </Cell>
      ))}
      <Cell label="wavy indeterminato">
        <Progress variant="wavy" aria-label="Caricamento" />
      </Cell>
    </div>
  ),
}

export const Thickness: Story = {
  render: () => (
    <div className="grid max-w-xl gap-6">
      {([4, 8] as const).map((t) => (
        <React.Fragment key={t}>
          <Cell label={`flat, ${t}px`}>
            <Progress thickness={t} value={60} aria-label="Avanzamento" />
          </Cell>
          <Cell label={`wavy, ${t}px`}>
            <Progress thickness={t} variant="wavy" value={60} aria-label="Avanzamento" />
          </Cell>
        </React.Fragment>
      ))}
    </div>
  ),
}

export const Circular: Story = {
  render: () => (
    <div className="grid gap-6">
      {(["flat", "wavy"] as const).map((variant) => (
        <div key={variant} className="flex flex-wrap items-center gap-6">
          {VALUES.map((v) => (
            <Cell key={v} label={`${variant} ${v}%`}>
              <CircularProgress variant={variant} value={v} aria-label={`Avanzamento ${v}%`} />
            </Cell>
          ))}
          <Cell label={`${variant} indeterminato`}>
            <CircularProgress variant={variant} />
          </Cell>
          <Cell label="size 40">
            <CircularProgress variant={variant} size={40} value={60} />
          </Cell>
        </div>
      ))}
    </div>
  ),
}

export const LoadingIndicators: Story = {
  render: () => (
    <div className="flex flex-wrap items-end gap-8">
      <Cell label="contained, 48">
        <LoadingIndicator />
      </Cell>
      <Cell label="uncontained, 48">
        <LoadingIndicator variant="uncontained" />
      </Cell>
      <Cell label="contained, 96">
        <LoadingIndicator size={96} />
      </Cell>
      <Cell label="uncontained, 96">
        <LoadingIndicator variant="uncontained" size={96} />
      </Cell>
      <Cell label="contained, 32">
        <LoadingIndicator size={32} />
      </Cell>
    </div>
  ),
}

export const Spinners: Story = {
  render: () => (
    <div className="flex flex-wrap items-center gap-8">
      <Cell label="circular, size-4 (default)">
        <Spinner className="text-primary" />
      </Cell>
      <Cell label="circular, size-8">
        <Spinner className="size-8 text-primary" />
      </Cell>
      <Cell label="circular, currentColor su primary">
        <span className="bg-primary text-primary-foreground rounded-corner-full inline-flex p-3">
          <Spinner className="size-5" />
        </span>
      </Cell>
      <Cell label="expressive">
        <Spinner variant="expressive" />
      </Cell>
    </div>
  ),
}
