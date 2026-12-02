import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, ApiError } from "../api";
import { ButtonLink } from "../components/Buttons";
import NetCanvas from "../components/NetCanvas";
import { Panel } from "../components/Panel";
import { RiskBadge } from "../components/Risk";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDate, fmtDec, fmtInt, fmtMoney, fmtMonth } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";
import GroupLink from "../components/GroupLink";
import { useTheme } from "../theme";
import { ShapeIcon } from "./Tarmoq";

const t = uz.profile;
const tt = uz.tarmoq;

function Stat({ label, value, tone }: { label: string; value: string; tone?: "red" }) {
  return (
    <div className="px-4 py-3">
      <p className="text-sm text-muted">{label}</p>
      <p className={`mt-0.5 figure text-2xl font-bold ${tone === "red" ? "text-risk-red-ink" : ""}`}>{value}</p>
    </div>
  );
}

/** Radar axis label wrapped onto at most two lines so long Uzbek labels are not clipped. */
function AxisTick(props: { x?: number; y?: number; payload?: { value: string }; textAnchor?: string }) {
  const { x = 0, y = 0, payload, textAnchor = "middle" } = props;
  const { colors: c } = useTheme();
  const words = String(payload?.value ?? "").split(" ");
  const lines: string[] = [];
  let cur = "";
  for (const w of words) {
    if ((cur + " " + w).trim().length > 18 && cur) {
      lines.push(cur);
      cur = w;
    } else cur = (cur + " " + w).trim();
  }
  if (cur) lines.push(cur);
  const shown = lines.slice(0, 2);
  if (lines.length > 2) shown[1] = `${shown[1]}…`;
  return (
    <text x={x} y={y} textAnchor={textAnchor as "start" | "middle" | "end"} fontSize={12} fill={c.ink2}>
      {shown.map((l, i) => (
        <tspan key={i} x={x} dy={i === 0 ? (y < 150 ? -4 : 4) : 14}>{l}</tspan>
      ))}
    </text>
  );
}

function Ego({ id, mask }: { id: string; mask: boolean }) {
  const [depth, setDepth] = useState(1);
  const { data, error, loading, reload } = useApi((s) => api.netEgo(id, depth, mask, s), `ego-${id}-${depth}-${mask}`);
  return (
    <Panel
      title={t.ego}
      note={t.egoNote}
      bodyClassName=""
      actions={
        <div className="flex rounded-md border border-line-strong bg-canvas p-0.5" role="group" aria-label={t.depth}>
          {[1, 2].map((d) => (
            <button key={d} type="button" aria-pressed={depth === d} onClick={() => setDepth(d)}
              className={`flex h-11 items-center rounded-[5px] px-4 text-[15px] font-semibold ${depth === d ? "bg-surface text-ink ring-1 ring-line-strong" : "text-muted hover:text-ink"}`}>
              {d === 1 ? t.depth1 : t.depth2}
            </button>
          ))}
        </div>
      }
    >
      <div className="relative h-[420px]">
        {error && !data ? (
          <div className="p-4"><ErrorState error={error} onRetry={reload} /></div>
        ) : !data ? (
          <div className="p-4"><LoadingBlock rows={4} /></div>
        ) : (
          <div className={`absolute inset-0 ${loading ? "opacity-60" : ""}`}>
            <NetCanvas data={data} centerId={data.center ?? id} labelTop={12} />
          </div>
        )}
      </div>
    </Panel>
  );
}

export default function Profile() {
  const { id = "" } = useParams();
  const { mask } = useMask();
  const { data: p, error, loading, reload } = useApi((s) => api.netNode(id, mask, s), `prof-${id}-${mask}`);
  const { colors: c } = useTheme();

  if (error && !p) {
    if (error instanceof ApiError && error.status === 404) {
      return <EmptyState title={t.notFound} hint={t.notFoundHint} action={<ButtonLink to="/tarmoq" variant="primary">{t.toNetwork}</ButtonLink>} />;
    }
    return <ErrorState error={error} onRetry={reload} />;
  }
  if (!p) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-9 w-1/2" />
        <Skeleton className="h-24 w-full" />
        <LoadingBlock rows={6} />
      </div>
    );
  }
  const m = p.metrics ?? {};
  const radar = (p.radar ?? []).map((r) => ({ ...r, pct: Math.round(r.value * 100) }));
  const timeline = p.timeline ?? [];
  const lots = p.last_lots ?? [];

  return (
    <div className={`space-y-6 ${loading ? "opacity-70" : ""}`}>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="flex items-center gap-2 text-sm text-muted">
            <ShapeIcon type={p.type} /> {tt.typeLabels[p.type] ?? p.type}
          </p>
          <h1 className="page-title">{p.label}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <RiskBadge level={p.risk_level} score={p.risk_score} size="lg" />
            <span className="text-sm text-muted">{tt.nodeScore}</span>
            {p.stir && <span className="text-sm text-muted tnum">{uz.common.stir} {p.stir}</span>}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <ButtonLink to="/tarmoq">{t.toNetwork}</ButtonLink>
          <GroupLink firm={p.stir || p.id} />
          {p.stir && <ButtonLink to={`/companies/${encodeURIComponent(p.stir)}`}>{t.detailed}</ButtonLink>}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-3 lg:grid-cols-6 [&>*]:bg-surface">
        <Stat label={tt.lots} value={fmtInt(m.lots)} />
        <Stat label={tt.redLots} value={fmtInt(m.red_lots)} tone={m.red_lots ? "red" : undefined} />
        <Stat label={tt.amount} value={fmtMoney(m.contract_amount)} />
        <Stat label={tt.betweenness} value={fmtDec(m.betweenness ?? p.betweenness, 4)} />
        <Stat label={tt.pagerank} value={fmtDec(m.pagerank ?? p.pagerank, 5)} />
        <Stat label={tt.clusters} value={tt.clusterN(p.cluster ?? 0)} />
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="lg:col-span-3"><Ego id={id} mask={mask} /></div>
        <Panel title={t.radar} note={t.radarNote} className="lg:col-span-2">
          {/* Axes come from the API (rule shares among this company's lots). */}
          {radar.length ? (
            <div className="h-[380px]">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={radar} outerRadius="58%" margin={{ top: 16, right: 24, bottom: 16, left: 24 }}>
                  <PolarGrid stroke={c.line} />
                  <PolarAngleAxis dataKey="axis" tick={<AxisTick />} />
                  <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 12, fill: c.faint }} tickCount={5} angle={90} />
                  <Tooltip formatter={(v: number) => [`${v}%`, t.radar]} contentStyle={{ borderRadius: 10, borderColor: c.line, background: c.surface, color: c.ink, fontSize: 14 }} labelStyle={{ color: c.ink }} itemStyle={{ color: c.ink2 }} />
                  <Radar dataKey="pct" stroke={c.accent} fill={c.accent} fillOpacity={0.18} strokeWidth={2} isAnimationActive={false} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-muted">{uz.common.noData}</p>
          )}
        </Panel>
      </div>

      <Panel title={t.timeline}>
        {timeline.length ? (
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={timeline} margin={{ top: 8, right: 12, bottom: 0, left: 8 }}>
                <CartesianGrid vertical={false} stroke={c.line} />
                <XAxis dataKey="month" tickFormatter={fmtMonth} tick={{ fontSize: 13, fill: c.muted }} tickLine={false}
                  axisLine={{ stroke: c.lineStrong }} minTickGap={24} />
                <YAxis tickFormatter={(v: number) => fmtMoney(v, false)} tick={{ fontSize: 13, fill: c.muted }} tickLine={false}
                  axisLine={false} width={72} />
                <Tooltip formatter={(v: number) => [fmtMoney(v), tt.amount]} labelFormatter={(l: string) => fmtMonth(l)}
                  contentStyle={{ borderRadius: 10, borderColor: c.line, background: c.surface, color: c.ink, fontSize: 14 }} labelStyle={{ color: c.ink }} itemStyle={{ color: c.ink2 }} />
                <Line dataKey="amount" stroke={c.accent} strokeWidth={2} dot={timeline.length < 3 ? { r: 4 } : false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <p className="text-muted">{t.noTimeline}</p>
        )}
      </Panel>

      <Panel title={t.lots} bodyClassName="">
        {lots.length === 0 ? (
          <p className="px-5 py-4 text-muted">{t.noLots}</p>
        ) : (
          <>
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full border-collapse text-left text-[15px]">
                <thead>
                  <tr className="border-b border-line text-sm text-muted">
                    <th scope="col" className="py-2.5 pl-5 pr-3 font-semibold">{uz.risk.score}</th>
                    <th scope="col" className="px-3 py-2.5 font-semibold">{uz.fields.lot}</th>
                    <th scope="col" className="px-3 py-2.5 font-semibold">{t.counterparty}</th>
                    <th scope="col" className="px-3 py-2.5 text-right font-semibold">{uz.fields.contractPrice}</th>
                    <th scope="col" className="px-3 py-2.5 pr-5 font-semibold">{uz.fields.signal}</th>
                  </tr>
                </thead>
                <tbody>
                  {lots.map((l) => (
                    <tr key={`${l.trade_id}-${l.deal_id ?? ""}`} className="border-b border-line align-top last:border-b-0">
                      <td className="py-3 pl-5 pr-3"><RiskBadge level={l.risk_level} score={l.risk_score} size="sm" /></td>
                      <td className="max-w-[320px] px-3 py-3">
                        <Link to={`/lots/${l.trade_id}${l.deal_id ? `?deal=${l.deal_id}` : ""}`} className="font-semibold text-accent tnum hover:underline">{l.lot_number}</Link>
                        <p className="line-clamp-2 text-sm text-ink-2">{l.title}</p>
                        <p className="text-sm text-faint tnum">{fmtDate(l.protocol_date)}</p>
                      </td>
                      <td className="max-w-[240px] px-3 py-3 text-sm"><p className="line-clamp-2">{l.counterparty ?? "—"}</p></td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tnum">{fmtMoney(l.contract_amount)}</td>
                      <td className="max-w-[300px] px-3 py-3 pr-5 text-sm text-ink-2"><p className="line-clamp-2">{l.top_reason || "—"}</p></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <ul className="divide-y divide-line md:hidden">
              {lots.map((l) => (
                <li key={`${l.trade_id}-${l.deal_id ?? ""}`} className="px-4 py-3">
                  <div className="flex items-center justify-between gap-3">
                    <Link to={`/lots/${l.trade_id}`} className="font-semibold text-accent tnum">{l.lot_number}</Link>
                    <RiskBadge level={l.risk_level} score={l.risk_score} size="sm" />
                  </div>
                  <p className="mt-1 line-clamp-2 text-[15px]">{l.title}</p>
                  <p className="text-sm text-muted tnum">{fmtMoney(l.contract_amount)}, {fmtDate(l.protocol_date)}</p>
                </li>
              ))}
            </ul>
          </>
        )}
      </Panel>

      {p.disclaimer && <p className="rounded-md border border-line bg-surface px-4 py-3 text-sm text-muted">{p.disclaimer}</p>}
    </div>
  );
}
