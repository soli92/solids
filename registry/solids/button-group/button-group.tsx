import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"
import { Separator } from "@/components/ui/separator"

/*
 * M3 connected button group: 2px gap (no fused borders), inner corners 8,
 * outer corners full; the selected item (aria-pressed / data-state=on)
 * becomes fully round.
 */
const buttonGroupVariants = cva(
  "flex w-fit items-stretch gap-0.5 has-[>[data-slot=button-group]]:gap-2 *:focus-visible:relative *:focus-visible:z-10 has-[select[aria-hidden=true]:last-child]:[&>[data-slot=select-trigger]:last-of-type]:rounded-r-corner-full [&>[data-slot=select-trigger]:not([class*='w-'])]:w-fit [&>input]:flex-1 [&>[aria-pressed=true]]:rounded-corner-full! [&>[data-state=on]]:rounded-corner-full!",
  {
    variants: {
      orientation: {
        horizontal:
          "[&>*:first-child]:rounded-l-corner-full [&>*:last-child]:rounded-r-corner-full [&>*:not(:first-child)]:rounded-l-corner-sm [&>*:not(:last-child)]:rounded-r-corner-sm",
        vertical:
          "flex-col [&>*:first-child]:rounded-t-corner-full [&>*:last-child]:rounded-b-corner-full [&>*:not(:first-child)]:rounded-t-corner-sm [&>*:not(:last-child)]:rounded-b-corner-sm",
      },
    },
    defaultVariants: {
      orientation: "horizontal",
    },
  }
)

function ButtonGroup({
  className,
  orientation,
  ...props
}: React.ComponentProps<"div"> & VariantProps<typeof buttonGroupVariants>) {
  return (
    <div
      role="group"
      data-slot="button-group"
      data-orientation={orientation}
      className={cn(buttonGroupVariants({ orientation }), className)}
      {...props}
    />
  )
}

function ButtonGroupText({
  className,
  asChild = false,
  ...props
}: React.ComponentProps<"div"> & {
  asChild?: boolean
}) {
  const Comp = asChild ? Slot : "div"

  return (
    <Comp
      className={cn(
        "bg-surface-container text-on-surface-variant sd-type-label-large flex items-center gap-2 rounded-corner-sm px-4 [&_svg:not([class*='size-'])]:size-5 [&_svg]:pointer-events-none",
        className
      )}
      {...props}
    />
  )
}

function ButtonGroupSeparator({
  className,
  orientation = "vertical",
  ...props
}: React.ComponentProps<typeof Separator>) {
  return (
    <Separator
      data-slot="button-group-separator"
      orientation={orientation}
      className={cn(
        "bg-outline-variant relative !m-0 self-stretch data-[orientation=vertical]:h-auto",
        className
      )}
      {...props}
    />
  )
}

export {
  ButtonGroup,
  ButtonGroupSeparator,
  ButtonGroupText,
  buttonGroupVariants,
}
