import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import ForceGraph2D, { type ForceGraphMethods, type LinkObject, type NodeObject } from "react-force-graph-2d";
import { forceX, forceY } from "d3-force-3d";
import type { EdgeType, NetGraph, NetLink, NetNode, NodeType } from "../api";
import { useTheme, type ThemeColors } from "../theme";
import { uz } from "../i18n/uz";

export type ColorMode = "cluster" | "risk";

/** "#rrggbb" + alpha -> rgba(); other colour strings are returned unchanged. */
export function withAlpha(c: string, a: number): string {
  const m = /^#([0-9a-f]{6})$/i.exec(c.trim());
  if (!m) return c;
  const n = parseInt(m[1], 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

export const EDGE_DASH: Record<EdgeType, number[] | null> = {
  contract: null,
  cobid: [5, 3],
  handoff: null,
  sells: [1.5, 3],
  located: [2, 2],
};

export function edgeColor(type: EdgeType, c: ThemeColors, strong = false): string {
  switch (type) {
    case "cobid":
      return withAlpha(c.accent, strong ? 0.95 : 0.7);
    case "handoff":
      return withAlpha(c.ink, strong ? 0.95 : 0.75);
    case "sells":
      return withAlpha(c.clusters[3], strong ? 0.95 : 0.65);
    case "located":
      return withAlpha(c.faint, strong ? 0.8 : 0.35);
    default:
      return strong ? withAlpha(c.muted, 0.9) : c.graphEdge;
  }
}

type N = NodeObject<NetNode>;
type L = LinkObject<NetNode, NetLink>;

export function nodeColor(n: Pick<NetNode, "cluster" | "risk_level">, mode: ColorMode, c: ThemeColors) {
  if (mode === "risk") return n.risk_level === "qizil" ? c.riskRed : c.riskGreen;
  return c.clusters[Math.abs(n.cluster ?? 0) % c.clusters.length];
}

export function drawShape(ctx: CanvasRenderingContext2D, type: NodeType, x: number, y: number, r: number) {
  ctx.beginPath();
  if (type === "customer") {
    ctx.rect(x - r * 0.88, y - r * 0.88, r * 1.76, r * 1.76);
  } else if (type === "category") {
    ctx.moveTo(x, y - r * 1.1);
    ctx.lineTo(x + r, y + r * 0.8);
    ctx.lineTo(x - r, y + r * 0.8);
    ctx.closePath();
  } else if (type === "region") {
    ctx.moveTo(x, y - r * 1.15);
    ctx.lineTo(x + r * 1.15, y);
    ctx.lineTo(x, y + r * 1.15);
    ctx.lineTo(x - r * 1.15, y);
    ctx.closePath();
  } else {
    ctx.arc(x, y, r, 0, 2 * Math.PI);
  }
}

function useSize<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [size, setSize] = useState({ w: 300, h: 300 });
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => {
      const r = e.contentRect;
      setSize({ w: Math.max(200, Math.floor(r.width)), h: Math.max(200, Math.floor(r.height)) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return { ref, ...size };
}

const idOf = (x: L["source"]) => (typeof x === "object" && x ? String((x as N).id) : String(x));

export default function NetCanvas({
  data,
  colorMode = "cluster",
  selected = null,
  onSelect,
  centerId,
  interactive = true,
  labelTop = 15,
  className = "",
}: {
  data: NetGraph;
  colorMode?: ColorMode;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  centerId?: string;
  interactive?: boolean;
  labelTop?: number;
  className?: string;
}) {
  const fgRef = useRef<ForceGraphMethods<N, L> | undefined>(undefined);
  const { ref, w, h } = useSize<HTMLDivElement>();
  const { colors: c } = useTheme();
  const [hover, setHover] = useState<string | null>(null);

  const graphData = useMemo(
    () => ({
      nodes: data.nodes.map((n) => (n.id === centerId ? { ...n, fx: 0, fy: 0 } : { ...n })),
      links: data.links.map((l) => ({ ...l })),
    }),
    [data, centerId],
  );
  const maxSize = useMemo(() => Math.max(1, ...data.nodes.map((n) => n.size || 0)), [data]);
  const radius = useCallback(
    (n: NetNode) => (n.id === centerId ? 16 : 3.5 + Math.sqrt((n.size || 0) / maxSize) * 13),
    [maxSize, centerId],
  );
  const labelled = useMemo(
    () => new Set([...data.nodes].sort((a, b) => (b.pagerank || 0) - (a.pagerank || 0)).slice(0, labelTop).map((n) => n.id)),
    [data, labelTop],
  );
  const neighbours = useMemo(() => {
    const m = new Map<string, Set<string>>();
    for (const l of data.links) {
      const a = String(l.source);
      const b = String(l.target);
      if (!m.has(a)) m.set(a, new Set());
      if (!m.has(b)) m.set(b, new Set());
      m.get(a)!.add(b);
      m.get(b)!.add(a);
    }
    return m;
  }, [data]);
  const active = selected ?? hover;
  const activeSet = useMemo(() => (active ? new Set([active, ...(neighbours.get(active) ?? [])]) : null), [active, neighbours]);

  useEffect(() => {
    const fg = fgRef.current;
    if (!fg) return;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (fg.d3Force("charge") as any)?.strength?.((n: NetNode) => -40 - radius(n) * 10);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (fg.d3Force("link") as any)?.distance?.((l: { source: NetNode; target: NetNode }) => 24 + radius(l.source) + radius(l.target));
    const g = data.nodes.length > 120 ? 0.05 : 0.08;
    fg.d3Force("x", forceX(0).strength(g));
    fg.d3Force("y", forceY(0).strength(g));
    fg.d3ReheatSimulation();
    const timers = [800, 2000, 3800].map((ms) => window.setTimeout(() => fg.zoomToFit(400, 40), ms));
    return () => timers.forEach((t) => window.clearTimeout(t));
  }, [graphData, radius, data.nodes.length]);

  // Re-fit when the container is resized (side panels opening, window resize).
  useEffect(() => {
    const t = window.setTimeout(() => fgRef.current?.zoomToFit(300, 40), 120);
    return () => window.clearTimeout(t);
  }, [w, h]);

  const paint = useCallback(
    (node: N, ctx: CanvasRenderingContext2D, scale: number) => {
      const n = node as unknown as NetNode & { x: number; y: number };
      const r = radius(n);
      const dim = activeSet && !activeSet.has(n.id);
      ctx.globalAlpha = dim ? 0.15 : 1;
      if (n.id === selected || n.id === centerId) {
        drawShape(ctx, n.type, n.x, n.y, r + 5 / scale + 2);
        ctx.fillStyle = withAlpha(c.accent, 0.22);
        ctx.fill();
      }
      drawShape(ctx, n.type, n.x, n.y, r);
      ctx.fillStyle = nodeColor(n, colorMode, c);
      ctx.fill();
      if (colorMode === "cluster" && n.risk_level === "qizil") {
        ctx.lineWidth = 2.5 / scale;
        ctx.strokeStyle = c.riskRed;
      } else {
        ctx.lineWidth = 1 / scale;
        ctx.strokeStyle = c.surface;
      }
      ctx.stroke();
      const show = interactive && !dim && (scale > 2.6 || labelled.has(n.id) || n.id === active || n.id === centerId || (activeSet !== null && activeSet.size <= 15 && activeSet.has(n.id)));
      if (show) {
        const fs = Math.max(12 / scale, 2.5);
        ctx.font = `600 ${fs}px Inter, system-ui, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        const label = n.label.length > 32 ? `${n.label.slice(0, 30)}…` : n.label;
        const tw = ctx.measureText(label).width;
        ctx.fillStyle = c.graphLabelBg;
        ctx.fillRect(n.x - tw / 2 - 2 / scale, n.y + r + 2 / scale, tw + 4 / scale, fs + 3 / scale);
        ctx.fillStyle = c.ink;
        ctx.fillText(label, n.x, n.y + r + 3 / scale);
      }
      ctx.globalAlpha = 1;
    },
    [radius, activeSet, selected, centerId, colorMode, labelled, active, interactive, c],
  );

  const area = useCallback(
    (node: N, color: string, ctx: CanvasRenderingContext2D) => {
      const n = node as unknown as NetNode & { x: number; y: number };
      drawShape(ctx, n.type, n.x, n.y, radius(n) + 3);
      ctx.fillStyle = color;
      ctx.fill();
    },
    [radius],
  );

  return (
    <div ref={ref} className={`relative h-full w-full ${className}`}>
      <ForceGraph2D<NetNode, NetLink>
        ref={fgRef}
        width={w}
        height={h}
        graphData={graphData}
        backgroundColor={c.graphBg}
        nodeId="id"
        nodeLabel={(n) => n.label}
        nodeCanvasObject={paint}
        nodePointerAreaPaint={area}
        linkColor={(l) => {
          const ty = (l as NetLink).type;
          if (!activeSet) return edgeColor(ty, c);
          const on = idOf(l.source) === active || idOf(l.target) === active;
          return on ? edgeColor(ty, c, true) : withAlpha(c.faint, 0.08);
        }}
        linkLineDash={(l) => EDGE_DASH[(l as NetLink).type] ?? null}
        linkWidth={(l) => 0.8 + Math.log2(Math.max(1, (l as NetLink).weight)) * 0.9}
        linkDirectionalArrowLength={(l) => ((l as NetLink).type === "handoff" ? 6 : 0)}
        linkDirectionalArrowRelPos={0.92}
        linkDirectionalArrowColor={() => withAlpha(c.ink, 0.9)}
        linkLabel={(l) => uz.tarmoq.linkTitle(uz.tarmoq.edgeLabels[(l as NetLink).type] ?? (l as NetLink).type, (l as NetLink).weight)}
        onNodeClick={interactive ? (n) => onSelect?.(String(n.id)) : undefined}
        onNodeHover={interactive ? (n) => setHover(n ? String(n.id) : null) : undefined}
        onBackgroundClick={interactive ? () => onSelect?.(null) : undefined}
        enableZoomInteraction={interactive}
        enablePanInteraction={interactive}
        enableNodeDrag={interactive}
        cooldownTicks={160}
        d3AlphaDecay={0.035}
        minZoom={0.2}
        maxZoom={4}
        onEngineStop={() => fgRef.current?.zoomToFit(400, 40)}
      />
    </div>
  );
}
