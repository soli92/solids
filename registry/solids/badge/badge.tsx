import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

/**
 * Varianti shadcn rese come label compatta M3. Aggiunte:
 * - `dot`: badge M3 piccolo (6px), senza contenuto.
 * - `count`: badge M3 grande (16px, pill) per contatori di notifiche.
 */
const badgeVariants = cva(
  "motion-m3 inline-flex shrink-0 items-center whitespace-nowrap border focus-ring",
  {
    variants: {
      variant: {
        default:
          "sd-type-label-medium h-6 rounded-corner-sm border-transparent bg-primary-container px-2 text-primary-container-foreground",
        secondary:
          "sd-type-label-medium h-6 rounded-corner-sm border-transparent bg-secondary px-2 text-secondary-foreground",
        destructive:
          "sd-type-label-medium h-6 rounded-corner-sm border-transparent bg-destructive-container px-2 text-destructive-container-foreground",
        outline:
          "sd-type-label-medium h-6 rounded-corner-sm border-outline-variant bg-transparent px-2 text-on-surface-variant",
        dot: "size-1.5 rounded-corner-full border-transparent bg-destructive p-0",
        count:
          "sd-type-label-small h-4 min-w-4 justify-center rounded-corner-full border-transparent bg-destructive px-1 text-destructive-foreground",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <div className={cn(badgeVariants({ variant }), className)} {...props} />
  )
}

export { Badge, badgeVariants }
