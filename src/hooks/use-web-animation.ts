"use client"

import * as React from "react"

/**
 * True when the user asked the OS for less motion. Web Animations created from
 * script are not covered by the global CSS reset, so components that animate
 * through `useWebAnimation` read this and slow down or stop on their own.
 */
function usePrefersReducedMotion() {
  const [reduced, setReduced] = React.useState(false)

  React.useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return
    const query = window.matchMedia("(prefers-reduced-motion: reduce)")
    const update = () => setReduced(query.matches)
    update()
    query.addEventListener("change", update)
    return () => query.removeEventListener("change", update)
  }, [])

  return reduced
}

/**
 * Runs a looping Web Animation on `ref` for as long as `enabled` is true.
 * `build` returns keyframes and timing; `deps` lists what it depends on.
 * No-op where `Element.animate` is missing (SSR, old test DOMs).
 */
function useWebAnimation(
  ref: React.RefObject<Element | null>,
  enabled: boolean,
  build: () => { keyframes: Keyframe[]; options: KeyframeAnimationOptions },
  deps: React.DependencyList
) {
  React.useEffect(() => {
    const el = ref.current
    if (!enabled || !el || typeof el.animate !== "function") return
    const { keyframes, options } = build()
    const animation = el.animate(keyframes, { iterations: Infinity, ...options })
    return () => animation.cancel()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, ref, ...deps])
}

/** Indeterminate arc, shared by the circular progress and the spinner. Lengths are in `pathLength=100` units. */
const ARC_LENGTH = 100
const arcKeyframes: Keyframe[] = [
  { strokeDasharray: "6 94", strokeDashoffset: 0 },
  { strokeDasharray: "62 38", strokeDashoffset: -22, offset: 0.5 },
  { strokeDasharray: "6 94", strokeDashoffset: -100 },
]

export { usePrefersReducedMotion, useWebAnimation, arcKeyframes, ARC_LENGTH }
