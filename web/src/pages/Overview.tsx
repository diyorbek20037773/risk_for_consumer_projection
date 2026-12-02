import { Link } from "react-router-dom";
import { lazy, Suspense } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, type Overview as OverviewData } from "../api";
import { ButtonLink } from "../components/Buttons";
import LotTable from "../components/LotTable";
import { Panel } from "../components/Panel";
import { ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDate, fmtInt, fmtMoney, fmtMonth, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";
import { useTheme } from "../theme";
import ServiceCards from "../components/ServiceCards";

function Kpi({ label, value, note, tone }: { label: string; value: string; note: string; tone?: "red" }) {
  return (
    <div className="px-5 py-5 sm:px-6">
      <p className="text-[15px] font-semibold text-ink-2">{label}</p>
      <p className={`figure mt-1 text-[38px] font-bold leading-tight ${tone === "red" ? "text-risk-red-ink" : "text-ink"}`}>
        {value}
      </p>
      <p className="text-sm text-muted">{note}</p>
    </div>
  );
}

const NetworkPreview = lazy(() => import("../components/NetworkPreview"));
const MapCard = lazy(() => import("../components/MapCard"));

function Donut({ d }: { d: OverviewData }) {
  const { colors: c } = useTheme();
  const rows = [
    { name: uz.risk.red, value: d.red_count, color: c.riskRed },
    { name: uz.risk.green, value: d.total_lots - d.red_count, color: c.riskGreen },
  ];
  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row lg:flex-col xl:flex-row">
      <div className="relative aspect-square w-full max-w-[200px] shrink">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={rows} dataKey="value" nameKey="name" innerRadius={62} outerRadius={92} startAngle={90} endAngle={-270}
              stroke="none" isAnimationActive={false}>
              {rows.map((r) => <Cell key={r.name} fill={r.color} />)}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-semibold tnum text-risk-red-ink">{fmtPct(d.red_share)}</span>
          <span className="text-sm text-muted">{uz.risk.red.toLowerCase()}</span>
        </div>
      </div>
      <ul className="w-full space-y-2 text-[15px]">
        {rows.map((r) => (
          <li key={r.name} className="flex items-center justify-between gap-3">
            <span className="inline-flex items-center gap-2"><span aria-hidden className="size-3 rounded-full" style={{ background: r.color }} />{r.name}</span>
            <span className="font-semibold tnum">{fmtInt(r.value)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function KpiBand({ d }: { d: OverviewData }) {
  return (
    <section
      aria-label={uz.overview.title}
      className="grid grid-cols-1 gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4 [&>*]:bg-surface"
    >
      <Kpi label={uz.overview.kpiTotal} value={fmtInt(d.total_lots)} note={uz.overview.kpiTotalNote(fmtInt(d.n_customers))} />
      <Kpi label={uz.overview.kpiRed} value={fmtInt(d.red_count)} note={uz.overview.kpiRedNote} tone="red" />
      <Kpi label={uz.overview.kpiRedAmount} value={fmtMoney(d.red_amount, false)} note={`so'm, ${uz.overview.kpiAmountNote}`} />
      <Kpi label={uz.overview.kpiShare} value={fmtPct(d.red_share)} note={uz.overview.kpiShareNote} />
    </section>
  );
}

interface TipProps {
  active?: boolean;
  payload?: { payload: OverviewData["by_month"][number] }[];
}

function TrendTip({ active, payload }: TipProps) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  return (
    <div className="rounded-md border border-line bg-surface px-3 py-2 text-sm shadow-[0_1px_2px_var(--color-shadow)]">
      <p className="font-semibold">{fmtMonth(p.month)}</p>
      <p className="tnum">
        <span className="text-risk-red-ink">{uz.overview.trendTooltipRed}:</span> {fmtInt(p.red)}
      </p>
      <p className="tnum text-muted">
        {uz.overview.trendTooltipTotal}: {fmtInt(p.total)}
      </p>
      <p className="tnum text-muted">
        {uz.overview.trendTooltipShare}: {fmtPct(p.red_share)}
      </p>
    </div>
  );
}

function Trend({ d }: { d: OverviewData }) {
  const { colors: c } = useTheme();
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={d.by_month} margin={{ top: 8, right: 8, bottom: 0, left: -8 }}>
          <CartesianGrid vertical={false} stroke={c.line} />
          <XAxis
            dataKey="month"
            tickFormatter={fmtMonth}
            tick={{ fontSize: 13, fill: c.muted }}
            tickLine={false}
            axisLine={{ stroke: c.lineStrong }}
            interval="preserveStartEnd"
            minTickGap={24}
          />
          <YAxis tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={false} width={44} allowDecimals={false} />
          <Tooltip content={<TrendTip />} cursor={{ fill: c.line, opacity: 0.35 }} />
          <Bar dataKey="red" fill={c.riskRed} radius={[3, 3, 0, 0]} maxBarSize={18} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function HBar({ value, max }: { value: number; max: number }) {
  return (
    <span className="block h-1.5 w-full rounded-full bg-line" aria-hidden>
      <span className="block h-full rounded-full bg-accent" style={{ width: `${max > 0 ? Math.max(2, (value / max) * 100) : 0}%` }} />
    </span>
  );
}

function Rules({ d }: { d: OverviewData }) {
  return (
    <ul className="space-y-4">
      {d.rule_hit_rates_red.map((r) => (
        <li key={r.key}>
          <div className="mb-1 flex items-baseline justify-between gap-3">
            <span className="text-[15px] text-ink">{r.label}</span>
            <span className="font-semibold tnum">{fmtPct(r.rate)}</span>
          </div>
          <HBar value={r.rate} max={1} />
        </li>
      ))}
    </ul>
  );
}

function TopCustomers({ d }: { d: OverviewData }) {
  const max = Math.max(1, ...d.top_customers.map((c) => c.red));
  return (
    <ol className="grid md:grid-cols-2 md:gap-x-px md:bg-line [&>li]:border-b [&>li]:border-line [&>li]:bg-surface">
      {d.top_customers.map((c) => (
        <li key={c.customer_stir}>
          <Link to={`/companies/${encodeURIComponent(c.customer_stir)}`} className="block px-4 py-3 hover:bg-canvas sm:px-5">
            <div className="flex items-baseline justify-between gap-4">
              <span className="line-clamp-1 text-[15px] text-ink" title={c.customer_name}>
                {c.customer_name}
              </span>
              <span className="shrink-0 tnum">
                <span className="font-semibold text-risk-red-ink">{fmtInt(c.red)}</span>
                <span className="text-muted"> / {fmtInt(c.total)}</span>
              </span>
            </div>
            <div className="mt-1.5">
              <HBar value={c.red} max={max} />
            </div>
          </Link>
        </li>
      ))}
    </ol>
  );
}

export default function Overview() {
  const { mask } = useMask();
  const { data, error, loading, reload } = useApi((s) => api.overview(mask, s), `ov-${mask}`);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title">{uz.overview.title}</h1>
        <p className="mt-1 max-w-3xl text-lg font-semibold text-ink-2">{uz.overview.purpose}</p>
        {data ? (
          <p className="mt-1 max-w-3xl text-muted">
            {uz.overview.lead(fmtDate(data.date_min), fmtDate(data.date_max))}{" "}
            <span className="ml-1 inline-flex items-center rounded-full border border-line px-2.5 py-0.5 text-xs font-semibold text-ink-2">
              {uz.overview.baseline}
            </span>
          </p>
        ) : (
          <Skeleton className="mt-2 h-5 w-80" />
        )}
      </div>

      {error && !data ? (
        <ErrorState error={error} onRetry={reload} />
      ) : !data ? (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            {Array.from({ length: 4 }, (_, i) => (
              <Skeleton key={i} className="h-32" />
            ))}
          </div>
          <LoadingBlock rows={6} />
        </>
      ) : (
        <>
          <KpiBand d={data} />

          <ServiceCards redLots={data.red_count} />

          <Panel
            title={uz.xarita.title}
            note={uz.xarita.metrics.red_share}
            bodyClassName=""
            actions={<ButtonLink to="/xarita" variant="ghost">{uz.xarita.openMap}</ButtonLink>}
          >
            <Suspense fallback={<div className="p-4"><LoadingBlock rows={3} /></div>}>
              <MapCard />
            </Suspense>
          </Panel>

          <div className="grid gap-6 lg:grid-cols-3">
            <Panel title={uz.overview.donut} note={uz.overview.donutNote}>
              <Donut d={data} />
            </Panel>
            <Panel
              title={uz.overview.network}
              note={uz.overview.networkNote}
              className="lg:col-span-2"
              bodyClassName=""
              actions={<ButtonLink to="/tarmoq" variant="ghost">{uz.overview.openNetwork}</ButtonLink>}
            >
              <div className="h-[260px]">
                <Suspense fallback={<div className="p-4"><LoadingBlock rows={3} /></div>}>
                  <NetworkPreview />
                </Suspense>
              </div>
            </Panel>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Panel title={uz.overview.trend} note={uz.overview.trendNote} className="lg:col-span-2">
              <Trend d={data} />
            </Panel>
            <Panel title={uz.overview.rules} note={uz.overview.rulesNote}>
              <Rules d={data} />
            </Panel>
          </div>

          <Panel
              title={uz.overview.topLots}
              bodyClassName=""
              actions={
                <ButtonLink to="/lots" variant="ghost">
                  {uz.overview.allRed}
                </ButtonLink>
              }
            >
              <div className={loading ? "opacity-60" : ""}>
                <LotTable items={data.top_red_lots} />
              </div>
          </Panel>
          <Panel title={uz.overview.topCustomers} note={uz.overview.topCustomersNote} bodyClassName="">
            <TopCustomers d={data} />
          </Panel>

          {data.protocol_lots > 0 && <p className="text-sm text-muted">{uz.overview.protocolNote(data.protocol_lots)}</p>}
        </>
      )}
    </div>
  );
}
