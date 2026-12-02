import { useMemo, useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, type EdgeType, type NodeType } from "../api";
import NetCanvas, { EDGE_DASH, edgeColor, type ColorMode } from "../components/NetCanvas";
import { useTheme } from "../theme";
import { RiskBadge } from "../components/Risk";
import { EmptyState, ErrorState, LoadingBlock } from "../components/States";
import { fmtDec, fmtInt, fmtMoney } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import GroupLink from "../components/GroupLink";
import { useApi } from "../useApi";

const t = uz.tarmoq;
const TYPES: NodeType[] = ["supplier", "customer", "category", "region"];
const EDGES: EdgeType[] = ["contract", "cobid", "handoff", "sells", "located"];

export function ShapeIcon({ type, color = "var(--color-muted)", size = 14 }: { type: NodeType; color?: string; size?: number }) {
  const s = size;
  const h = s / 2;
  return (
    <svg width={s} height={s} viewBox={`0 0 ${s} ${s}`} aria-hidden className="shrink-0">
      {type === "customer" && <rect x={1.5} y={1.5} width={s - 3} height={s - 3} fill={color} />}
      {type === "category" && <polygon points={`${h},1 ${s - 1},${s - 1.5} 1,${s - 1.5}`} fill={color} />}
      {type === "region" && <polygon points={`${h},0.5 ${s - 0.5},${h} ${h},${s - 0.5} 0.5,${h}`} fill={color} />}
      {type === "supplier" && <circle cx={h} cy={h} r={h - 1} fill={color} />}
    </svg>
  );
}

function EdgeIcon({ type }: { type: EdgeType }) {
  const { colors } = useTheme();
  const dash = EDGE_DASH[type];
  return (
    <svg width={28} height={10} viewBox="0 0 28 10" aria-hidden className="shrink-0">
      <line x1={1} y1={5} x2={type === "handoff" ? 21 : 27} y2={5} stroke={edgeColor(type, colors, true)} strokeWidth={2}
        strokeDasharray={dash ? dash.join(" ") : undefined} />
      {type === "handoff" && <polygon points="20,1 27,5 20,9" fill={colors.ink} />}
    </svg>
  );
}

function Check({ checked, onChange, children }: { checked: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-2.5 text-[15px]">
      <input type="checkbox" className="size-5 accent-[var(--color-accent-solid)]" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      {children}
    </label>
  );
}

function NodePanel({ id, mask, onClose }: { id: string; mask: boolean; onClose: () => void }) {
  const { colors } = useTheme();
  const { data: p, error, reload } = useApi((s) => api.netNode(id, mask, s), `nn-${id}-${mask}`);
  if (error && !p) return <div className="p-5"><ErrorState error={error} onRetry={reload} /></div>;
  if (!p) return <div className="p-5"><LoadingBlock rows={5} /></div>;
  const m = p.metrics ?? {};
  return (
    <div className="space-y-4 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="flex items-center gap-2 text-sm text-muted">
            <ShapeIcon type={p.type} /> {t.typeLabels[p.type] ?? p.type}
          </p>
          <h2 className="mt-0.5 text-lg font-semibold leading-snug">{p.label}</h2>
          {p.stir && <p className="text-sm text-muted tnum">{uz.common.stir} {p.stir}</p>}
        </div>
        <button type="button" onClick={onClose}
          className="inline-flex h-11 shrink-0 items-center rounded-md px-3 text-[15px] font-semibold text-accent hover:bg-accent-soft">
          {t.close}
        </button>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <RiskBadge level={p.risk_level} score={p.risk_score} />
        <span className="text-sm text-muted">{t.nodeScore}</span>
      </div>
      <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-md border border-line bg-line text-sm [&>div]:bg-surface [&>div]:px-3 [&>div]:py-2">
        <div><dt className="text-muted">{t.betweenness}</dt><dd className="text-lg font-semibold tnum">{fmtDec(m.betweenness ?? p.betweenness, 4)}</dd></div>
        <div><dt className="text-muted">{t.pagerank}</dt><dd className="text-lg font-semibold tnum">{fmtDec(m.pagerank ?? p.pagerank, 5)}</dd></div>
        <div><dt className="text-muted">{t.lots}</dt><dd className="text-lg font-semibold tnum">{fmtInt(m.lots)}</dd></div>
        <div><dt className="text-muted">{t.redLots}</dt><dd className={`text-lg font-semibold tnum ${m.red_lots ? "text-risk-red-ink" : ""}`}>{fmtInt(m.red_lots)}</dd></div>
        <div className="col-span-2"><dt className="text-muted">{t.amount}</dt><dd className="text-lg font-semibold tnum">{fmtMoney(m.contract_amount)}</dd></div>
      </dl>
      <Link to={`/kompaniya/${encodeURIComponent(p.id)}`}
        className="flex h-11 w-full items-center justify-center rounded-md bg-accent-solid px-4 text-[15px] font-semibold text-on-accent hover:bg-accent-solid-hover">
        {t.openProfile}
      </Link>
      <GroupLink firm={p.stir || p.id} block />
      {(p.partners ?? []).length > 0 && (
        <div>
          <h3 className="mb-1 text-[15px] font-semibold">{t.partners}</h3>
          <ul className="divide-y divide-line">
            {(p.partners ?? []).slice(0, 8).map((x) => (
              <li key={x.id} className="flex min-h-11 items-center justify-between gap-3 py-2 text-sm">
                <span className="flex min-w-0 items-center gap-2">
                  <ShapeIcon type={x.type} color={x.risk_level === "qizil" ? colors.riskRed : colors.muted} />
                  <Link to={`/kompaniya/${encodeURIComponent(x.id)}`} className="line-clamp-2 hover:text-accent">{x.label}</Link>
                </span>
                <span className="shrink-0 text-muted tnum">{t.edgeLabels[x.edge_type] ?? x.edge_type}: <span className="font-semibold text-ink">{x.weight}</span></span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {(p.nearest_clusters ?? []).length > 0 && (
        <div>
          <h3 className="mb-1 text-[15px] font-semibold">{t.nearest}</h3>
          <ul className="space-y-1 text-sm">
            {(p.nearest_clusters ?? []).map((c) => (
              <li key={c.cluster} className="flex items-center gap-2">
                <span aria-hidden className="size-3 rounded-full" style={{ background: colors.clusters[c.cluster % colors.clusters.length] }} />
                {t.clusterN(c.cluster)}: <span className="text-muted">{t.sharedLinks(c.shared_links)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default function Tarmoq() {
  const { mask } = useMask();
  const [sp, setSp] = useSearchParams();
  const types = (sp.get("types") ?? "supplier,customer,category,region").split(",").filter(Boolean) as NodeType[];
  const risks = (sp.get("risk") ?? "qizil,yashil").split(",").filter(Boolean);
  const minWeight = Number(sp.get("min_weight") ?? 1) || 1;
  const mode = (sp.get("color") as ColorMode) || "cluster";
  const [selected, setSelected] = useState<string | null>(null);

  const set = (patch: Record<string, string | null>) => {
    const n = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(patch)) (v === null ? n.delete(k) : n.set(k, v));
    setSp(n, { replace: true });
  };
  const riskParam = risks.length === 1 ? risks[0] : undefined;
  const key = `${types.join()}-${riskParam}-${minWeight}-${mask}`;
  const { data, error, loading, reload } = useApi(
    (s) =>
      types.length === 0 || risks.length === 0
        ? Promise.resolve({ nodes: [], links: [], metrics: { nodes: 0, edges: 0, clusters: 0, density: 0 } })
        : api.network({ types: types.join(","), risk: riskParam, min_weight: minWeight, limit_nodes: 300 }, mask, s),
    key,
  );
  const presentTypes = useMemo(() => new Set((data?.nodes ?? []).map((n) => n.type)), [data]);
  const presentEdges = useMemo(() => new Set((data?.links ?? []).map((l) => l.type)), [data]);
  const toggle = (list: string[], v: string, on: boolean) => (on ? [...new Set([...list, v])] : list.filter((x) => x !== v)).join(",");

  return (
    <div className="flex h-[calc(100dvh-112px)] min-h-[560px] flex-col lg:flex-row">
      {/* Left panel: filters + metrics */}
      <aside aria-label={t.filters} className="max-h-[40%] shrink-0 overflow-y-auto border-b border-line bg-surface lg:max-h-none lg:w-[300px] lg:border-b-0 lg:border-r">
        <div className="space-y-5 p-5">
          <Link to="/guruhlar" className="inline-flex min-h-11 items-center text-[15px] font-semibold text-accent hover:underline">
            {uz.guruh.openList}
          </Link>
          <div>
            <h1 className="text-xl font-semibold leading-tight">{t.title}</h1>
            <p className="mt-1 text-sm text-muted">{t.lead}</p>
          </div>
          <div className="grid grid-cols-2 gap-px overflow-hidden rounded-md border border-line bg-line [&>div]:bg-surface [&>div]:px-3 [&>div]:py-2">
            <div><p className="text-sm text-muted">{t.nodes}</p><p className="text-xl font-semibold tnum">{fmtInt(data?.metrics.nodes)}</p></div>
            <div><p className="text-sm text-muted">{t.edges}</p><p className="text-xl font-semibold tnum">{fmtInt(data?.metrics.edges)}</p></div>
            <div><p className="text-sm text-muted">{t.clusters}</p><p className="text-xl font-semibold tnum">{fmtInt(data?.metrics.clusters)}</p></div>
            <div><p className="text-sm text-muted">{t.density}</p><p className="text-xl font-semibold tnum">{fmtDec(data?.metrics.density, 4)}</p></div>
          </div>
          {data?.metrics.total_nodes ? (
            <p className="text-sm text-muted">{t.shown(fmtInt(data.metrics.nodes), fmtInt(data.metrics.total_nodes))}</p>
          ) : null}

          <fieldset>
            <legend className="mb-1 text-sm font-semibold text-ink-2">{t.risk}</legend>
            <Check checked={risks.includes("qizil")} onChange={(v) => set({ risk: toggle(risks, "qizil", v) })}>
              <span aria-hidden className="size-2.5 rounded-full bg-risk-red" />{uz.risk.red}
            </Check>
            <Check checked={risks.includes("yashil")} onChange={(v) => set({ risk: toggle(risks, "yashil", v) })}>
              <span aria-hidden className="size-2.5 rounded-full bg-risk-green" />{uz.risk.green}
            </Check>
          </fieldset>

          <fieldset>
            <legend className="mb-1 text-sm font-semibold text-ink-2">{t.types}</legend>
            {TYPES.map((ty) => (
              <Check key={ty} checked={types.includes(ty)} onChange={(v) => set({ types: toggle(types, ty, v) })}>
                <ShapeIcon type={ty} />
                {t.typeLabels[ty]}
              </Check>
            ))}
          </fieldset>

          <div>
            <label htmlFor="t-w" className="flex items-baseline justify-between text-sm font-semibold text-ink-2">
              {t.minWeight} <span className="text-[15px] text-ink tnum">{minWeight}</span>
            </label>
            <input id="t-w" type="range" min={1} max={10} step={1} value={minWeight}
              onChange={(e) => set({ min_weight: e.target.value === "1" ? null : e.target.value })}
              className="mt-2 h-11 w-full accent-[var(--color-accent-solid)]" />
          </div>

          <fieldset>
            <legend className="mb-1 text-sm font-semibold text-ink-2">{t.colorMode}</legend>
            <div className="flex rounded-md border border-line-strong bg-canvas p-0.5">
              {(["cluster", "risk"] as ColorMode[]).map((m) => (
                <button key={m} type="button" aria-pressed={mode === m} onClick={() => set({ color: m === "cluster" ? null : m })}
                  className={`flex h-11 flex-1 items-center justify-center rounded-[5px] text-[15px] font-semibold ${
                    mode === m ? "bg-surface text-ink ring-1 ring-line-strong" : "text-muted hover:text-ink"
                  }`}>
                  {m === "cluster" ? t.colorCluster : t.colorRisk}
                </button>
              ))}
            </div>
          </fieldset>

          <div className="space-y-2 border-t border-line pt-4 text-sm text-ink-2">
            <p className="font-semibold">{t.legendShapes}</p>
            <ul className="grid grid-cols-2 gap-1.5">
              {TYPES.filter((ty) => presentTypes.has(ty) || types.includes(ty)).map((ty) => (
                <li key={ty} className="flex items-center gap-2"><ShapeIcon type={ty} />{t.typeLabels[ty]}</li>
              ))}
            </ul>
            <p className="pt-2 font-semibold">{t.legendEdges}</p>
            <ul className="space-y-1.5">
              {EDGES.filter((e) => presentEdges.has(e)).map((e) => (
                <li key={e} className="flex items-center gap-2"><EdgeIcon type={e} />{t.edgeLabels[e]}</li>
              ))}
            </ul>
            {mode === "cluster" ? (
              <p className="flex items-center gap-2 pt-2">
                <span aria-hidden className="size-3.5 rounded-full border-[3px] border-risk-red bg-surface" />{t.legendRing}
              </p>
            ) : (
              <p className="flex items-center gap-3 pt-2">
                <span className="inline-flex items-center gap-1.5"><span aria-hidden className="size-3 rounded-full bg-risk-red" />{uz.risk.red}</span>
                <span className="inline-flex items-center gap-1.5"><span aria-hidden className="size-3 rounded-full bg-risk-green" />{uz.risk.green}</span>
              </p>
            )}
          </div>
        </div>
      </aside>

      {/* Graph */}
      <div className="relative min-h-0 flex-1 bg-canvas">
        {error && !data ? (
          <div className="absolute inset-0 flex items-center justify-center p-6"><ErrorState error={error} onRetry={reload} /></div>
        ) : !data ? (
          <div className="absolute inset-0 flex items-center justify-center" role="status"><span className="loader-delay text-muted">{uz.common.loading}</span></div>
        ) : data.nodes.length === 0 ? (
          <div className="absolute inset-0 flex items-center justify-center p-6">
            <EmptyState title={t.empty} hint={t.emptyHint}
              action={<button type="button" onClick={() => setSp(new URLSearchParams(), { replace: true })}
                className="inline-flex h-11 items-center rounded-md bg-accent-solid px-4 font-semibold text-on-accent hover:bg-accent-solid-hover">{t.reset}</button>} />
          </div>
        ) : (
          <div className={`absolute inset-0 ${loading ? "opacity-60" : ""}`}>
            <NetCanvas data={data} colorMode={mode} selected={selected} onSelect={setSelected} />
          </div>
        )}
      </div>

      {/* Right panel */}
      {selected && (
        <aside aria-label={t.openProfile} className="max-h-[50%] shrink-0 overflow-y-auto border-t border-line bg-surface lg:max-h-none lg:w-[360px] lg:border-l lg:border-t-0">
          <NodePanel id={selected} mask={mask} onClose={() => setSelected(null)} />
        </aside>
      )}
    </div>
  );
}
