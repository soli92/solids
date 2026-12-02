"use client"

import * as React from "react"
import { GripVertical } from "lucide-react"
import { Group, Panel, Separator } from "react-resizable-panels"

import { cn } from "@/lib/utils"

const ResizablePanelGroup = ({
  className,
  ...props
}: React.ComponentProps<typeof Group>) => (
  <Group className={cn("flex h-full w-full", className)} {...props} />
)

const ResizablePanel = Panel

const ResizableHandle = React.forwardRef<
  HTMLDivElement,
  React.ComponentProps<typeof Separator> & { withHandle?: boolean }
>(({ withHandle, className, ...props }, ref) => (
  <Separator
    elementRef={ref}
    className={cn(
      "relative flex w-px items-center justify-center bg-outline-variant motion-m3 after:absolute after:inset-y-0 after:left-1/2 after:w-3 after:-translate-x-1/2 focus-ring data-[separator=active]:bg-primary aria-[orientation=horizontal]:h-px aria-[orientation=horizontal]:w-full aria-[orientation=horizontal]:after:left-0 aria-[orientation=horizontal]:after:h-3 aria-[orientation=horizontal]:after:w-full aria-[orientation=horizontal]:after:-translate-y-1/2 aria-[orientation=horizontal]:after:translate-x-0 aria-[orientation=horizontal]:[&>div]:rotate-90",
      className
    )}
    {...props}
  >
    {withHandle && (
      <div className="z-10 flex h-4 w-3 items-center justify-center rounded-corner-xs bg-outline-variant text-on-surface-variant">
        <GripVertical className="h-2.5 w-2.5" />
      </div>
    )}
  </Separator>
))
ResizableHandle.displayName = "ResizableHandle"

export { ResizablePanelGroup, ResizablePanel, ResizableHandle }
