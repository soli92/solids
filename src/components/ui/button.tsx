import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

/*
 * Material 3 Expressive buttons. Variant and size names are the shadcn ones;
 * the values are M3: filled / tonal / outlined / text / elevated, five heights
 * (32, 40, 56, 96, 136) and a shape that morphs. The corner radius lives in
 * `--btn-r`: round = full, square = the per-size corner (`--btn-sq`), pressed =
 * one step lower (`--btn-sqp`). Toggled buttons (aria-pressed / data-state=on)
 * turn from round to square.
 */
const buttonVariants = cva(
  "inline-flex shrink-0 items-center justify-center whitespace-nowrap rounded-(--btn-r) state-layer focus-ring motion-m3 select-none disabled:pointer-events-none [&_svg]:pointer-events-none [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground state-disabled",
        destructive:
          "bg-destructive text-destructive-foreground state-disabled",
        outline:
          "border border-outline bg-transparent text-primary state-disabled-content",
        secondary: "bg-secondary text-secondary-foreground state-disabled",
        tonal: "bg-secondary text-secondary-foreground state-disabled",
        elevated:
          "bg-card text-primary shadow-sm state-disabled",
        ghost: "bg-transparent text-primary state-disabled-content",
        link: "text-primary underline-offset-4 hover:underline state-disabled-content",
      },
      size: {
        xs: "touch-target h-8 gap-2 px-3 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-[18px]",
        sm: "touch-target h-8 gap-2 px-3 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-[18px]",
        default:
          "touch-target h-10 gap-2 px-4 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-5",
        lg: "h-14 gap-2 px-6 sd-type-title-medium [--btn-sq:var(--sd-corner-large)] [--btn-sqp:var(--sd-corner-medium)] [&_svg]:size-6",
        xl: "h-24 gap-3 px-12 sd-type-headline-small [--btn-sq:var(--sd-corner-extra-large)] [--btn-sqp:var(--sd-corner-large)] [&_svg]:size-8",
        "2xl":
          "h-[136px] gap-4 px-16 sd-type-headline-large [--btn-sq:var(--sd-corner-extra-large)] [--btn-sqp:var(--sd-corner-large)] [&_svg]:size-10",
        icon: "touch-target size-10 p-0 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-5",
        "icon-xs":
          "touch-target size-8 p-0 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-[18px]",
        "icon-sm":
          "touch-target size-8 p-0 sd-type-label-large [--btn-sq:var(--sd-corner-medium)] [--btn-sqp:var(--sd-corner-small)] [&_svg]:size-[18px]",
        "icon-lg":
          "size-14 p-0 sd-type-title-medium [--btn-sq:var(--sd-corner-large)] [--btn-sqp:var(--sd-corner-medium)] [&_svg]:size-6",
      },
      shape: {
        round:
          "[--btn-r:var(--sd-corner-full)] active:[--btn-r:var(--btn-sqp)] aria-pressed:[--btn-r:var(--btn-sq)] data-[state=on]:[--btn-r:var(--btn-sq)] aria-pressed:active:[--btn-r:var(--btn-sqp)] data-[state=on]:active:[--btn-r:var(--btn-sqp)]",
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

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, shape, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button"
    return (
      <Comp
        data-slot="button"
        className={cn(buttonVariants({ variant, size, shape, className }))}
        ref={ref}
        {...props}
      />
    )
  }
)
Button.displayName = "Button"

export { Button, buttonVariants }
