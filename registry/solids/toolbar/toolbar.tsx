"use client"

import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"
import { Button, type ButtonProps } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"

const toolbarVariants = cva("flex items-center gap-1 p-1", {
  variants: {
    variant: {
      standard: "bg-surface-container text-on-surface-variant",
      vibrant: "bg-primary-container text-primary-container-foreground",
    },
    floating: {
      true: "w-fit max-w-full rounded-corner-full shadow-md",
      false: "w-full rounded-corner-none",
    },
    orientation: {
      horizontal: "flex-row",
      vertical: "flex-col",
    },
  },
  defaultVariants: {
    variant: "standard",
    floating: true,
    orientation: "horizontal",
  },
})

const ToolbarContext = React.createContext<{
  variant: "standard" | "vibrant"
}>({ variant: "standard" })

const ITEM_SELECTOR = "[data-toolbar-item]:not(:disabled):not([aria-disabled=true])"

/**
 * M3 toolbar (role=toolbar). Roving tabindex: one tab stop, arrow keys move
 * between items (Left/Right horizontal, Up/Down vertical), Home/End jump.
 * Give it an accessible name with `aria-label`.
 */
function Toolbar({
  className,
  variant = "standard",
  floating = true,
  orientation = "horizontal",
  onKeyDown,
  onFocus,
  ...props
}: Omit<React.ComponentProps<"div">, "dir"> &
  VariantProps<typeof toolbarVariants>) {
  const ref = React.useRef<HTMLDivElement>(null)
  const orient = orientation ?? "horizontal"

  const items = () =>
    Array.from(ref.current?.querySelectorAll<HTMLElement>(ITEM_SELECTOR) ?? [])

  // Keep exactly one item in the tab order (the last focused, else the first).
  React.useEffect(() => {
    const list = items()
    if (list.length === 0) return
    const active =
      list.find((el) => el.getAttribute("tabindex") === "0") ?? list[0]
    list.forEach((el) => el.setAttribute("tabindex", el === active ? "0" : "-1"))
  })

  const handleFocus = (e: React.FocusEvent<HTMLDivElement>) => {
    onFocus?.(e)
    const target = e.target as HTMLElement
    if (!target.matches(ITEM_SELECTOR)) return
    items().forEach((el) =>
      el.setAttribute("tabindex", el === target ? "0" : "-1")
    )
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    onKeyDown?.(e)
    if (e.defaultPrevented) return
    const next = orient === "horizontal" ? "ArrowRight" : "ArrowDown"
    const prev = orient === "horizontal" ? "ArrowLeft" : "ArrowUp"
    if (![next, prev, "Home", "End"].includes(e.key)) return
    const list = items()
    const index = list.findIndex((el) => el === document.activeElement)
    if (index === -1) return
    e.preventDefault()
    let target = index
    if (e.key === next) target = (index + 1) % list.length
    else if (e.key === prev) target = (index - 1 + list.length) % list.length
    else if (e.key === "Home") target = 0
    else target = list.length - 1
    list[target].focus()
  }

  return (
    <ToolbarContext.Provider value={{ variant: variant ?? "standard" }}>
      <div
        ref={ref}
        role="toolbar"
        aria-orientation={orient}
        data-slot="toolbar"
        className={cn(
          toolbarVariants({ variant, floating, orientation }),
          className
        )}
        onKeyDown={handleKeyDown}
        onFocus={handleFocus}
        {...props}
      />
    </ToolbarContext.Provider>
  )
}

/**
 * Icon button 48x48. `aria-pressed` marks the on state (secondary container,
 * primary in the vibrant toolbar). Icon-only: pass `aria-label`.
 */
const ToolbarButton = React.forwardRef<
  HTMLButtonElement,
  Omit<ButtonProps, "variant" | "size" | "shape">
>(({ className, ...props }, ref) => {
  const { variant } = React.useContext(ToolbarContext)
  return (
    <Button
      ref={ref}
      data-slot="toolbar-button"
      data-toolbar-item=""
      variant="ghost"
      size="icon-lg"
      className={cn(
        "size-12 text-current aria-pressed:[--btn-r:var(--sd-corner-full)]",
        variant === "vibrant"
          ? "aria-pressed:bg-primary aria-pressed:text-primary-foreground"
          : "aria-pressed:bg-secondary aria-pressed:text-secondary-foreground",
        className
      )}
      {...props}
    />
  )
})
ToolbarButton.displayName = "ToolbarButton"

function ToolbarSeparator({
  className,
  ...props
}: React.ComponentProps<typeof Separator>) {
  return (
    <Separator
      data-slot="toolbar-separator"
      orientation="vertical"
      className={cn("mx-1 h-6 bg-outline-variant", className)}
      {...props}
    />
  )
}

export { Toolbar, ToolbarButton, ToolbarSeparator, toolbarVariants }
