import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

/*
 * M3 floating action button. Container sizes 40 / 56 / 96, extended variant
 * with a label (height 56). Elevation 3 at rest; pressed drops to elevation 1
 * and the corner shrinks one step.
 */
const fabVariants = cva(
  "inline-flex shrink-0 items-center justify-center whitespace-nowrap rounded-(--fab-r) shadow-md active:shadow-sm state-layer focus-ring motion-m3 select-none disabled:pointer-events-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [--fab-r:var(--fab-corner)] active:[--fab-r:var(--fab-corner-pressed)]",
  {
    variants: {
      color: {
        "primary-container":
          "bg-primary-container text-primary-container-foreground state-disabled",
        "secondary-container":
          "bg-secondary text-secondary-foreground state-disabled",
        "tertiary-container":
          "bg-tertiary-container text-tertiary-container-foreground state-disabled",
        primary: "bg-primary text-primary-foreground state-disabled",
        secondary:
          "bg-secondary-solid text-secondary-solid-foreground state-disabled",
        tertiary: "bg-tertiary text-tertiary-foreground state-disabled",
      },
      size: {
        sm: "touch-target size-10 [--fab-corner:var(--sd-corner-medium)] [--fab-corner-pressed:var(--sd-corner-small)] [&_svg]:size-6",
        default:
          "size-14 [--fab-corner:var(--sd-corner-large)] [--fab-corner-pressed:var(--sd-corner-medium)] [&_svg]:size-6",
        lg: "size-24 [--fab-corner:var(--sd-corner-extra-large)] [--fab-corner-pressed:var(--sd-corner-large)] [&_svg]:size-9",
      },
      extended: {
        true: "w-auto gap-3 px-4 sd-type-label-large",
        false: "",
      },
    },
    compoundVariants: [
      { extended: true, size: "sm", class: "h-10 px-3 gap-2" },
      { extended: true, size: "default", class: "h-14" },
      { extended: true, size: "lg", class: "h-24 px-8 gap-4 sd-type-headline-small" },
    ],
    defaultVariants: {
      color: "primary-container",
      size: "default",
      extended: false,
    },
  }
)

export interface FabProps
  extends Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "color">,
    Omit<VariantProps<typeof fabVariants>, "extended"> {
  asChild?: boolean
  /** Extended FAB: shows a label next to the icon. Implied by `label`. */
  extended?: boolean
  /** Text label of an extended FAB. */
  label?: React.ReactNode
}

/**
 * Icon-only FABs have no visible text: pass `aria-label` (or
 * `aria-labelledby`) so the control has an accessible name.
 */
const Fab = React.forwardRef<HTMLButtonElement, FabProps>(
  (
    {
      className,
      color,
      size,
      extended,
      label,
      asChild = false,
      children,
      type,
      ...props
    },
    ref
  ) => {
    const Comp = asChild ? Slot : "button"
    const isExtended = extended ?? label !== undefined
    return (
      <Comp
        ref={ref}
        data-slot="fab"
        type={asChild ? undefined : (type ?? "button")}
        className={cn(fabVariants({ color, size, extended: isExtended }), className)}
        {...props}
      >
        {asChild ? (
          children
        ) : (
          <>
            {children}
            {label !== undefined && <span>{label}</span>}
          </>
        )}
      </Comp>
    )
  }
)
Fab.displayName = "Fab"

export { Fab, fabVariants }
