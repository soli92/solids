"use client"

import * as React from "react"
import * as ProgressPrimitive from "@radix-ui/react-progress"

import { cn } from "@/lib/utils"
import {
  ARC_LENGTH,
  arcKeyframes,
  usePrefersReducedMotion,
  useWebAnimation,
} from "@/hooks/use-web-animation"

/* Wave geometry (px): M3 Expressive wavy progress. */
const WAVE_AMPLITUDE = 3
const WAVE_LENGTH = 40
const WAVE_WIDTH = 1640 // 41 periods: wide enough for the container, plus one to scroll
/** Gap between the indicator and the track, and size of the stop indicator. */
const GAP = 4
const STOP = 4
/** The wave flattens within this many percent of 0 and 100. */
const FLATTEN_ZONE = 8
/** Scroll period of the wave (ms), and indeterminate cycle (ms). */
const WAVE_MS = 1200
const INDETERMINATE_MS = 2000
const REDUCED_INDETERMINATE_MS = 8000
const INDETERMINATE_EASING = "cubic-bezier(0.4, 0, 0.2, 1)"

let wavePath: string | undefined
/** One sine path along y = 0, built once and shared by every wavy bar. */
function getWavePath() {
  if (!wavePath) {
    let d = ""
    for (let x = 0; x <= WAVE_WIDTH; x += 2) {
      const y = WAVE_AMPLITUDE * Math.sin((2 * Math.PI * x) / WAVE_LENGTH)
      d += `${x === 0 ? "M" : "L"}${x} ${y.toFixed(2)}`
    }
    wavePath = d
  }
  return wavePath
}

function Wave({
  thickness,
  flatten = 1,
  scroll = true,
}: {
  thickness: number
  /** 1 = full amplitude, 0 = straight line. */
  flatten?: number
  scroll?: boolean
}) {
  const ref = React.useRef<SVGSVGElement>(null)
  const height = thickness + WAVE_AMPLITUDE * 2
  useWebAnimation(
    ref,
    scroll,
    () => ({
      keyframes: [
        { transform: "translateX(0)" },
        { transform: `translateX(-${WAVE_LENGTH}px)` },
      ],
      options: { duration: WAVE_MS, easing: "linear" },
    }),
    []
  )
  return (
    <svg
      ref={ref}
      aria-hidden
      width={WAVE_WIDTH}
      height={height}
      viewBox={`0 ${-height / 2} ${WAVE_WIDTH} ${height}`}
      className="absolute top-0 left-0 max-w-none"
    >
      <path
        d={getWavePath()}
        // A zero scale is a singular transform: the browser drops the path.
        transform={`scale(1 ${Math.max(flatten, 0.001)})`}
        vectorEffect="non-scaling-stroke"
        fill="none"
        stroke="currentColor"
        strokeWidth={thickness}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

type ProgressProps = React.ComponentPropsWithoutRef<
  typeof ProgressPrimitive.Root
> & {
  /** Track height in px. */
  thickness?: 4 | 8
  /** `wavy` is the M3 Expressive wave. */
  variant?: "flat" | "wavy"
}

/**
 * Linear progress. Without a `value` (null or undefined) it is indeterminate:
 * two segments sweep across the track.
 */
const Progress = React.forwardRef<
  React.ElementRef<typeof ProgressPrimitive.Root>,
  ProgressProps
>(
  (
    { className, value, max = 100, thickness = 4, variant = "flat", style, ...props },
    ref
  ) => {
    const wavy = variant === "wavy"
    const determinate = value !== null && value !== undefined
    const pct = determinate
      ? Math.min(100, Math.max(0, (value / max) * 100))
      : 0
    const reduced = usePrefersReducedMotion()
    const barOne = React.useRef<HTMLDivElement>(null)
    const barTwo = React.useRef<HTMLDivElement>(null)

    const sweep = (delay: number, widths: [number, number, number]) => () => ({
      keyframes: [
        { left: "-40%", width: `${widths[0]}%`, offset: 0 },
        { left: "-40%", width: `${widths[0]}%`, offset: delay },
        { left: "35%", width: `${widths[1]}%`, offset: delay + (1 - delay) * 0.5 },
        { left: "100%", width: `${widths[2]}%`, offset: 1 },
      ] as Keyframe[],
      options: {
        duration: reduced ? REDUCED_INDETERMINATE_MS : INDETERMINATE_MS,
        easing: reduced ? "linear" : INDETERMINATE_EASING,
      },
    })
    useWebAnimation(barOne, !determinate, sweep(0, [10, 45, 10]), [reduced])
    useWebAnimation(barTwo, !determinate, sweep(0.35, [10, 30, 10]), [reduced])

    const flatten = Math.min(1, pct / FLATTEN_ZONE, (100 - pct) / FLATTEN_ZONE)
    const rootHeight = wavy ? thickness + WAVE_AMPLITUDE * 2 : thickness
    const barClass = cn(
      "absolute top-0 h-full overflow-hidden rounded-corner-full text-primary",
      !wavy && "bg-primary"
    )

    return (
      <ProgressPrimitive.Root
        ref={ref}
        data-slot="progress"
        data-variant={variant}
        value={value}
        max={max}
        className={cn("relative w-full", className)}
        style={{ height: rootHeight, ...style }}
        {...props}
      >
        {determinate ? (
          <>
            {/* track: starts after the gap that follows the indicator */}
            {pct < 100 && (
              <div
                aria-hidden
                data-slot="progress-track"
                className="bg-secondary rounded-corner-full motion-m3 absolute top-1/2 right-0 -translate-y-1/2"
                style={{
                  height: thickness,
                  left: pct > 0 ? `calc(${pct}% + ${GAP}px)` : 0,
                }}
              />
            )}
            {pct < 100 && (
              <div
                aria-hidden
                data-slot="progress-stop"
                className="bg-primary rounded-corner-full absolute top-1/2 -translate-y-1/2"
                style={{
                  width: STOP,
                  height: STOP,
                  right: thickness === 8 ? 2 : 0,
                }}
              />
            )}
            {pct > 0 && (
              <ProgressPrimitive.Indicator
                data-slot="progress-indicator"
                className={cn(
                  barClass,
                  "left-0 motion-m3",
                  !wavy && "top-1/2 -translate-y-1/2"
                )}
                style={
                  wavy
                    ? { width: `${pct}%` }
                    : { width: `${pct}%`, height: thickness }
                }
              >
                {wavy && <Wave thickness={thickness} flatten={flatten} />}
              </ProgressPrimitive.Indicator>
            )}
          </>
        ) : (
          <div
            aria-hidden
            className="rounded-corner-full absolute top-1/2 right-0 left-0 -translate-y-1/2 overflow-hidden"
            style={{ height: wavy ? rootHeight : thickness }}
          >
            {/* the track stays as thick as the flat bar, the wave rides on it */}
            <div
              data-slot="progress-track"
              className="bg-secondary rounded-corner-full absolute top-1/2 right-0 left-0 -translate-y-1/2"
              style={{ height: thickness }}
            />
            {[barOne, barTwo].map((barRef, i) => (
              <div
                key={i}
                ref={barRef}
                data-slot="progress-indicator"
                className={cn(barClass, !wavy && "bg-primary")}
                style={{ left: "-40%", width: "10%" }}
              >
                {wavy && <Wave thickness={thickness} />}
              </div>
            ))}
          </div>
        )}
      </ProgressPrimitive.Root>
    )
  }
)
Progress.displayName = ProgressPrimitive.Root.displayName

/* ---------------------------------------------------------------------------
 * Circular progress
 * ------------------------------------------------------------------------ */

const CIRCULAR_STROKE = 4
/** Wavy ring: lobes around the circle and their amplitude (px). */
const RING_LOBES = 12
const RING_AMPLITUDE = 1.5
const RING_SPIN_MS = 1400
const REDUCED_RING_SPIN_MS = 8000

type CircularProgressProps = Omit<React.ComponentProps<"div">, "children"> & {
  /** 0 to `max`. Null or undefined means indeterminate. */
  value?: number | null
  max?: number
  /** Diameter in px. */
  size?: 40 | 48
  variant?: "flat" | "wavy"
}

function ringPath(radius: number, center: number) {
  const steps = 144
  let d = ""
  for (let i = 0; i < steps; i++) {
    const t = (i / steps) * 2 * Math.PI
    const r = radius + RING_AMPLITUDE * Math.sin(RING_LOBES * t)
    // starts at 12 o'clock and runs clockwise
    const x = center + r * Math.sin(t)
    const y = center - r * Math.cos(t)
    d += `${i === 0 ? "M" : "L"}${x.toFixed(2)} ${y.toFixed(2)}`
  }
  return d + "Z"
}

function CircularProgress({
  className,
  value,
  max = 100,
  size = 48,
  variant = "flat",
  "aria-label": ariaLabel = "Caricamento",
  ...props
}: CircularProgressProps & { "aria-label"?: string }) {
  const determinate = value !== null && value !== undefined
  const pct = determinate
    ? Math.min(100, Math.max(0, (value / max) * 100))
    : 0
  const wavy = variant === "wavy"
  const reduced = usePrefersReducedMotion()
  const svgRef = React.useRef<SVGSVGElement>(null)
  const arcRef = React.useRef<SVGCircleElement>(null)
  const ringRef = React.useRef<SVGPathElement>(null)

  const radius = size / 2 - CIRCULAR_STROKE - (wavy ? RING_AMPLITUDE : 0)
  const center = size / 2
  const circumference = 2 * Math.PI * radius
  // Dash gap = visible gap (4px) + the two round caps (2px each).
  const dashGap = GAP + CIRCULAR_STROKE
  const indicatorLength = (pct / 100) * circumference
  const trackLength = Math.max(
    0,
    circumference - indicatorLength - (pct > 0 ? 2 * dashGap : 0)
  )

  useWebAnimation(
    svgRef,
    !determinate,
    () => ({
      keyframes: [{ transform: "rotate(0deg)" }, { transform: "rotate(360deg)" }],
      options: {
        duration: reduced ? REDUCED_RING_SPIN_MS : RING_SPIN_MS,
        easing: "linear",
      },
    }),
    [reduced]
  )
  useWebAnimation(
    arcRef,
    !determinate,
    () => ({
      keyframes: arcKeyframes,
      options: {
        duration: reduced ? REDUCED_RING_SPIN_MS : RING_SPIN_MS * 1.2,
        easing: "linear",
      },
    }),
    [reduced]
  )
  useWebAnimation(
    ringRef,
    determinate && wavy && !reduced,
    () => ({
      keyframes: [
        { transform: "rotate(0deg)" },
        { transform: "rotate(360deg)" },
      ],
      options: { duration: 12000, easing: "linear" },
    }),
    []
  )

  return (
    <div
      data-slot="circular-progress"
      role="progressbar"
      aria-label={ariaLabel}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={determinate ? value : undefined}
      className={cn("relative inline-flex shrink-0 text-primary", className)}
      style={{ width: size, height: size }}
      {...props}
    >
      <svg
        ref={svgRef}
        aria-hidden
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        fill="none"
        strokeWidth={CIRCULAR_STROKE}
        strokeLinecap="round"
      >
        {determinate ? (
          <>
            {trackLength > 0 && (
              <circle
                cx={center}
                cy={center}
                r={radius}
                className="stroke-secondary motion-m3"
                strokeDasharray={`${trackLength} ${circumference}`}
                strokeDashoffset={-(indicatorLength + (pct > 0 ? dashGap : 0))}
                transform={`rotate(-90 ${center} ${center})`}
              />
            )}
            {pct > 0 &&
              (wavy ? (
                <path
                  ref={ringRef}
                  d={ringPath(radius, center)}
                  pathLength={ARC_LENGTH}
                  stroke="currentColor"
                  strokeDasharray={`${pct} ${ARC_LENGTH}`}
                  style={{ transformOrigin: "center" }}
                />
              ) : (
                <circle
                  cx={center}
                  cy={center}
                  r={radius}
                  stroke="currentColor"
                  strokeDasharray={`${indicatorLength} ${circumference}`}
                  transform={`rotate(-90 ${center} ${center})`}
                />
              ))}
          </>
        ) : (
          <>
            <circle
              cx={center}
              cy={center}
              r={radius}
              className="stroke-secondary"
            />
            <circle
              ref={arcRef}
              cx={center}
              cy={center}
              r={radius}
              pathLength={ARC_LENGTH}
              stroke="currentColor"
              strokeDasharray="6 94"
            />
          </>
        )}
      </svg>
    </div>
  )
}

export { Progress, CircularProgress }
export type { ProgressProps, CircularProgressProps }
