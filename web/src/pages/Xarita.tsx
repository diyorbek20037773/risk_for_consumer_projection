import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { api, type RegionsResp } from "../api";
import { ButtonLink } from "../components/Buttons";
import { Panel } from "../components/Panel";
import { ErrorState, LoadingBlock, Skeleton } from "../components/States";
import UzMap, { type DistrictDatum, type RegionDatum } from "../components/UzMap";
import { fmtInt, fmtMoney, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { useApi } from "../useApi";

const t = uz.xarita;
export type Metric = "red_share" | "red" | "total" | "amount";
const METRICS: Metric[] = ["red_share", "red", "total", "amount"];

export function regionData(r: RegionsResp, metric: Metric): Record<string, RegionDatum> {
  const out: Record<string, RegionDatum> = {};
  for (const [code, x] of Object.entries(r.regions)) {
    const value = metric === "red_share" ? x.red_share : metric === "red" ? x.red : metric === "total" ? x.total : x.amount;
    const label =
      metric === "red_share" ? `${fmtPct(x.red_share)} (${fmtInt(x.red)} ${t.redUnit} / ${fmtInt(x.total)} ${t.lotsUnit})`
        : metric === "red" ? `${fmtInt(x.red)} ${t.redUnit}`
          : metric === "total" ? `${fmtInt(x.total)} ${t.lotsUnit}`
            : fmtMoney(x.amount);
    out[code] = { name: x.name, value, label };
  }
  return out;
}

export default function Xarita() {
  const [sp, setSp] = useSearchParams();
  const metric = (sp.get("metric") as Metric) || "red_share";
  const selected = sp.get("region");
  const { data, error, reload } = useApi((s) => api.regions(s), "regions");
  const dist = useApi((s) => (selected ? api.districts(selected, s) : Promise.resolve(null)), `dist-${selected}`);
  const set = (patch: Record<string, string | null>) => {
    const n = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(patch)) (v ? n.set(k, v) : n.delete(k));
    setSp(n, { replace: true });
  };
  const regions = useMemo(() => (data ? regionData(data, metric) : {}), [data, metric]);
  const districts: DistrictDatum[] = useMemo(
    () => (dist.data?.districts ?? []).map((d) => ({ district: d.district, lat: d.lat, lng: d.lng, value: d.lots, label: `${fmtInt(d.lots)} ${t.lotsUnit}` })),
    [dist.data],
  );
  const ranked = useMemo(
    () => Object.entries(regions).sort((a, b) => b[1].value - a[1].value),
    [regions],
  );
  const max = ranked.length ? ranked[0][1].value || 1 : 1;
  const risky = metric === "red_share" || metric === "red";

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-3xl">
          <h1 className="page-title">{t.title}</h1>
          <p className="mt-1 text-muted">{t.lead}</p>
        </div>
        <div>
          <label htmlFor="x-metric" className="mb-1 block text-sm font-semibold text-ink-2">{t.metric}</label>
          <select id="x-metric" value={metric} onChange={(e) => set({ metric: e.target.value === "red_share" ? null : e.target.value })}
            className="h-11 w-64 max-w-full rounded-md border border-line-strong px-3 text-[15px]">
            {METRICS.map((m) => <option key={m} value={m}>{t.metrics[m]}</option>)}
          </select>
          <p className="mt-1 text-xs text-muted">{t.note}</p>
        </div>
      </div>

      {error && !data ? (
        <ErrorState error={error} onRetry={reload} />
      ) : !data ? (
        <>
          <Skeleton className="h-[420px] w-full" />
          <LoadingBlock rows={4} />
        </>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
          <div className="min-w-0 space-y-3">
            <UzMap regions={regions} districts={districts} selected={selected} tone={risky ? "risk" : "neutral"}
              onSelect={(code) => set({ region: code })} height={460} />
            <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-muted">
              <span>{t.coverage(fmtPct(data.coverage))} {t.unmapped(fmtInt(data.unmapped.total))}</span>
              <span className="inline-flex items-center gap-2" aria-hidden>
                {t.legendLow}
                <span className={`h-2 w-24 rounded-full ${risky ? "bg-gradient-to-r from-risk-red-soft to-risk-red" : "bg-gradient-to-r from-accent-soft to-accent-solid"}`} />
                {t.legendHigh}
              </span>
            </div>
            {selected && (
              <div className="flex flex-wrap gap-2">
                <ButtonLink to={`/lots?level=all&region=${encodeURIComponent(selected)}`} variant="primary">{t.openLots}</ButtonLink>
                <button type="button" onClick={() => set({ region: null })}
                  className="inline-flex h-11 items-center rounded-md border border-line-strong px-4 font-semibold hover:bg-surface-hover">
                  {t.clear}
                </button>
              </div>
            )}
          </div>
          <div className="space-y-6">
            <Panel title={t.ranking} note={t.metrics[metric]} bodyClassName="">
              <ol className="divide-y divide-line">
                {ranked.map(([code, r], i) => (
                  <li key={code}>
                    <button type="button" onClick={() => set({ region: selected === code ? null : code })}
                      aria-pressed={selected === code}
                      className={`block w-full px-4 py-2.5 text-left hover:bg-surface-hover ${selected === code ? "bg-accent-soft" : ""}`}>
                      <span className="flex items-baseline justify-between gap-3">
                        <span className="text-[15px]"><span className="mr-2 text-muted tnum">{i + 1}.</span>{r.name}</span>
                        <span className="shrink-0 text-sm font-semibold tnum">{r.label.split(" (")[0]}</span>
                      </span>
                      <span className="mt-1.5 block h-1.5 w-full rounded-full bg-line" aria-hidden>
                        <span className={`block h-full rounded-full ${risky ? "bg-risk-red" : "bg-accent-solid"}`}
                          style={{ width: `${Math.max(2, (r.value / max) * 100)}%` }} />
                      </span>
                    </button>
                  </li>
                ))}
              </ol>
            </Panel>
            {selected && (
              <Panel title={t.districts} note={t.districtsNote} bodyClassName="">
                {dist.data ? (
                  <ul className="max-h-[320px] divide-y divide-line overflow-y-auto">
                    {[...dist.data.districts].sort((a, b) => b.lots - a.lots).map((d) => (
                      <li key={d.key} className="flex items-baseline justify-between gap-3 px-4 py-2 text-sm">
                        <span>{d.district}</span><span className="tnum">{fmtInt(d.lots)}</span>
                      </li>
                    ))}
                    {dist.data.unmatched.map((d) => (
                      <li key={d.district} className="flex items-baseline justify-between gap-3 px-4 py-2 text-sm text-muted">
                        <span>{d.district}</span><span className="tnum">{fmtInt(d.lots)}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="p-4"><LoadingBlock rows={3} /></div>
                )}
              </Panel>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
