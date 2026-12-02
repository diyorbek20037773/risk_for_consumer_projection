import type { ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, type EdaSummary } from "../api";
import { Panel } from "../components/Panel";
import { ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDate, fmtDec, fmtInt, fmtMonth, fmtPct } from "../format";
import { getLang, uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useTheme, type ThemeColors } from "../theme";
import { useApi } from "../useApi";

const t = uz.tahlil;

function Take({ children }: { children: ReactNode }) {
  return <p className="mt-3 border-l-4 border-accent-solid pl-3 text-[15px] text-ink-2">{children}</p>;
}

function tip(c: ThemeColors) {
  return {
    contentStyle: { borderRadius: 10, borderColor: c.line, background: c.surface, color: c.ink, fontSize: 14 },
    labelStyle: { color: c.ink },
    itemStyle: { color: c.ink2 },
  };
}

/** Benchmark block titles come from the data in Uzbek; translate the recurring parts for ru/en. */
function benchTitle(s: string) {
  const l = getLang();
  if (l === "uz") return s;
  const rep: [RegExp, string][] =
    l === "ru"
      ? [[/guruhlangan 5-fold CV/, "групповая 5-кратная кросс-валидация"], [/boshqa davlatda test/, "тест на другой стране"], [/(\d+) davlat/, "стран: $1"]]
      : [[/guruhlangan 5-fold CV/, "grouped 5-fold CV"], [/boshqa davlatda test/, "test in another country"], [/(\d+) davlat/, "$1 countries"]];
  return rep.reduce((acc, [a, b]) => acc.replace(a, b), s);
}

function Volumes({ e }: { e: EdaSummary }) {
  const v = e.volumes;
  const cards = [
    { value: v.etender_deals, label: t.volDeals(fmtInt(Number(v.etender_total_on_site))) },
    { value: v.icppa_lots, label: t.volIcppa },
    { value: v.protocols, label: t.volProtocols },
    { value: v.protocol_bids, label: t.volBids },
  ];
  return (
    <section aria-label={t.volumes}>
      <div className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line lg:grid-cols-4 [&>*]:bg-surface">
        {cards.map((c) => (
          <div key={c.label} className="px-5 py-4">
            <p className="figure text-[30px] font-bold leading-tight">{fmtInt(Number(c.value))}</p>
            <p className="text-sm text-muted">{c.label}</p>
          </div>
        ))}
      </div>
      <p className="mt-2 text-sm text-muted">{t.sourcesNote}</p>
    </section>
  );
}

function Bidders({ e }: { e: EdaSummary }) {
  const { colors: c } = useTheme();
  const two = e.participants_distribution.find((x) => String(x.n) === "2");
  return (
    <Panel title={t.bidders}>
      <div className="h-[240px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={e.participants_distribution} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke={c.line} />
            <XAxis dataKey="n" tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={{ stroke: c.lineStrong }} />
            <YAxis tickFormatter={(x: number) => fmtInt(x)} tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={false} width={60} />
            <Tooltip {...tip(c)} formatter={(x: number) => [fmtInt(x), t.lotsAxis]} labelFormatter={(n) => `${t.nBidders}: ${n}`} />
            <Bar dataKey="lots" fill={c.accent} radius={[4, 4, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      {two && <Take>{t.biddersTake(fmtPct(two.share))}</Take>}
    </Panel>
  );
}

function Curve({ e }: { e: EdaSummary }) {
  const { colors: c } = useTheme();
  const two = e.competition_curve.find((x) => String(x.n) === "2");
  const many = e.competition_curve.find((x) => String(x.n).includes("+")) ?? e.competition_curve[e.competition_curve.length - 1];
  return (
    <Panel title={t.curve} note={t.curveNote}>
      <div className="h-[240px]">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={e.competition_curve} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke={c.line} />
            <XAxis dataKey="n" tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={{ stroke: c.lineStrong }} />
            <YAxis tickFormatter={(x: number) => fmtPct(x)} tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={false} width={52} />
            <Tooltip {...tip(c)} formatter={(x: number) => [fmtPct(x), t.medianDrop]} labelFormatter={(n) => `${t.nBidders}: ${n}`} />
            <Bar dataKey="median_drop" fill={c.accent} radius={[4, 4, 0, 0]} isAnimationActive={false} />
            <Line dataKey="median_drop" stroke={c.ink2} strokeWidth={2} dot={false} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      {two && many && <Take>{t.curveTake(fmtPct(two.median_drop), fmtPct(many.median_drop))}</Take>}
    </Panel>
  );
}

function Monthly({ e }: { e: EdaSummary }) {
  const { colors: c } = useTheme();
  const v = e.volumes;
  return (
    <Panel title={t.monthly}>
      <div className="h-[240px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={e.monthly_deals} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke={c.line} />
            <XAxis dataKey="month" tickFormatter={fmtMonth} tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={{ stroke: c.lineStrong }} minTickGap={24} />
            <YAxis tickFormatter={(x: number) => fmtInt(x)} tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={false} width={52} />
            <Tooltip {...tip(c)} formatter={(x: number) => [fmtInt(x), t.lotsAxis]} labelFormatter={(m: string) => fmtMonth(m)} />
            <Line dataKey="lots" stroke={c.accent} strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <Take>{t.monthlyTake(fmtDate(String(v.etender_from)), fmtDate(String(v.etender_to)))}</Take>
    </Panel>
  );
}

function ProtocolGroups({ e }: { e: EdaSummary }) {
  const { colors: c } = useTheme();
  const g = e.protocol_groups;
  const data = g.flags.map((f) => ({ ...f, label: t.flags[f.flag] ?? f.flag }));
  const G = t.groups;
  return (
    <Panel title={t.protocolTitle} note={t.protocolNote}>
      <p className="mb-2 text-sm text-muted tnum">
        {Object.entries(g.groups).map(([k, n]) => `${G[k] ?? k}: ${fmtInt(n)}`).join("; ")}
      </p>
      <div className="h-[320px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, bottom: 0, left: 8 }}>
            <CartesianGrid horizontal={false} stroke={c.line} />
            <XAxis type="number" tickFormatter={(x: number) => fmtPct(x)} tick={{ fontSize: 12, fill: c.muted }} tickLine={false} axisLine={{ stroke: c.lineStrong }} />
            <YAxis type="category" dataKey="label" width={170} tick={{ fontSize: 12, fill: c.ink2 }} tickLine={false} axisLine={false} />
            <Tooltip {...tip(c)} formatter={(x: number, name: string) => [fmtPct(x), G[name] ?? name]} />
            <Legend formatter={(name: string) => <span style={{ color: c.ink2 }}>{G[name] ?? name}</span>} />
            <Bar dataKey="random" fill={c.faint} isAnimationActive={false} />
            <Bar dataKey="suspicious" fill={c.accent} isAnimationActive={false} />
            <Bar dataKey="control" fill={c.clusters[3]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <Take>{t.protocolTake}</Take>
    </Panel>
  );
}

function SimpleTable({ rows }: { rows: Record<string, unknown>[] }) {
  if (!rows.length) return <p className="text-muted">{uz.common.noData}</p>;
  const cols = Object.keys(rows[0]);
  const fmt = (v: unknown) =>
    typeof v === "number" ? (Number.isInteger(v) ? fmtInt(v) : v < 1 ? fmtPct(v) : fmtDec(v, 2)) : v === null || v === undefined ? "—" : String(v);
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-line text-muted">
            {cols.map((k) => (
              <th key={k} scope="col" className="px-2 py-2 font-semibold">{t.cols[k] ?? k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, 10).map((r, i) => (
            <tr key={i} className="border-b border-line last:border-b-0 align-top">
              {cols.map((k) => (
                <td key={k} className={`px-2 py-2 ${typeof r[k] === "number" ? "text-right tnum" : "break-words"}`}>{fmt(r[k])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Profiles() {
  const { mask } = useMask();
  const { data, error, reload } = useApi((s) => api.edaProfiles(mask, s), `edap-${mask}`);
  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold">{t.profiles}</h2>
        <Take>{t.profilesTake}</Take>
      </div>
      {error && !data ? (
        <ErrorState error={error} onRetry={reload} />
      ) : !data ? (
        <LoadingBlock rows={4} />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          {Object.entries(data)
            .filter(([, v]) => Array.isArray(v))
            .map(([k, v]) => (
              <Panel key={k} title={t.profileTitles[k] ?? k}>
                <SimpleTable rows={v as Record<string, unknown>[]} />
              </Panel>
            ))}
        </div>
      )}
    </section>
  );
}

function External({ e }: { e: EdaSummary }) {
  const x = e.external;
  return (
    <Panel title={t.external}>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-line text-muted">
                <th scope="col" className="px-2 py-2 font-semibold">{t.country}</th>
                <th scope="col" className="px-2 py-2 text-right font-semibold">{t.rows}</th>
                <th scope="col" className="px-2 py-2 text-right font-semibold">{t.cartelShare}</th>
              </tr>
            </thead>
            <tbody>
              {x.imhof.map((r) => (
                <tr key={r.country} className="border-b border-line last:border-b-0">
                  <td className="px-2 py-2">{r.country}</td>
                  <td className="px-2 py-2 text-right tnum">{fmtInt(r.rows)}</td>
                  <td className="px-2 py-2 text-right tnum">{fmtPct(r.cartel_share)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="overflow-x-auto">
          <p className="mb-1 text-sm font-semibold text-ink-2">{t.screens}</p>
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-line text-muted">
                <th scope="col" className="px-2 py-2 font-semibold">{t.screen}</th>
                <th scope="col" className="px-2 py-2 text-right font-semibold">{t.nonCartel}</th>
                <th scope="col" className="px-2 py-2 text-right font-semibold">{t.cartel}</th>
              </tr>
            </thead>
            <tbody>
              {x.imhof_screens.map((r) => (
                <tr key={r.screen} className="border-b border-line last:border-b-0">
                  <td className="px-2 py-2 font-mono text-xs">{r.screen}</td>
                  <td className="px-2 py-2 text-right tnum">{fmtDec(r.non_cartel, 2)}</td>
                  <td className="px-2 py-2 text-right tnum">{fmtDec(r.cartel, 2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <p className="mt-3 text-sm text-muted">{t.gti(fmtInt(x.gti.rows), x.gti.countries, x.gti.cartel_cases, fmtPct(x.gti.cartel_share))}</p>
      <Take>{t.externalTake}</Take>
    </Panel>
  );
}

function Benchmark({ e }: { e: EdaSummary }) {
  const cols: [keyof EdaSummary["benchmark"][number]["rows"][number], string][] = [
    ["pr_auc", "PR-AUC"], ["roc_auc", "ROC-AUC"], ["precision", "Precision"], ["recall", "Recall"], ["f1", "F1"], ["fpr", "FPR"], ["p_at_10", "P@10%"],
  ];
  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold">{t.benchmark}</h2>
        <Take>{t.benchmarkTake}</Take>
      </div>
      <div className="grid gap-6 xl:grid-cols-2">
        {e.benchmark.map((b) => {
          const cross = b.title.includes("boshqa davlatda");
          const best = b.rows.reduce((m, r) => (r.pr_auc > m.pr_auc ? r : m), b.rows[0]);
          return (
            <Panel key={b.title} title={benchTitle(b.title)} className={cross ? "ring-2 ring-accent-solid/40" : ""} bodyClassName="p-0">
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-line text-muted">
                      <th scope="col" className="px-3 py-2 font-semibold">{t.model}</th>
                      {cols.map(([, h]) => (
                        <th key={h} scope="col" className="px-2 py-2 text-right font-semibold">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {b.rows.map((r) => {
                      const isBest = r === best;
                      return (
                        <tr key={r.model} className={`border-b border-line last:border-b-0 ${isBest ? "bg-accent-soft" : ""}`}>
                          <td className="px-3 py-2">
                            <span className={isBest ? "font-semibold text-accent" : ""}>{r.model}</span>
                            {isBest && <span className="ml-2 rounded-full bg-accent-solid px-2 py-0.5 text-xs font-semibold text-on-accent">{t.best}</span>}
                          </td>
                          {cols.map(([k, h]) => (
                            <td key={h} className="px-2 py-2 text-right tnum">{fmtDec(Number(r[k]), 3)}</td>
                          ))}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </Panel>
          );
        })}
      </div>
    </section>
  );
}

export default function Tahlil() {
  const { data: e, error, reload } = useApi((s) => api.eda(true, s), "eda");
  return (
    <div className="space-y-6">
      <div className="max-w-3xl">
        <h1 className="page-title">{t.title}</h1>
        <p className="mt-1 text-muted">{t.lead}</p>
      </div>
      {error && !e ? (
        <ErrorState error={error} onRetry={reload} />
      ) : !e ? (
        <>
          <Skeleton className="h-28 w-full" />
          <LoadingBlock rows={6} />
        </>
      ) : (
        <>
          <Volumes e={e} />
          <div className="grid gap-6 lg:grid-cols-2">
            <Bidders e={e} />
            <Curve e={e} />
          </div>
          <Monthly e={e} />
          <ProtocolGroups e={e} />
          <Profiles />
          <External e={e} />
          <Benchmark e={e} />
        </>
      )}
    </div>
  );
}
