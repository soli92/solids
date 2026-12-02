import * as React from "react"
import * as RadioGroupPrimitive from "@radix-ui/react-radio-group"

import { cn } from "@/lib/utils"

const RadioGroup = React.forwardRef<
  React.ElementRef<typeof RadioGroupPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof RadioGroupPrimitive.Root>
>(({ className, ...props }, ref) => {
  return (
    <RadioGroupPrimitive.Root
      data-slot="radio-group"
      className={cn("grid gap-2", className)}
      {...props}
      ref={ref}
    />
  )
})
RadioGroup.displayName = RadioGroupPrimitive.Root.displayName

/*
 * 20px circle with a 2px outline border and a 10px dot when selected. Same
 * state-layer / touch-target arrangement as the checkbox.
 */
const RadioGroupItem = React.forwardRef<
  React.ElementRef<typeof RadioGroupPrimitive.Item>,
  React.ComponentPropsWithoutRef<typeof RadioGroupPrimitive.Item>
>(({ className, ...props }, ref) => {
  return (
    <RadioGroupPrimitive.Item
      ref={ref}
      data-slot="radio-group-item"
      className={cn(
        "group/radio peer grid aspect-square size-5 shrink-0 place-content-center rounded-full border-2 border-outline text-on-surface motion-m3 focus-ring state-layer touch-target",
        "before:absolute! before:inset-auto! before:left-1/2! before:top-1/2! before:size-10! before:-translate-x-1/2! before:-translate-y-1/2! before:rounded-full!",
        "data-[state=checked]:border-primary data-[state=checked]:text-primary",
        // Error wins over checked: same specificity, so the compound variant is needed.
        "aria-invalid:border-destructive aria-invalid:text-destructive aria-invalid:data-[state=checked]:border-destructive aria-invalid:data-[state=checked]:text-destructive",
        "disabled:cursor-not-allowed disabled:border-on-surface/38! disabled:text-on-surface/38",
        className
      )}
      {...props}
    >
      <RadioGroupPrimitive.Indicator className="flex items-center justify-center">
        <span
          aria-hidden="true"
          className="block size-2.5 rounded-full bg-current"
        />
      </RadioGroupPrimitive.Indicator>
    </RadioGroupPrimitive.Item>
  )
})
RadioGroupItem.displayName = RadioGroupPrimitive.Item.displayName

export { RadioGroup, RadioGroupItem }
