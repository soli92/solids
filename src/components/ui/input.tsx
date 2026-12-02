import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

/**
 * Material 3 text field container. Shared by Input, Textarea and the Select
 * trigger so that all three read as the same family.
 *
 * - `outlined` (default): 1px `outline` border; hover goes to on-surface; focus
 *   and error thicken it to 2px by adding an inset 1px shadow, so the box never
 *   shifts.
 * - `filled`: surface-container-highest fill, only the bottom edge is drawn
 *   (1px, 2px on focus/error) and only the top corners are rounded.
 * - `size`: `default` is 56 high (the M3 text field), `sm` is 40 (dense, for
 *   toolbars and table cells).
 */
const inputVariants = cva(
  [
    "flex w-full min-w-0 text-on-surface caret-primary motion-m3 focus-ring",
    "placeholder:text-on-surface-variant",
    // Native file picker button as an M3 tonal button (review iter2 N-13).
    "file:mr-3 file:h-8 file:cursor-pointer file:rounded-corner-full file:border-0 file:bg-secondary file:px-3 file:text-(length:--sd-typescale-label-large-size) file:font-medium file:text-secondary-foreground",
    "disabled:cursor-not-allowed state-disabled-content disabled:placeholder:text-on-surface/38",
    "aria-invalid:caret-destructive",
  ],
  {
    variants: {
      variant: {
        outlined: [
          "rounded-corner-xs border border-outline bg-transparent",
          "hover:border-on-surface",
          "focus-visible:border-primary focus-visible:shadow-[inset_0_0_0_1px_var(--primary)]",
          "data-[state=open]:border-primary data-[state=open]:shadow-[inset_0_0_0_1px_var(--primary)]",
          "aria-invalid:border-destructive aria-invalid:shadow-[inset_0_0_0_1px_var(--destructive)]",
          "aria-invalid:hover:border-destructive aria-invalid:focus-visible:border-destructive",
        ],
        filled: [
          "rounded-t-corner-xs rounded-b-none border-0 border-b border-outline bg-surface-container-highest",
          "hover:border-on-surface",
          "focus-visible:border-primary focus-visible:shadow-[0_1px_0_0_var(--primary)]",
          "data-[state=open]:border-primary data-[state=open]:shadow-[0_1px_0_0_var(--primary)]",
          "aria-invalid:border-destructive aria-invalid:shadow-[0_1px_0_0_var(--destructive)]",
          "aria-invalid:hover:border-destructive aria-invalid:focus-visible:border-destructive",
          "disabled:bg-on-surface/4!",
        ],
      },
      size: {
        default: "h-14 px-4 py-2 sd-type-body-large",
        sm: "h-10 px-3 py-1 sd-type-body-medium",
      },
    },
    defaultVariants: {
      variant: "outlined",
      size: "default",
    },
  }
)

type InputProps = Omit<React.ComponentProps<"input">, "size"> &
  VariantProps<typeof inputVariants>

const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, type, variant, size, ...props }, ref) => {
    return (
      <input
        type={type}
        data-slot="input"
        className={cn(inputVariants({ variant, size }), className)}
        ref={ref}
        {...props}
      />
    )
  }
)
Input.displayName = "Input"

export { Input, inputVariants }
export type { InputProps }
