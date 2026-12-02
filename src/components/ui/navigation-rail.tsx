import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva } from "class-variance-authority"

import { cn } from "@/lib/utils"

/**
 * M3 navigation rail (medium windows and up). `expanded` is the Expressive
 * variant: wider, items laid out horizontally with a full-width indicator.
 */
const NavigationRailContext = React.createContext<{ expanded: boolean }>({
  expanded: false,
})

const navigationRailVariants = cva(
  "flex shrink-0 flex-col gap-3 bg-surface px-3 py-4 text-on-surface-variant",
  {
    variants: {
      expanded: {
        false: "w-24 items-center",
        true: "w-[220px] items-stretch",
      },
    },
    defaultVariants: { expanded: false },
  }
)

const NavigationRail = React.forwardRef<
  HTMLElement,
  React.ComponentPropsWithoutRef<"nav"> & {
    expanded?: boolean
    /** Slot above the items: menu button, FAB. */
    header?: React.ReactNode
  }
>(({ className, expanded = false, header, children, ...props }, ref) => (
  <NavigationRailContext.Provider value={{ expanded }}>
    <nav
      ref={ref}
      data-slot="navigation-rail"
      data-expanded={expanded ? "true" : "false"}
      className={cn(navigationRailVariants({ expanded }), className)}
      {...props}
    >
      {header && (
        <div
          data-slot="navigation-rail-header"
          className={cn(
            "flex flex-col gap-3",
            expanded ? "items-start" : "items-center"
          )}
        >
          {header}
        </div>
      )}
      <div
        data-slot="navigation-rail-items"
        className={cn(
          "flex flex-col gap-3",
          expanded ? "items-stretch" : "items-center"
        )}
      >
        {children}
      </div>
    </nav>
  </NavigationRailContext.Provider>
))
NavigationRail.displayName = "NavigationRail"

const navigationRailItemVariants = cva(
  "group/nav-item motion-m3 relative flex text-on-surface-variant focus-ring-inset disabled:pointer-events-none state-disabled-content aria-disabled:pointer-events-none aria-[current=page]:text-on-surface",
  {
    variants: {
      expanded: {
        false: "min-h-14 w-full flex-col items-center gap-1 rounded-corner-md",
        true: "h-14 w-full flex-row items-center gap-3 rounded-corner-full px-4 state-layer aria-[current=page]:bg-secondary aria-[current=page]:text-secondary-foreground",
      },
    },
    defaultVariants: { expanded: false },
  }
)

type NavigationRailItemProps = Omit<
  React.ComponentPropsWithoutRef<"button">,
  "children"
> & {
  asChild?: boolean
  icon?: React.ReactNode
  label: React.ReactNode
  active?: boolean
  /** `true` renders a dot, a string/number renders a count. */
  badge?: boolean | React.ReactNode
}

const NavigationRailItem = React.forwardRef<
  HTMLButtonElement,
  NavigationRailItemProps
>(
  (
    { className, asChild = false, icon, label, active, badge, ...props },
    ref
  ) => {
    const { expanded } = React.useContext(NavigationRailContext)
    const Comp = asChild ? Slot : "button"
    const hasBadge = badge !== undefined && badge !== false && badge !== null
    const badgeEl = hasBadge ? (
      badge === true ? (
        <span
          aria-hidden="true"
          className="absolute right-4 top-1 size-1.5 rounded-corner-full bg-destructive"
        />
      ) : (
        <span className="sd-type-label-small absolute left-1/2 top-0 flex h-4 min-w-4 items-center justify-center rounded-corner-full bg-destructive px-1 text-destructive-foreground">
          {badge}
        </span>
      )
    ) : null
    return (
      <Comp
        ref={ref}
        data-slot="navigation-rail-item"
        data-active={active ? "true" : undefined}
        aria-current={active ? "page" : undefined}
        className={cn(navigationRailItemVariants({ expanded }), className)}
        {...props}
      >
        {expanded ? (
          <>
            <span className="relative flex size-6 shrink-0 items-center justify-center [&>svg]:size-6">
              {icon}
              {hasBadge && badge === true && badgeEl}
            </span>
            <span className="sd-type-label-large flex-1 truncate text-left">
              {label}
            </span>
            {hasBadge && badge !== true && (
              <span className="sd-type-label-large">{badge}</span>
            )}
          </>
        ) : (
          <>
            <span
              data-slot="navigation-rail-indicator"
              className={cn(
                "state-layer motion-m3 relative flex h-8 w-14 shrink-0 items-center justify-center rounded-corner-full text-on-surface-variant",
                "group-aria-[current=page]/nav-item:bg-secondary group-aria-[current=page]/nav-item:text-secondary-foreground",
                "group-hover/nav-item:state-layer-hover group-focus-visible/nav-item:state-layer-hover"
              )}
            >
              <span className="flex size-6 items-center justify-center [&>svg]:size-6">
                {icon}
              </span>
              {badgeEl}
            </span>
            <span className="sd-type-label-medium group-aria-[current=page]/nav-item:sd-type-label-medium-emphasized">
              {label}
            </span>
          </>
        )}
      </Comp>
    )
  }
)
NavigationRailItem.displayName = "NavigationRailItem"

export {
  NavigationRail,
  NavigationRailItem,
  navigationRailVariants,
  navigationRailItemVariants,
}
