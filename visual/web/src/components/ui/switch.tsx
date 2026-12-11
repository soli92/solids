import * as React from "react"
import * as SwitchPrimitives from "@radix-ui/react-switch"
import { Check } from "lucide-react"

import { cn } from "@/lib/utils"

type SwitchProps = React.ComponentPropsWithoutRef<typeof SwitchPrimitives.Root> & {
  /** Show a check icon inside the handle when the switch is on. */
  icons?: boolean
}

/*
 * 52x32 track. The handle is 16 (off), 24 (on), 20 on hover and 28 while
 * pressed; it is positioned by translate so size and position animate on the
 * spatial spring together.
 */
const Switch = React.forwardRef<
  React.ElementRef<typeof SwitchPrimitives.Root>,
  SwitchProps
>(({ className, icons = false, ...props }, ref) => (
  <SwitchPrimitives.Root
    data-slot="switch"
    className={cn(
      "group/switch peer relative inline-flex h-8 w-13 shrink-0 cursor-pointer items-center rounded-full border-2 border-outline bg-surface-container-highest motion-m3 focus-ring touch-target",
      "data-[state=checked]:border-primary data-[state=checked]:bg-primary",
      "disabled:pointer-events-none disabled:cursor-not-allowed disabled:border-on-surface/12! disabled:bg-on-surface/12!",
      className
    )}
    {...props}
    ref={ref}
  >
    <SwitchPrimitives.Thumb
      data-slot="switch-thumb"
      className={cn(
        "pointer-events-none absolute left-0 top-1/2 flex -translate-y-1/2 items-center justify-center rounded-full motion-m3",
        // off
        "data-[state=unchecked]:size-4 data-[state=unchecked]:translate-x-1.5 data-[state=unchecked]:bg-outline",
        "group-hover/switch:data-[state=unchecked]:size-5 group-hover/switch:data-[state=unchecked]:translate-x-1 group-hover/switch:data-[state=unchecked]:bg-on-surface-variant",
        // on
        "data-[state=checked]:size-6 data-[state=checked]:translate-x-[22px] data-[state=checked]:bg-primary-foreground",
        "group-hover/switch:data-[state=checked]:bg-primary-container",
        // pressed
        "group-active/switch:data-[state=unchecked]:size-7 group-active/switch:data-[state=unchecked]:translate-x-0",
        "group-active/switch:data-[state=checked]:size-7 group-active/switch:data-[state=checked]:translate-x-[18px]",
        // disabled
        "group-disabled/switch:data-[state=unchecked]:bg-on-surface/38!",
        "group-disabled/switch:data-[state=checked]:bg-background!"
      )}
    >
      {icons ? (
        <Check
          aria-hidden="true"
          className="size-4 text-primary opacity-0 motion-m3 group-data-[state=checked]/switch:opacity-100 group-disabled/switch:text-on-surface/38"
        />
      ) : null}
    </SwitchPrimitives.Thumb>
  </SwitchPrimitives.Root>
))
Switch.displayName = SwitchPrimitives.Root.displayName

export { Switch }
export type { SwitchProps }
