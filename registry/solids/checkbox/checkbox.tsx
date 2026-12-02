import * as React from "react"
import * as CheckboxPrimitive from "@radix-ui/react-checkbox"
import { Check, Minus } from "lucide-react"

import { cn } from "@/lib/utils"

/*
 * 18px box with a 2px outline border. The state layer is a 40px circle
 * centered on the box (::before) and the 48px hit area is ::after.
 * `currentColor` drives the state layer: on-surface when off, primary when on,
 * destructive when invalid.
 */
const Checkbox = React.forwardRef<
  React.ElementRef<typeof CheckboxPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof CheckboxPrimitive.Root>
>(({ className, ...props }, ref) => (
  <CheckboxPrimitive.Root
    ref={ref}
    data-slot="checkbox"
    className={cn(
      "group/checkbox peer grid size-[18px] shrink-0 place-content-center rounded-[2px] border-2 border-outline text-on-surface motion-m3 focus-ring state-layer touch-target",
      "before:absolute! before:inset-auto! before:left-1/2! before:top-1/2! before:size-10! before:-translate-x-1/2! before:-translate-y-1/2! before:rounded-full!",
      "data-[state=checked]:border-primary data-[state=checked]:bg-primary data-[state=checked]:text-primary",
      "data-[state=indeterminate]:border-primary data-[state=indeterminate]:bg-primary data-[state=indeterminate]:text-primary",
      "aria-invalid:border-destructive aria-invalid:text-destructive aria-invalid:data-[state=checked]:bg-destructive aria-invalid:data-[state=indeterminate]:bg-destructive",
      "disabled:cursor-not-allowed disabled:border-on-surface/38! disabled:text-on-surface/38 disabled:data-[state=checked]:bg-on-surface/38! disabled:data-[state=indeterminate]:bg-on-surface/38!",
      className
    )}
    {...props}
  >
    <CheckboxPrimitive.Indicator className="grid place-content-center text-primary-foreground group-aria-invalid/checkbox:text-destructive-foreground group-disabled/checkbox:text-background">
      <Check
        aria-hidden="true"
        strokeWidth={3}
        className="size-3.5 group-data-[state=indeterminate]/checkbox:hidden"
      />
      <Minus
        aria-hidden="true"
        strokeWidth={3}
        className="hidden size-3.5 group-data-[state=indeterminate]/checkbox:block"
      />
    </CheckboxPrimitive.Indicator>
  </CheckboxPrimitive.Root>
))
Checkbox.displayName = CheckboxPrimitive.Root.displayName

export { Checkbox }
