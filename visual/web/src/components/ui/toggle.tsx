"use client"

import * as React from "react"
import * as TogglePrimitive from "@radix-ui/react-toggle"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

/*
 * M3 toggle button. Off: surface-container (outline for `outline`). On:
 * primary (`default`), secondary-container (`tonal`) or inverse (`outline`),
 * and the shape turns from round to square. Same size scale as Button.
 */
const toggleVariants = cva(
  "inline-flex shrink-0 items-center justify-center whitespace-nowrap rounded-(--btn-r) state-layer focus-ring motion-m3 select-none disabled:pointer-events-none [&_svg]:pointer-events-none [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        default:
          "bg-surface-container text-on-surface-variant data-[state=on]:bg-primary data-[state=on]:text-primary-foreground state-disabled",
        tonal:
          "bg-surface-container text-on-surface-variant data-[state=on]:bg-secondary data-[state=on]:text-secondary-foreground state-disabled",
        outline:
          "border border-outline bg-transparent text-on-surface-variant data-[state=on]:border-transparent data-[state=on]:bg-inverse data-[state=on]:text-inverse-foreground state-disabled-content",
      },
      size: {
        xs: "touch-target h-8 min-w-8 gap-2 px-3 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-[18px]",
        sm: "touch-target h-8 min-w-8 gap-2 px-3 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-[18px]",
        default:
          "touch-target h-10 min-w-10 gap-2 px-4 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-5",
        lg: "h-14 min-w-14 gap-2 px-6 sd-type-title-medium [--btn-sq:var(--sd-corner-large)] [--btn-sqp:var(--sd-corner-medium)] [&_svg]:size-6",
        xl: "h-24 min-w-24 gap-3 px-12 sd-type-headline-small [--btn-sq:var(--sd-corner-extra-large)] [--btn-sqp:var(--sd-corner-large)] [&_svg]:size-8",
        icon: "touch-target size-10 p-0 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-5",
      },
      shape: {
        round:
          "[--btn-r:var(--sd-corner-full)] active:[--btn-r:var(--btn-sqp)] data-[state=on]:[--btn-r:var(--btn-sq)] data-[state=on]:active:[--btn-r:var(--btn-sqp)]",
        square:
          "[--btn-r:var(--btn-sq)] active:[--btn-r:var(--btn-sqp)]",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
      shape: "round",
    },
  }
)

const Toggle = React.forwardRef<
  React.ElementRef<typeof TogglePrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof TogglePrimitive.Root> &
    VariantProps<typeof toggleVariants>
>(({ className, variant, size, shape, ...props }, ref) => (
  <TogglePrimitive.Root
    ref={ref}
    data-slot="toggle"
    className={cn(toggleVariants({ variant, size, shape, className }))}
    {...props}
  />
))

Toggle.displayName = TogglePrimitive.Root.displayName

export { Toggle, toggleVariants }
