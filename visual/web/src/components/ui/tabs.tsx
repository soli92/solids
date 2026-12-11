import * as React from "react"
import * as TabsPrimitive from "@radix-ui/react-tabs"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

const Tabs = TabsPrimitive.Root

/**
 * `primary` (default M3): indicatore 3px arrotondato in alto, sotto al testo.
 * `secondary`: indicatore 2px a tutta larghezza, testo on-surface.
 * `segmented`: resa storica shadcn (contenitore a pillola), mantenuta per compatibilità.
 */
const tabsListVariants = cva("inline-flex items-center", {
  variants: {
    variant: {
      primary:
        "w-full justify-start overflow-x-auto bg-transparent text-on-surface-variant shadow-[inset_0_-1px_0_0_var(--outline-variant)]",
      secondary:
        "w-full justify-start overflow-x-auto bg-transparent text-on-surface-variant shadow-[inset_0_-1px_0_0_var(--outline-variant)]",
      segmented:
        "h-9 justify-center rounded-corner-md bg-muted p-1 text-muted-foreground",
    },
  },
  defaultVariants: { variant: "primary" },
})

const tabsTriggerVariants = cva(
  "state-layer motion-m3 sd-type-label-large relative inline-flex items-center justify-center whitespace-nowrap focus-ring-inset disabled:pointer-events-none state-disabled-content",
  {
    variants: {
      variant: {
        primary:
          "h-12 flex-1 px-4 text-on-surface-variant data-[state=active]:text-primary after:absolute after:inset-x-3 after:bottom-0 after:h-[3px] after:rounded-t-full after:bg-primary after:opacity-0 after:content-[''] data-[state=active]:after:opacity-100",
        secondary:
          "h-12 flex-1 px-4 text-on-surface-variant data-[state=active]:text-on-surface after:absolute after:inset-x-0 after:bottom-0 after:h-0.5 after:bg-primary after:opacity-0 after:content-[''] data-[state=active]:after:opacity-100",
        segmented:
          "touch-target rounded-corner-sm px-3 py-1 data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow",
      },
    },
    defaultVariants: { variant: "primary" },
  }
)

const TabsVariantContext = React.createContext<
  NonNullable<VariantProps<typeof tabsListVariants>["variant"]>
>("primary")

const TabsList = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.List>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.List> &
    VariantProps<typeof tabsListVariants>
>(({ className, variant = "primary", ...props }, ref) => (
  <TabsVariantContext.Provider value={variant ?? "primary"}>
    <TabsPrimitive.List
      ref={ref}
      data-variant={variant}
      className={cn(tabsListVariants({ variant }), className)}
      {...props}
    />
  </TabsVariantContext.Provider>
))
TabsList.displayName = TabsPrimitive.List.displayName

const TabsTrigger = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.Trigger>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.Trigger>
>(({ className, ...props }, ref) => {
  const variant = React.useContext(TabsVariantContext)
  return (
    <TabsPrimitive.Trigger
      ref={ref}
      className={cn(tabsTriggerVariants({ variant }), className)}
      {...props}
    />
  )
})
TabsTrigger.displayName = TabsPrimitive.Trigger.displayName

const TabsContent = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.Content>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.Content>
>(({ className, ...props }, ref) => (
  <TabsPrimitive.Content
    ref={ref}
    className={cn("mt-2 focus-ring rounded-corner-xs", className)}
    {...props}
  />
))
TabsContent.displayName = TabsPrimitive.Content.displayName

export {
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
  tabsListVariants,
  tabsTriggerVariants,
}
