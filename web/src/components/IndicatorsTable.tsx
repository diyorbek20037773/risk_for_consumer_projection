import { api } from "../api";
import { fmtInt } from "../format";
import { uz } from "../i18n/uz";
import { useApi } from "../useApi";
import LegalRef from "./LegalRef";
import { Panel } from "./Panel";
import { ErrorState, LoadingBlock } from "./States";

/** "Xavf indikatorlari va ballari": every model-v2 indicator with its fixed points (from /api/model/indicators). */
export default function IndicatorsTable() {
  const { data, error, reload } = useApi((s) => api.indicators(s), "model-indicators");
  const t = uz.indicators;
  return (
    <Panel title={t.title} note={t.lead}>
      {error && !data ? (
        <ErrorState error={error} onRetry={reload} />
      ) : !data ? (
        <LoadingBlock rows={6} />
      ) : (
        <div className="space-y-3">
          <p className="max-w-4xl text-[15px] leading-relaxed text-ink-2">{data.rule}</p>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] border-collapse text-left text-[15px]">
              <thead>
                <tr className="border-b border-line text-sm text-muted">
                  <th scope="col" className="py-2 pr-3 font-semibold">{t.colIndicator}</th>
                  <th scope="col" className="px-3 py-2 text-right font-semibold">{t.colPoints}</th>
                  <th scope="col" className="px-3 py-2 font-semibold">{t.colRoute}</th>
                  <th scope="col" className="px-3 py-2 font-semibold">{t.colLaw}</th>
                  <th scope="col" className="px-3 py-2 font-semibold">{t.colSource}</th>
                  <th scope="col" className="py-2 pl-3 text-right font-semibold">{t.colFires}</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((r) => (
                  <tr key={r.key} className={`border-b border-line align-top last:border-b-0 ${r.observed_only ? "bg-canvas text-muted" : ""}`}>
                    <td className={`py-2.5 pr-3 font-semibold ${r.observed_only ? "text-muted" : "text-ink"}`}>{r.label}</td>
                    <td className="px-3 py-2.5 text-right tnum">
                      {r.observed_only ? (
                        <span className="whitespace-nowrap rounded-full border border-line px-2 py-0.5 text-xs font-medium">{t.observed}</span>
                      ) : (
                        <span className="font-semibold text-ink">{t.plusPoints(r.points)}</span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 text-sm">{r.route_label}</td>
                    <td className="px-3 py-2.5"><LegalRef code={r.vm653} /></td>
                    <td className="max-w-[320px] px-3 py-2.5 text-sm">{r.source || "—"}</td>
                    <td className="py-2.5 pl-3 text-right text-sm tnum">{fmtInt(r.fires)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-sm text-muted">{t.observedNote}</p>
          <p className="text-sm text-muted">{data.score_label}: {data.score_hint}</p>
        </div>
      )}
    </Panel>
  );
}
