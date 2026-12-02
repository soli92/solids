"use client"

import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"
import {
  usePrefersReducedMotion,
  useWebAnimation,
} from "@/hooks/use-web-animation"

/*
 * The seven M3 Expressive shapes, sampled as polygons with the same number of
 * points so `clip-path` can interpolate between them. Each shape is a function
 * of the sample angle returning a point in [-1, 1].
 */
const POINTS = 48
type Shape = (t: number) => [number, number]

const polar = (radius: (t: number) => number): Shape => (t) => {
  const r = radius(t)
  return [r * Math.cos(t), r * Math.sin(t)]
}

const superellipse = (a: number, b: number, n: number, tilt = 0): Shape => (t) => {
  const c = Math.cos(t)
  const s = Math.sin(t)
  const x = a * Math.sign(c) * Math.abs(c) ** (2 / n)
  const y = b * Math.sign(s) * Math.abs(s) ** (2 / n)
  return [
    x * Math.cos(tilt) - y * Math.sin(tilt),
    x * Math.sin(tilt) + y * Math.cos(tilt),
  ]
}

/** Rounded pentagon: a regular pentagon blended toward the circle. */
const pentagon = polar((t) => {
  const sector = (2 * Math.PI) / 5
  const local = (((t + Math.PI / 2) % sector) + sector) % sector
  const polygon = Math.cos(Math.PI / 5) / Math.cos(local - sector / 2)
  return 0.55 + 0.45 * polygon
})

const SHAPES: Shape[] = [
  polar((t) => 0.78 + 0.2 * Math.cos(10 * t)), // soft burst
  polar((t) => 0.88 + 0.1 * Math.cos(9 * t)), // cookie 9
  pentagon,
  superellipse(1, 0.6, 5), // pill
  polar((t) => 0.74 + 0.25 * Math.abs(Math.cos(4 * t)) ** 0.7), // sunny
  polar((t) => 0.84 + 0.14 * Math.cos(4 * t)), // cookie 4
  superellipse(1, 0.68, 2, -Math.PI / 6), // oval
]

function toPolygon(shape: Shape) {
  const points: [number, number][] = []
  for (let i = 0; i < POINTS; i++) {
    points.push(shape((i / POINTS) * 2 * Math.PI))
  }
  return points
}

const SAMPLED = SHAPES.map(toPolygon)
const EXTENT = Math.max(...SAMPLED.flat().map(([x, y]) => Math.hypot(x, y)))

/** `clip-path` strings, one per shape, scaled so every shape fits the box. */
const CLIP_PATHS = SAMPLED.map(
  (points) =>
    "polygon(" +
    points
      .map(
        ([x, y]) =>
          `${(50 + (50 * 0.98 * x) / EXTENT).toFixed(1)}% ${(50 + (50 * 0.98 * y) / EXTENT).toFixed(1)}%`
      )
      .join(", ") +
    ")"
)

/** Time spent on each shape (ms). Seven shapes, so a full cycle is 3.5 s. */
const SHAPE_MS = 500
/** Reduced motion: same sequence at a tenth of the speed, with no rotation. */
const REDUCED_FACTOR = 10
/** Overshoot easing between shapes, like the M3 fast spatial spring. */
const SHAPE_EASING = "cubic-bezier(0.34, 1.4, 0.64, 1)"

const loadingIndicatorVariants = cva(
  "relative inline-flex shrink-0 items-center justify-center rounded-corner-full",
  {
    variants: {
      variant: {
        contained: "bg-primary-container text-primary-container-foreground",
        uncontained: "text-primary",
      },
    },
    defaultVariants: { variant: "contained" },
  }
)

type LoadingIndicatorProps = Omit<React.ComponentProps<"span">, "children"> &
  VariantProps<typeof loadingIndicatorVariants> & {
    /** Outer size in px (the container). The shape is 79% of it: 38 of 48. */
    size?: number
    /** Accessible name, announced as the status text. */
    label?: string
  }

function LoadingIndicator({
  className,
  variant,
  size,
  label = "Caricamento",
  style,
  ...props
}: LoadingIndicatorProps) {
  const shapeRef = React.useRef<HTMLSpanElement>(null)
  const reduced = usePrefersReducedMotion()

  useWebAnimation(
    shapeRef,
    true,
    () => {
      const count = CLIP_PATHS.length
      const keyframes: Keyframe[] = [...CLIP_PATHS, CLIP_PATHS[0]].map(
        (clipPath, i) => ({
          clipPath,
          transform: reduced ? "rotate(0deg)" : `rotate(${(i * 360) / count}deg)`,
          easing: SHAPE_EASING,
        })
      )
      return {
        keyframes,
        options: {
          duration: count * SHAPE_MS * (reduced ? REDUCED_FACTOR : 1),
        },
      }
    },
    [reduced]
  )

  return (
    <span
      data-slot="loading-indicator"
      role="status"
      aria-label={label}
      className={cn(
        loadingIndicatorVariants({ variant }),
        size === undefined && "size-12",
        className
      )}
      style={size === undefined ? style : { width: size, height: size, ...style }}
      {...props}
    >
      <span
        ref={shapeRef}
        aria-hidden
        className="block size-[79%] bg-current"
        style={{ clipPath: CLIP_PATHS[0] }}
      />
      <span className="sr-only">{label}</span>
    </span>
  )
}

export { LoadingIndicator, loadingIndicatorVariants }
export type { LoadingIndicatorProps }
