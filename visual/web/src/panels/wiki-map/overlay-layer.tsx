import type { Layout } from "./layout";
import type { Mark, Overlay, Shape } from "./overlay";

/** Colour of a flow: a stroke only. The shape and the number say the same thing, so colour is never alone. */
const TONES = ["stroke-primary", "stroke-tertiary", "stroke-secondary", "stroke-error", "stroke-on-surface-variant"] as const;
export const toneClass = (tone: number): string => TONES[tone % TONES.length];

/** The shape of flow `index` (zero based): five shapes, then the same five turned by one. */
export const shapeOf = (index: number): Shape =>
  (["circle", "square", "diamond", "triangle", "hexagon"] as const)[(index + Math.floor(index / 5)) % 5];

const f = (n: number) => n.toFixed(1);

export function ShapeMark({ shape, cx, cy, r, className }: { shape: Shape; cx: number; cy: number; r: number; className: string }) {
  if (shape === "circle") return <circle cx={cx} cy={cy} r={r} className={className} />;
  if (shape === "square") return <rect x={cx - r * 0.88} y={cy - r * 0.88} width={r * 1.76} height={r * 1.76} rx={1.5} className={className} />;
  let points: number[][];
  if (shape === "diamond") points = [[cx, cy - r * 1.25], [cx + r * 1.25, cy], [cx, cy + r * 1.25], [cx - r * 1.25, cy]];
  else if (shape === "triangle") points = [[cx, cy - r * 1.3], [cx + r * 1.2, cy + r * 0.95], [cx - r * 1.2, cy + r * 0.95]];
  else points = [0, 1, 2, 3, 4, 5].map((k) => [cx + r * Math.cos((k * Math.PI) / 3), cy + r * Math.sin((k * Math.PI) / 3)]);
  return <polygon points={points.map((p) => `${f(p[0])},${f(p[1])}`).join(" ")} className={className} />;
}

const MARK = "fill-surface stroke-[2.5] [vector-effect:non-scaling-stroke]";
const FADE: Record<number, string> = { 1: "opacity-60", 2: "opacity-80" };
const NUMBER = "fill-on-surface text-[8px] font-bold pointer-events-none";

function MarkView({ mark, layout, kind }: { mark: Mark; layout: Layout; kind: "lit" | "step" }) {
  const cx = layout.x[mark.node];
  const cy = layout.y[mark.node];
  if (cx === undefined) return null;
  return (
    <g
      data-i={mark.node}
      data-lit={kind === "lit" ? "" : undefined}
      data-lv={kind === "lit" ? mark.level : undefined}
      data-step={kind === "step" ? mark.label : undefined}
      data-flow={kind === "lit" ? mark.label : undefined}
    >
      <ShapeMark shape={mark.shape} cx={cx} cy={cy} r={mark.radius} className={`${MARK} ${toneClass(mark.tone)} ${FADE[mark.level] ?? ""}`} />
      <text x={f(cx)} y={f(cy + 2.9)} textAnchor="middle" className={NUMBER}>
        {mark.label}
      </text>
    </g>
  );
}

/** The marks other panels put on the map (see `overlay.ts`), drawn above the circles and below the labels. */
export function OverlayLayer({ overlay, layout }: { overlay: Overlay; layout: Layout }) {
  return (
    <g id="wiki-map-overlay">
      <g id="wiki-map-path">
        {overlay.path.segments.map((s) => (
          <line
            key={s.step}
            data-passo={s.step}
            x1={layout.x[s.from]}
            y1={layout.y[s.from]}
            x2={layout.x[s.to]}
            y2={layout.y[s.to]}
            strokeWidth={2}
            style={{ vectorEffect: "non-scaling-stroke" }}
            className="stroke-primary"
          />
        ))}
        {overlay.path.marks.map((m) => (
          <MarkView key={m.key} mark={m} layout={layout} kind="step" />
        ))}
      </g>
      <g id="wiki-map-lit">
        {overlay.lit.map((m) => (
          <MarkView key={m.key} mark={m} layout={layout} kind="lit" />
        ))}
      </g>
    </g>
  );
}
