import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { forceX, forceY } from "d3-force-3d";
import ForceGraph2D, { type ForceGraphMethods, type LinkObject, type NodeObject } from "react-force-graph-2d";
import { api, type GraphLink, type GraphNode } from "../api";
import { EmptyState, ErrorState } from "../components/States";
import { fmtInt } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";

// Community palette: deliberately avoids risk red/green (reserved for risk).
const COMMUNITY = ["#1F5FD1", "#7A5AF8", "#088AB2", "#8C6D1F", "#0B4F6C", "#4E5BA6", "#667085", "#9E77ED", "#3E4784", "#5D6B98"];
const RED = "#D64545";

type N = NodeObject<GraphNode>;
type L = LinkObject<GraphNode, GraphLink>;

function Legend() {
  return (
    <ul className="space-y-2 text-sm text-ink-2">
      <li className="flex items-center gap-2.5">
        <span aria-hidden className="flex w-12 items-end gap-1">
          <span className="size-2 rounded-full bg-faint" />
          <span className="size-3.5 rounded-full bg-faint" />
        </span>
        {uz.graph.legendSize}
      </li>
      <li className="flex items-center gap-2.5">
        <span aria-hidden className="flex w-12 gap-0.5">
          {COMMUNITY.slice(0, 4).map((c) => (
            <span key={c} className="size-2.5 rounded-full" style={{ background: c }} />
          ))}
        </span>
        {uz.graph.legendColor}
      </li>
      <li className="flex items-center gap-2.5">
        <span aria-hidden className="flex w-12">
          <span className="size-3.5 rounded-full border-[3px] border-risk-red bg-surface" />
        </span>
        {uz.graph.legendRing}
      </li>
    </ul>
  );
}

function useSize<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [size, setSize] = useState({ w: 800, h: 600 });
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => {
      const r = e.contentRect;
      setSize({ w: Math.max(200, Math.floor(r.width)), h: Math.max(240, Math.floor(r.height)) });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return { ref, ...size };
}

const radius = (n: GraphNode) => Math.min(22, 4 + Math.sqrt(Math.max(0, n.wins)) * 1.8);
const idOf = (x: L["source"]) => (typeof x === "object" && x ? String((x as N).id) : String(x));

export default function Graph() {
  const [sp, setSp] = useSearchParams();
  const { mask } = useMask();
  const tradeId = sp.get("trade_id");
  const company = sp.get("company");
  // Full network: default to repeated co-bidding (2+) so one-off pairs don't drown the picture.
  const minWeight = Number(sp.get("min_weight") ?? (tradeId || company ? 1 : 2)) || 1;
  const { data, error, loading, reload } = useApi(
    (s) => api.graph({ trade_id: tradeId, company, min_weight: minWeight }, mask, s),
    `${tradeId}-${company}-${minWeight}-${mask}`,
  );
  const [selected, setSelected] = useState<string | null>(null);
  const [hover, setHover] = useState<string | null>(null);
  const fgRef = useRef<ForceGraphMethods<N, L> | undefined>(undefined);
  const { ref: boxRef, w, h } = useSize<HTMLDivElement>();

  // Fresh object copies: the force engine mutates nodes/links in place.
  const graphData = useMemo(
    () => (data ? { nodes: data.nodes.map((n) => ({ ...n })), links: data.links.map((l) => ({ ...l })) } : { nodes: [], links: [] }),
    [data],
  );
  const labelled = useMemo(
    () => new Set([...(data?.nodes ?? [])].sort((a, b) => b.wins - a.wins).slice(0, 15).map((n) => n.id)),
    [data],
  );
  const byId = useMemo(() => new Map((data?.nodes ?? []).map((n) => [n.id, n])), [data]);
  const neighbours = useMemo(() => {
    const m = new Map<string, { id: string; weight: number; trades: number[] }[]>();
    for (const l of data?.links ?? []) {
      const a = String(l.source);
      const b = String(l.target);
      if (!m.has(a)) m.set(a, []);
      if (!m.has(b)) m.set(b, []);
      m.get(a)!.push({ id: b, weight: l.weight, trades: l.trades });
      m.get(b)!.push({ id: a, weight: l.weight, trades: l.trades });
    }
    return m;
  }, [data]);

  useEffect(() => {
    setSelected(data?.focus?.length === 1 ? data.focus[0] : null);
  }, [data]);

  // Spread disconnected groups apart and fit the view once the layout settles.
  useEffect(() => {
    const fg = fgRef.current;
    if (!fg || !data) return;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const charge = fg.d3Force("charge") as any;
    charge?.strength?.((n: GraphNode) => -60 - radius(n) * 12);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const link = fg.d3Force("link") as any;
    link?.distance?.((l: { source: GraphNode; target: GraphNode }) => 30 + radius(l.source) + radius(l.target));
    const g = data.nodes.length > 60 ? 0.05 : 0.09;
    fg.d3Force("x", forceX(0).strength(g));
    fg.d3Force("y", forceY(0).strength(g));
    fg.d3ReheatSimulation();
    const timers = [900, 2200, 4000].map((ms) => window.setTimeout(() => fg.zoomToFit(400, 60), ms));
    return () => timers.forEach((t) => window.clearTimeout(t));
  }, [data, graphData]);

  const shownGroups = useMemo(() => new Set((data?.nodes ?? []).map((n) => n.community)).size, [data]);

  const active = selected ?? hover;
  const activeSet = useMemo(() => {
    if (!active) return null;
    return new Set([active, ...(neighbours.get(active) ?? []).map((x) => x.id)]);
  }, [active, neighbours]);

  const paintNode = useCallback(
    (node: N, ctx: CanvasRenderingContext2D, scale: number) => {
      const n = node as unknown as GraphNode & { x: number; y: number };
      const r = radius(n);
      const dim = activeSet && !activeSet.has(n.id);
      ctx.globalAlpha = dim ? 0.18 : 1;
      if (n.focus || n.id === selected) {
        ctx.beginPath();
        ctx.arc(n.x, n.y, r + 6 / scale + 3, 0, 2 * Math.PI);
        ctx.fillStyle = "rgba(31,95,209,0.16)";
        ctx.fill();
      }
      ctx.beginPath();
      ctx.arc(n.x, n.y, r, 0, 2 * Math.PI);
      ctx.fillStyle = COMMUNITY[n.community % COMMUNITY.length];
      ctx.fill();
      if (n.risk) {
        ctx.lineWidth = 3 / scale;
        ctx.strokeStyle = RED;
        ctx.stroke();
      } else {
        ctx.lineWidth = 1 / scale;
        ctx.strokeStyle = "#ffffff";
        ctx.stroke();
      }
      const showLabel = scale > 2.6 || n.focus || n.id === active || (activeSet?.has(n.id) ?? false) || labelled.has(n.id);
      if (showLabel && !dim) {
        const fs = Math.max(12 / scale, 3);
        ctx.font = `600 ${fs}px Inter, system-ui, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        const label = n.name.length > 34 ? `${n.name.slice(0, 32)}…` : n.name;
        const tw = ctx.measureText(label).width;
        ctx.fillStyle = "rgba(255,255,255,0.9)";
        ctx.fillRect(n.x - tw / 2 - 2 / scale, n.y + r + 2 / scale, tw + 4 / scale, fs + 3 / scale);
        ctx.fillStyle = "#161A21";
        ctx.fillText(label, n.x, n.y + r + 3 / scale);
      }
      ctx.globalAlpha = 1;
    },
    [activeSet, active, selected, labelled],
  );

  const paintArea = useCallback((node: N, color: string, ctx: CanvasRenderingContext2D) => {
    const n = node as unknown as GraphNode & { x: number; y: number };
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(n.x, n.y, radius(n) + 3, 0, 2 * Math.PI);
    ctx.fill();
  }, []);

  const sel = selected ? byId.get(selected) : undefined;
  const setParam = (patch: Record<string, string | null>) => {
    const next = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(patch)) {
      if (v === null) next.delete(k);
      else next.set(k, v);
    }
    setSp(next, { replace: true });
  };
  const focused = !!(tradeId || company);
  const empty = data && data.nodes.length === 0;

  return (
    <div className="relative flex h-[calc(100dvh-112px)] min-h-[520px] flex-col lg:flex-row">
      <div className="flex min-h-0 flex-1 flex-col">
        {/* Title + controls */}
        <div className="border-b border-line bg-surface px-4 py-3 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
          <div className="min-w-0">
            <h1 className="text-xl font-semibold leading-tight sm:text-2xl">{uz.graph.title}</h1>
            <p className="mt-1 text-sm text-muted">
              {tradeId ? uz.graph.focusLot(tradeId) : company ? uz.graph.focusCompany : uz.graph.lead}
            </p>
            {data && (
              <p className="mt-0.5 text-sm tnum text-ink-2">
                {fmtInt(data.stats.shown_nodes)} {uz.graph.nodes}, {fmtInt(data.stats.shown_links)} {uz.graph.links},{" "}
                {fmtInt(shownGroups)} {uz.graph.groups}
              </p>
            )}
          </div>
            <div className="flex flex-wrap items-center gap-3">
              <label htmlFor="g-minw" className="text-sm font-semibold text-ink-2">
                {uz.graph.minWeight}
              </label>
              <select
                id="g-minw"
                value={minWeight}
                onChange={(e) => setParam({ min_weight: e.target.value })}
                className="h-11 rounded-md border border-line-strong bg-surface px-3 text-[15px]"
              >
                {[1, 2, 3, 5].map((v) => (
                  <option key={v} value={v}>
                    {v}+
                  </option>
                ))}
              </select>
              {focused && (
                <button
                  type="button"
                  onClick={() => setParam({ trade_id: null, company: null })}
                  className="inline-flex h-11 items-center rounded-md border border-line-strong bg-surface px-4 text-[15px] font-semibold hover:bg-canvas"
                >
                  {uz.graph.reset}
                </button>
              )}
              {tradeId && (
                <Link to={`/lots/${tradeId}`} className="inline-flex h-11 items-center px-1 text-[15px] font-semibold text-accent hover:underline">
                  {uz.graph.openLot}
                </Link>
              )}
            </div>
          </div>
            {data?.message && <p className="mt-2 rounded-md bg-accent-soft px-3 py-2 text-sm text-ink-2">{data.message}</p>}
            {data?.stats.truncated && <p className="mt-1 text-sm text-muted">{uz.graph.truncated}</p>}
        </div>

        <div className="relative min-h-0 flex-1 bg-canvas" ref={boxRef}>

        {error && !data ? (
          <div className="absolute inset-0 flex items-center justify-center p-6">
            <ErrorState error={error} onRetry={reload} />
          </div>
        ) : empty ? (
          <div className="absolute inset-0 flex items-center justify-center p-6">
            <EmptyState
              title={uz.graph.empty}
              hint={uz.graph.emptyHint}
              action={
                <Link to="/lots" className="inline-flex h-11 items-center rounded-md bg-accent px-4 font-semibold text-white hover:bg-accent-hover">
                  {uz.graph.toLots}
                </Link>
              }
            />
          </div>
        ) : !data ? (
          <div className="absolute inset-0 flex items-center justify-center" role="status">
            <span className="loader-delay text-muted">{uz.common.loading}</span>
          </div>
        ) : (
          <div className={loading ? "opacity-60" : ""}>
            <ForceGraph2D<GraphNode, GraphLink>
              ref={fgRef}
              width={w}
              height={h}
              graphData={graphData}
              backgroundColor="#F7F8FA"
              nodeId="id"
              nodeLabel={(n) => `${n.name}${n.stir && !n.masked ? ` (${n.stir})` : ""}`}
              nodeCanvasObject={paintNode}
              nodePointerAreaPaint={paintArea}
              linkColor={(l) => {
                if (!activeSet) return "rgba(91,100,114,0.35)";
                const on = activeSet.has(idOf(l.source)) && activeSet.has(idOf(l.target)) && (idOf(l.source) === active || idOf(l.target) === active);
                return on ? "rgba(31,95,209,0.75)" : "rgba(91,100,114,0.08)";
              }}
              linkWidth={(l) => 1 + Math.log2(Math.max(1, (l as GraphLink).weight)) * 1.6}
              linkLabel={(l) => `${uz.graph.lotsTogether}: ${(l as GraphLink).weight}`}
              onNodeClick={(n) => setSelected(String(n.id))}
              onNodeHover={(n) => setHover(n ? String(n.id) : null)}
              onBackgroundClick={() => setSelected(null)}
              cooldownTicks={160}
              d3AlphaDecay={0.035}
              minZoom={0.3}
              maxZoom={3}
              onEngineStop={() => fgRef.current?.zoomToFit(400, 60)}
              enableNodeDrag
            />
          </div>
        )}
        </div>
      </div>

      {/* Side panel */}
      <aside
        aria-label="Kompaniya tafsilotlari"
        className="max-h-[45%] shrink-0 overflow-y-auto border-t border-line bg-surface lg:max-h-none lg:w-[360px] lg:border-l lg:border-t-0"
      >
        {!sel ? (
          <div className="space-y-4 p-5">
            <p className="text-muted">{uz.graph.panelEmpty}</p>
            <Legend />
          </div>
        ) : (
          <div className="space-y-4 p-5">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <h2 className="text-lg font-semibold leading-snug">{sel.name}</h2>
                {sel.stir && (
                  <p className="text-sm text-muted tnum">
                    {uz.common.stir} {sel.stir}
                  </p>
                )}
                {sel.risk && (
                  <p className="mt-1 inline-flex items-center gap-1.5 text-sm font-semibold text-risk-red-ink">
                    <span aria-hidden className="size-2 rounded-full bg-risk-red" />
                    {uz.graph.redInvolved}: {fmtInt(sel.red_lots)}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                className="inline-flex h-11 shrink-0 items-center rounded-md px-3 text-[15px] font-semibold text-accent hover:bg-accent-soft"
              >
                {uz.graph.close}
              </button>
            </div>
            <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-md border border-line bg-line text-sm [&>div]:bg-surface [&>div]:px-3 [&>div]:py-2">
              <div>
                <dt className="text-muted">{uz.graph.totalWins}</dt>
                <dd className="text-lg font-semibold tnum">{fmtInt(sel.wins)}</dd>
              </div>
              <div>
                <dt className="text-muted">{uz.graph.bids}</dt>
                <dd className="text-lg font-semibold tnum">{fmtInt(sel.bids)}</dd>
              </div>
              <div>
                <dt className="text-muted">{uz.graph.protocolWins}</dt>
                <dd className="text-lg font-semibold tnum">{fmtInt(sel.protocol_wins)}</dd>
              </div>
              <div>
                <dt className="text-muted">{uz.graph.group}</dt>
                <dd className="flex items-center gap-2 text-lg font-semibold tnum">
                  <span aria-hidden className="size-3 rounded-full" style={{ background: COMMUNITY[sel.community % COMMUNITY.length] }} />
                  {sel.community + 1}
                </dd>
              </div>
            </dl>
            <Link
              to={`/companies/${encodeURIComponent(sel.id)}`}
              className="flex h-11 w-full items-center justify-center rounded-md bg-accent px-4 text-[15px] font-semibold text-white hover:bg-accent-hover"
            >
              {uz.graph.openCompany}
            </Link>
            {(neighbours.get(sel.id) ?? []).length > 0 && (
              <div>
                <h3 className="mb-1 text-[15px] font-semibold">{uz.company.coBidders}</h3>
                <ul className="divide-y divide-line">
                  {[...(neighbours.get(sel.id) ?? [])]
                    .sort((a, b) => b.weight - a.weight)
                    .slice(0, 12)
                    .map((nb) => (
                      <li key={nb.id}>
                        <button
                          type="button"
                          onClick={() => setSelected(nb.id)}
                          className="flex min-h-11 w-full items-center justify-between gap-3 py-2 text-left text-sm hover:text-accent"
                        >
                          <span className="line-clamp-2">{byId.get(nb.id)?.name ?? nb.id}</span>
                          <span className="shrink-0 text-muted tnum">
                            {uz.company.coCount}: <span className="font-semibold text-ink">{nb.weight}</span>
                          </span>
                        </button>
                      </li>
                    ))}
                </ul>
              </div>
            )}
            {sel.trades.length > 0 && (
              <div>
                <h3 className="mb-1 text-[15px] font-semibold">{uz.graph.openLots}</h3>
                <ul className="flex flex-wrap gap-2">
                  {sel.trades.slice(0, 20).map((t) => (
                    <li key={t}>
                      <Link
                        to={`/lots/${t}`}
                        className="inline-flex h-11 min-w-11 items-center justify-center rounded-md border border-line px-3 text-sm text-accent tnum hover:bg-accent-soft"
                      >
                        {t}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <div className="border-t border-line pt-4">
              <Legend />
            </div>
          </div>
        )}
      </aside>
    </div>
  );
}
