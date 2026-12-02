"use client"

import * as React from "react"
import { ChevronDown } from "lucide-react"

import { cn } from "@/lib/utils"
import { Button, type ButtonProps } from "@/components/ui/button"

type SplitVariant = "filled" | "tonal" | "outlined" | "elevated"
type SplitSize = "xs" | "sm" | "default" | "lg" | "xl"

const variantMap: Record<SplitVariant, NonNullable<ButtonProps["variant"]>> = {
  filled: "default",
  tonal: "secondary",
  outlined: "outline",
  elevated: "elevated",
}

const triggerWidth: Record<SplitSize, string> = {
  xs: "w-8",
  sm: "w-8",
  default: "w-12",
  lg: "w-14",
  xl: "w-24",
}

const SplitButtonContext = React.createContext<{
  variant: SplitVariant
  size: SplitSize
}>({ variant: "filled", size: "default" })

interface SplitButtonProps extends React.ComponentProps<"div"> {
  variant?: SplitVariant
  size?: SplitSize
}

/**
 * M3 split button: a leading action and a trailing menu trigger, 2px apart.
 * Compose with DropdownMenu: `<DropdownMenuTrigger asChild><SplitButtonTrigger />`.
 */
function SplitButton({
  className,
  variant = "filled",
  size = "default",
  ...props
}: SplitButtonProps) {
  return (
    <SplitButtonContext.Provider value={{ variant, size }}>
      <div
        role="group"
        data-slot="split-button"
        className={cn(
          "inline-flex w-fit items-stretch gap-0.5",
          "[&>[data-slot=split-button-action]]:rounded-l-corner-full [&>[data-slot=split-button-action]]:rounded-r-corner-xs",
          "[&>[data-slot=split-button-trigger]]:rounded-l-corner-xs [&>[data-slot=split-button-trigger]]:rounded-r-corner-full",
          "[&>[data-slot=split-button-trigger][aria-expanded=true]]:rounded-corner-full",
          className
        )}
        {...props}
      />
    </SplitButtonContext.Provider>
  )
}

const SplitButtonAction = React.forwardRef<
  HTMLButtonElement,
  Omit<ButtonProps, "variant" | "size" | "shape">
>(({ className, ...props }, ref) => {
  const { variant, size } = React.useContext(SplitButtonContext)
  return (
    <Button
      ref={ref}
      data-slot="split-button-action"
      variant={variantMap[variant]}
      size={size}
      className={className}
      {...props}
    />
  )
})
SplitButtonAction.displayName = "SplitButtonAction"

/**
 * Trailing trigger. Needs an accessible name (`aria-label`); the chevron
 * rotates 180deg while `aria-expanded` is true.
 */
const SplitButtonTrigger = React.forwardRef<
  HTMLButtonElement,
  Omit<ButtonProps, "variant" | "size" | "shape">
>(({ className, children, ...props }, ref) => {
  const { variant, size } = React.useContext(SplitButtonContext)
  return (
    <Button
      ref={ref}
      data-slot="split-button-trigger"
      variant={variantMap[variant]}
      size={size}
      aria-haspopup="menu"
      aria-expanded={false}
      className={cn(
        "px-0 [&>svg]:motion-m3 [&[aria-expanded=true]>svg]:rotate-180",
        triggerWidth[size],
        className
      )}
      {...props}
    >
      {children ?? <ChevronDown aria-hidden="true" />}
    </Button>
  )
})
SplitButtonTrigger.displayName = "SplitButtonTrigger"

export { SplitButton, SplitButtonAction, SplitButtonTrigger }
export type { SplitButtonProps }
