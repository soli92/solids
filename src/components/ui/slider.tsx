import * as React from "react"
import * as SliderPrimitive from "@radix-ui/react-slider"

import { cn } from "@/lib/utils"

type SliderProps = React.ComponentPropsWithoutRef<typeof SliderPrimitive.Root> & {
  /** Show the value indicator above the handle while it is hovered, focused or dragged. */
  showValue?: boolean
}

/*
 * M3 Expressive slider: 16px track, active part in primary, inactive part in
 * secondary-container, and a 4x44 handle separated from the active part by a
 * 6px gap. The gap is painted with `--slider-gap` (defaults to the page
 * background); set it when the slider sits on another surface, e.g.
 * `[--slider-gap:var(--card)]`.
 */
const Slider = React.forwardRef<
  React.ElementRef<typeof SliderPrimitive.Root>,
  SliderProps
>(
  (
    {
      className,
      showValue = false,
      value,
      defaultValue,
      onValueChange,
      min = 0,
      "aria-label": ariaLabel,
      ...props
    },
    ref
  ) => {
    const [internal, setInternal] = React.useState<number[]>(
      defaultValue ?? [min]
    )
    const values = value ?? internal

    return (
      <SliderPrimitive.Root
        ref={ref}
        data-slot="slider"
        min={min}
        value={value}
        defaultValue={defaultValue}
        onValueChange={(next) => {
          setInternal(next)
          onValueChange?.(next)
        }}
        className={cn(
          "group/slider relative flex h-12 w-full touch-none select-none items-center [--slider-gap:var(--background)] data-[disabled]:cursor-not-allowed",
          className
        )}
        {...props}
      >
        <SliderPrimitive.Track
          data-slot="slider-track"
          className="relative h-4 w-full grow overflow-hidden rounded-corner-sm bg-secondary group-data-[disabled]/slider:bg-on-surface/12"
        >
          <SliderPrimitive.Range className="absolute h-full bg-primary group-data-[disabled]/slider:bg-on-surface/38" />
        </SliderPrimitive.Track>
        {values.map((v, i) => (
          <SliderPrimitive.Thumb
            key={i}
            data-slot="slider-thumb"
            // The focusable element is the thumb (role=slider): it needs the name, not the root.
            aria-label={
              values.length > 1
                ? `${ariaLabel ?? "Valore"} ${i === 0 ? "minimo" : "massimo"}`
                : ariaLabel ?? "Valore"
            }
            className="group/thumb block h-11 w-1 rounded-full bg-primary shadow-[0_0_0_6px_var(--slider-gap)] motion-m3 focus-ring touch-target active:w-0.5 data-[disabled]:bg-on-surface/38 data-[disabled]:pointer-events-none"
          >
            {showValue ? (
              <span
                aria-hidden="true"
                className="pointer-events-none absolute bottom-full left-1/2 mb-3 flex h-12 min-w-12 -translate-x-1/2 items-center justify-center rounded-corner-full bg-inverse px-3 sd-type-label-large text-inverse-foreground opacity-0 motion-m3 group-hover/thumb:opacity-100 group-focus-visible/thumb:opacity-100 group-active/thumb:opacity-100"
              >
                {v}
              </span>
            ) : null}
          </SliderPrimitive.Thumb>
        ))}
      </SliderPrimitive.Root>
    )
  }
)
Slider.displayName = SliderPrimitive.Root.displayName

export { Slider }
export type { SliderProps }
