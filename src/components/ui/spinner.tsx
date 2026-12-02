"use client"

import * as React from "react"

import { cn } from "@/lib/utils"
import { LoadingIndicator } from "@/components/ui/loading-indicator"
import {
  ARC_LENGTH,
  arcKeyframes,
  usePrefersReducedMotion,
  useWebAnimation,
} from "@/hooks/use-web-animation"

/** One turn of the whole spinner, and of the arc growing and shrinking (ms). */
const SPIN_MS = 1400
const ARC_MS = 1680
/** Reduced motion: the same movement, much slower. */
const REDUCED_MS = 8000

type SpinnerProps = React.ComponentProps<"svg"> & {
  /**
   * `circular` is the indeterminate M3 arc and takes its colour from
   * `currentColor`. `expressive` is the shape-morphing loading indicator.
   */
  variant?: "circular" | "expressive"
}

function Spinner({
  className,
  variant = "circular",
  "aria-label": ariaLabel = "Loading",
  ...props
}: SpinnerProps) {
  const svgRef = React.useRef<SVGSVGElement>(null)
  const arcRef = React.useRef<SVGCircleElement>(null)
  const reduced = usePrefersReducedMotion()
  const circular = variant === "circular"

  useWebAnimation(
    svgRef,
    circular,
    () => ({
      keyframes: [{ transform: "rotate(0deg)" }, { transform: "rotate(360deg)" }],
      options: { duration: reduced ? REDUCED_MS : SPIN_MS, easing: "linear" },
    }),
    [reduced]
  )
  useWebAnimation(
    arcRef,
    circular,
    () => ({
      keyframes: arcKeyframes,
      options: { duration: reduced ? REDUCED_MS : ARC_MS, easing: "linear" },
    }),
    [reduced]
  )

  if (!circular) {
    return (
      <LoadingIndicator
        variant="uncontained"
        label={ariaLabel}
        className={cn("size-8", className)}
      />
    )
  }

  return (
    <svg
      ref={svgRef}
      role="status"
      aria-label={ariaLabel}
      viewBox="0 0 24 24"
      fill="none"
      strokeWidth={3}
      strokeLinecap="round"
      className={cn("size-4", className)}
      {...props}
    >
      <circle
        ref={arcRef}
        cx={12}
        cy={12}
        r={9}
        pathLength={ARC_LENGTH}
        stroke="currentColor"
        strokeDasharray="6 94"
      />
    </svg>
  )
}

export { Spinner }
export type { SpinnerProps }
