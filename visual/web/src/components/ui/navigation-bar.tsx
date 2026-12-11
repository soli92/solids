import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

/**
 * M3 navigation bar (compact windows). `layout="horizontal"` is the Expressive
 * compact variant with icon and label on one row.
 */
type NavigationBarLayout = "stacked" | "horizontal"

const NavigationBarContext = React.createContext<NavigationBarLayout>("stacked")

const navigationBarVariants = cva(
  "flex w-full items-stretch gap-1 bg-surface-container px-2 text-on-surface-variant",
  {
    variants: {
      layout: {
        stacked: "h-20",
        horizontal: "h-16",
      },
    },
    defaultVariants: { layout: "stacked" },
  }
)

const NavigationBar = React.forwardRef<
  HTMLElement,
  React.ComponentPropsWithoutRef<"nav"> & {
    layout?: NavigationBarLayout
  }
>(({ className, layout = "stacked", ...props }, ref) => (
  <NavigationBarContext.Provider value={layout}>
    <nav
      ref={ref}
      data-slot="navigation-bar"
      data-layout={layout}
      className={cn(navigationBarVariants({ layout }), className)}
      {...props}
    />
  </NavigationBarContext.Provider>
))
NavigationBar.displayName = "NavigationBar"

const navigationBarItemVariants = cva(
  "group/nav-item motion-m3 relative flex flex-1 items-center justify-center text-on-surface-variant focus-ring-inset rounded-corner-md disabled:pointer-events-none state-disabled-content aria-disabled:pointer-events-none aria-[current=page]:text-on-surface",
  {
    variants: {
      layout: {
        stacked: "flex-col gap-1 py-3",
        horizontal: "flex-row gap-2 py-2",
      },
    },
    defaultVariants: { layout: "stacked" },
  }
)

type NavigationBarItemProps = Omit<
  React.ComponentPropsWithoutRef<"button">,
  "children"
> & {
  asChild?: boolean
  /** Icon (24px). */
  icon?: React.ReactNode
  label: React.ReactNode
  active?: boolean
  /** Optional badge: `true` renders a dot, a string/number renders a count. */
  badge?: boolean | React.ReactNode
} & VariantProps<typeof navigationBarItemVariants>

const NavigationBarItem = React.forwardRef<
  HTMLButtonElement,
  NavigationBarItemProps
>(
  (
    { className, asChild = false, icon, label, active, badge, layout, ...props },
    ref
  ) => {
    const ctx = React.useContext(NavigationBarContext)
    const resolved = layout ?? ctx
    const Comp = asChild ? Slot : "button"
    const hasBadge = badge !== undefined && badge !== false && badge !== null
    return (
      <Comp
        ref={ref}
        data-slot="navigation-bar-item"
        data-active={active ? "true" : undefined}
        aria-current={active ? "page" : undefined}
        className={cn(navigationBarItemVariants({ layout: resolved }), className)}
        {...props}
      >
        <span
          data-slot="navigation-bar-indicator"
          className={cn(
            "state-layer motion-m3 relative flex h-8 shrink-0 items-center justify-center rounded-corner-full text-on-surface-variant",
            resolved === "stacked" ? "w-16" : "w-14",
            "group-aria-[current=page]/nav-item:bg-secondary group-aria-[current=page]/nav-item:text-secondary-foreground",
            "group-hover/nav-item:state-layer-hover group-focus-visible/nav-item:state-layer-hover"
          )}
        >
          <span className="flex size-6 items-center justify-center [&>svg]:size-6">
            {icon}
          </span>
          {hasBadge &&
            (badge === true ? (
              <span
                aria-hidden="true"
                className="absolute right-4 top-1 size-1.5 rounded-corner-full bg-destructive"
              />
            ) : (
              <span className="sd-type-label-small absolute left-1/2 top-0 flex h-4 min-w-4 items-center justify-center rounded-corner-full bg-destructive px-1 text-destructive-foreground">
                {badge}
              </span>
            ))}
        </span>
        <span
          data-slot="navigation-bar-label"
          className="sd-type-label-medium group-aria-[current=page]/nav-item:sd-type-label-medium-emphasized"
        >
          {label}
        </span>
      </Comp>
    )
  }
)
NavigationBarItem.displayName = "NavigationBarItem"

export {
  NavigationBar,
  NavigationBarItem,
  navigationBarVariants,
  navigationBarItemVariants,
}
