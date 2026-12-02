import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import ForceGraph2D, { type ForceGraphMethods, type LinkObject, type NodeObject } from "react-force-graph-2d";
import { forceX, forceY } from "d3-force-3d";
import type { EdgeType, NetGraph, NetLink, NetNode, NodeType } from "../api";

// Cluster palette avoids the reserved risk red/green.
export const CLUSTER_COLORS = ["#1F5FD1", "#7A5AF8", "#088AB2", "#8C6D1F", "#0B4F6C", "#4E5BA6", "#667085", "#9E77ED", "#3E4784", "#5D6B98"];
export const RISK_RED = "#D64545";
export const RISK_GREEN = "#2E9E5B";

export type ColorMode = "cluster" | "risk";

export const EDGE_STYLE: Record<EdgeType, { color: string; dash: number[] | null }> = {
  contract: { color: "rgba(91,100,114,0.45)", dash: null },
  cobid: { color: "rgba(31,95,209,0.65)", dash: [5, 3] },
  handoff: { color: "rgba(22,26,33,0.75)", dash: null },
  sells: { color: "rgba(140,109,31,0.6)", dash: [1.5, 3] },
  located: { color: "rgba(91,100,114,0.25)", dash: [2, 2] },
};

type N = NodeObject<NetNode>;
type L = LinkObject<NetNode, NetLink>;

export function nodeColor(n: Pick<NetNode, "cluster" | "risk_level">, mode: ColorMode) {
  if (mode === "risk") return n.risk_level === "qizil" ? RISK_RED : RISK_GREEN;
  return CLUSTER_COLORS[Math.abs(n.cluster ?? 0) % CLUSTER_COLORS.length];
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
  const [size, setSize] = useState({ w: 600, h: 400 });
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
        ctx.fillStyle = "rgba(31,95,209,0.18)";
        ctx.fill();
      }
      drawShape(ctx, n.type, n.x, n.y, r);
      ctx.fillStyle = nodeColor(n, colorMode);
      ctx.fill();
      if (colorMode === "cluster" && n.risk_level === "qizil") {
        ctx.lineWidth = 2.5 / scale;
        ctx.strokeStyle = RISK_RED;
      } else {
        ctx.lineWidth = 1 / scale;
        ctx.strokeStyle = "#FFFFFF";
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
        ctx.fillStyle = "rgba(255,255,255,0.9)";
        ctx.fillRect(n.x - tw / 2 - 2 / scale, n.y + r + 2 / scale, tw + 4 / scale, fs + 3 / scale);
        ctx.fillStyle = "#161A21";
        ctx.fillText(label, n.x, n.y + r + 3 / scale);
      }
      ctx.globalAlpha = 1;
    },
    [radius, activeSet, selected, centerId, colorMode, labelled, active, interactive],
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
        backgroundColor="#F7F8FA"
        nodeId="id"
        nodeLabel={(n) => n.label}
        nodeCanvasObject={paint}
        nodePointerAreaPaint={area}
        linkColor={(l) => {
          const st = EDGE_STYLE[(l as NetLink).type] ?? EDGE_STYLE.contract;
          if (!activeSet) return st.color;
          const on = idOf(l.source) === active || idOf(l.target) === active;
          return on ? st.color.replace(/[\d.]+\)$/, "0.95)") : "rgba(91,100,114,0.06)";
        }}
        linkLineDash={(l) => (EDGE_STYLE[(l as NetLink).type] ?? EDGE_STYLE.contract).dash}
        linkWidth={(l) => 0.8 + Math.log2(Math.max(1, (l as NetLink).weight)) * 0.9}
        linkDirectionalArrowLength={(l) => ((l as NetLink).type === "handoff" ? 6 : 0)}
        linkDirectionalArrowRelPos={0.92}
        linkDirectionalArrowColor={() => "rgba(22,26,33,0.85)"}
        linkLabel={(l) => `${(l as NetLink).type}: ${(l as NetLink).weight}`}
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
