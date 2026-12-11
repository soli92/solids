import { memo, useMemo } from "react";
import { placeLabel, shorten, type Box } from "./labels";
import { cn } from "@/lib/utils";
import { HEIGHT, WIDTH, type Layout } from "./layout";
import { useOverlay } from "./overlay";
import { OverlayLayer } from "./overlay-layer";
import type { MapNode } from "./types";

const radiusOf = (degree: number): number => 2.2 + Math.sqrt(degree) * 1.05;
const NON_SCALING = { vectorEffect: "non-scaling-stroke" } as const;

/** The edges as one path: 324 pages are 324 circles but the links are a single element. */
const Edges = memo(function Edges({ layout, edges, dimmed }: { layout: Layout; edges: number[][]; dimmed: boolean }) {
  const d = useMemo(() => {
    let path = "";
    for (const [a, b] of edges) path += `M${layout.x[a]} ${layout.y[a]}L${layout.x[b]} ${layout.y[b]}`;
    return path;
  }, [layout, edges]);
  return <path d={d} fill="none" strokeWidth={1.5} style={NON_SCALING} className={dimmed ? "stroke-outline opacity-20" : "stroke-outline"} />;
});

/**
 * One circle per page, keyed by the page id the server gives (never by position). The class says what the
 * circle is while a page is in focus: the neighbours and the page itself stand out, the rest steps back.
 */
const Nodes = memo(function Nodes({
  nodes,
  layout,
  focus,
  neighbours,
}: {
  nodes: MapNode[];
  layout: Layout;
  focus: number | null;
  neighbours: Set<number>;
}) {
  return (
    <g>
      {nodes.map((node, i) => {
        let cls = "fill-outline stroke-surface";
        let stroke = 0.6;
        if (focus !== null) {
          if (i === focus) {
            cls = "fill-on-surface stroke-primary";
            stroke = 3;
          } else if (neighbours.has(i)) cls = "fill-on-surface stroke-surface";
          else cls = "fill-outline stroke-surface opacity-25";
        }
        return (
          <circle
            key={node.id}
            data-i={i}
            data-id={node.id}
            cx={layout.x[i]}
            cy={layout.y[i]}
            r={radiusOf(layout.degree[i]).toFixed(1)}
            strokeWidth={stroke}
            className={`${cls} cursor-pointer`}
          />
        );
      })}
    </g>
  );
});

const LABEL = "fill-on-surface text-[11px] pointer-events-none [paint-order:stroke] stroke-surface stroke-[4px] [stroke-linejoin:round]";

function LabelGroup({ labels, strong }: { labels: ReturnType<typeof placeLabel>[]; strong?: number }) {
  return (
    <>
      {labels.map((label, i) =>
        label ? (
          <g key={`${label.text}:${i}`}>
            {label.lead ? <line {...label.lead} strokeWidth={0.8} style={NON_SCALING} className="stroke-outline pointer-events-none" /> : null}
            <text x={label.x.toFixed(1)} y={label.y.toFixed(1)} textAnchor="middle" className={`${LABEL}${i === strong ? " font-bold" : ""}`}>
              {label.text}
            </text>
          </g>
        ) : null,
      )}
    </>
  );
}

export interface DrawingProps {
  nodes: MapNode[];
  edges: number[][];
  layout: Layout;
  /** The page in focus: the one the pointer is over, else the selected one. */
  focus: number | null;
  /** The `viewBox` text: the visible window. */
  view: string;
  /** Replaces the default height cap (the dialog gives the drawing more room). */
  className?: string;
}

/**
 * The map as SVG. SVG, not canvas: ~324 circles and one path are cheap for the browser to keep and paint,
 * every circle stays an element a test (and a person with a pointing device) can reach, and the pan and zoom
 * are one `viewBox` attribute, which costs no redraw of the elements. The elements are memoised on the layout
 * and the focus, so panning never re-renders them. The drawing itself is hidden from assistive technology:
 * the same pages are reachable by name in the search below it.
 */
export function Drawing({ nodes, edges, layout, focus, view, className }: DrawingProps) {
  const overlay = useOverlay();
  const neighbours = useMemo(() => {
    const set = new Set<number>();
    if (focus !== null) {
      for (const e of layout.outgoing[focus]) set.add(e[1]);
      for (const e of layout.incoming[focus]) set.add(e[0]);
    }
    return set;
  }, [layout, focus]);

  const hubs = useMemo(() => {
    const taken: Box[] = [];
    const order = layout.degree.map((_, i) => i).sort((a, b) => layout.degree[b] - layout.degree[a] || a - b).slice(0, 12);
    return order
      .filter((i) => layout.degree[i] > 0)
      .map((i) => placeLabel(taken, layout.x[i], layout.y[i], radiusOf(layout.degree[i]), shorten(nodes[i].title)));
  }, [layout, nodes]);

  const focusLabels = useMemo(() => {
    if (focus === null) return [];
    const taken: Box[] = [[0, 0, 0, 0]];
    const labels = [placeLabel(taken, layout.x[focus], layout.y[focus], 8, `${shorten(nodes[focus].title)} · ${nodes[focus].type ?? "pagina"}`)];
    if (neighbours.size <= 16) {
      for (const k of neighbours) labels.push(placeLabel(taken, layout.x[k], layout.y[k], 4, shorten(nodes[k].title)));
    }
    return labels;
  }, [focus, neighbours, layout, nodes]);

  return (
    <svg
      id="wiki-map-svg"
      viewBox={view}
      data-foc={focus !== null ? "true" : undefined}
      aria-hidden="true"
      focusable="false"
      className={cn("block h-auto max-h-[calc(100dvh-20rem)] w-full touch-none select-none rounded-corner-small border border-outline-variant bg-surface", className)}
      style={{ aspectRatio: `${WIDTH} / ${HEIGHT}` }}
    >
      <Edges layout={layout} edges={edges} dimmed={focus !== null} />
      <g>
        {focus !== null && (
          <>
            {layout.outgoing[focus].map((e) => (
              <line key={`o${e[1]}`} x1={layout.x[focus]} y1={layout.y[focus]} x2={layout.x[e[1]]} y2={layout.y[e[1]]} strokeWidth={1.8} style={NON_SCALING} className="stroke-on-surface" />
            ))}
            {layout.incoming[focus].map((e) => (
              <line key={`i${e[0]}`} x1={layout.x[e[0]]} y1={layout.y[e[0]]} x2={layout.x[focus]} y2={layout.y[focus]} strokeWidth={1.5} strokeDasharray="5 3" style={NON_SCALING} className="stroke-on-surface" />
            ))}
          </>
        )}
      </g>
      <Nodes nodes={nodes} layout={layout} focus={focus} neighbours={neighbours} />
      <OverlayLayer overlay={overlay} layout={layout} />
      <g>
        <LabelGroup labels={hubs} />
        <LabelGroup labels={focusLabels} strong={0} />
      </g>
    </svg>
  );
}
