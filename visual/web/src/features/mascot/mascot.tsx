import { useEffect, useRef, type ReactNode } from "react";
import type { FactoryStateId } from "@/lib/factory-state";
import { MASCOT_STATES, type FaceName } from "@/features/mascot/mascot-states";

/**
 * The mascot: a redundant, non-text indicator of the factory's state. It is NOT an access channel.
 *
 *  1. It is always `aria-hidden`: for someone using a screen reader it does not exist. There is no prop that
 *     changes that, on purpose.
 *  2. It never carries information that is absent elsewhere: every state it shows is written as text next to
 *     it (`FactoryStatus`), and a test fails if that stops being true.
 *  3. It can be switched off without losing information, and the choice is remembered.
 *
 * The face is drawn here as SVG from soli-ds tokens: no image asset, no network.
 */

type Eyes = "closed" | "round" | "open" | "spiral" | "wink";
type Mouth = "small" | "smile" | "big" | "o" | "wave";

const FACES: Record<FaceName, { eyes: Eyes; mouth: Mouth; mark: string | null }> = {
  sleepy: { eyes: "closed", mouth: "small", mark: "z z" },
  blink: { eyes: "closed", mouth: "smile", mark: null },
  surprised: { eyes: "round", mouth: "o", mark: "!" },
  delighted: { eyes: "closed", mouth: "big", mark: null },
  dizzy: { eyes: "spiral", mouth: "wave", mark: null },
  bashful: { eyes: "closed", mouth: "small", mark: null },
  wink: { eyes: "wink", mouth: "smile", mark: null },
  sparkle: { eyes: "open", mouth: "smile", mark: "✦" },
  heart: { eyes: "closed", mouth: "smile", mark: "♥" },
};

const STROKE = { fill: "none", stroke: "currentColor", strokeWidth: 3, strokeLinecap: "round" as const };

function Eye({ kind, x }: { kind: Eyes; x: number }): ReactNode {
  switch (kind) {
    case "closed":
      return <path d={`M${x - 7} 42 q7 -7 14 0`} {...STROKE} />;
    case "round":
      return (
        <>
          <circle cx={x} cy={42} r={8} fill="currentColor" />
          <circle cx={x + 3} cy={39} r={2.5} className="fill-surface-container" />
        </>
      );
    case "open":
      return (
        <>
          <circle cx={x} cy={42} r={6} fill="currentColor" />
          <circle cx={x + 2} cy={40} r={2} className="fill-surface-container" />
        </>
      );
    case "spiral":
      return <path d={`M${x} 42 m-6 0 a6 6 0 1 1 6 6 a4 4 0 1 1 -4 -4`} fill="none" stroke="currentColor" strokeWidth={2.5} />;
    case "wink":
      return x < 50 ? <path d={`M${x - 7} 42 q7 -7 14 0`} {...STROKE} /> : <circle cx={x} cy={42} r={6} fill="currentColor" />;
  }
}

function Mouth({ kind }: { kind: Mouth }): ReactNode {
  switch (kind) {
    case "small":
      return <path d="M44 60 q6 4 12 0" {...STROKE} />;
    case "smile":
      return <path d="M38 58 q12 10 24 0" {...STROKE} />;
    case "big":
      return <path d="M36 56 q14 16 28 0 z" fill="currentColor" />;
    case "o":
      return <ellipse cx={50} cy={61} rx={6} ry={8} fill="currentColor" />;
    case "wave":
      return <path d="M38 60 q6 -6 12 0 q6 6 12 0" {...STROKE} />;
  }
}

export function Mascot({ state }: { state: FactoryStateId }) {
  const host = useRef<HTMLSpanElement>(null);
  const previous = useRef<FactoryStateId | null>(null);
  const face = FACES[MASCOT_STATES[state].face];

  // Movement is an extra and goes first: `prefers-reduced-motion` is not an aesthetic preference.
  useEffect(() => {
    const first = previous.current === null;
    previous.current = state;
    if (first || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    host.current?.animate?.(
      [{ transform: "scale(1,1)" }, { transform: "scale(1.08,0.94)", offset: 0.35 }, { transform: "scale(1,1)" }],
      { duration: 320, easing: "ease-in-out" },
    );
  }, [state]);

  return (
    <span ref={host} id="mascotte" data-mascot-state={state} aria-hidden="true" className="inline-block size-12 shrink-0 text-on-surface">
      <svg viewBox="0 0 100 100" width="100%" height="100%" focusable="false">
        <circle cx={50} cy={52} r={34} className="fill-surface-container" stroke="currentColor" strokeWidth={3} />
        <circle cx={30} cy={26} r={9} className="fill-surface-container" stroke="currentColor" strokeWidth={3} />
        <circle cx={70} cy={26} r={9} className="fill-surface-container" stroke="currentColor" strokeWidth={3} />
        <Eye kind={face.eyes} x={38} />
        <Eye kind={face.eyes} x={62} />
        <Mouth kind={face.mouth} />
        <circle cx={26} cy={56} r={5} fill="currentColor" opacity={0.25} />
        <circle cx={74} cy={56} r={5} fill="currentColor" opacity={0.25} />
        {face.mark ? (
          <text x={80} y={18} fontSize={16} fill="currentColor">
            {face.mark}
          </text>
        ) : null}
      </svg>
    </span>
  );
}
