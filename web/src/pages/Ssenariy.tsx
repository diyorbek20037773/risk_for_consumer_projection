// SYNTHETIC integration scenario (ml/synthetic_integration.py). Not real accuracy: the closed data are simulated on top
// of real lots under pseudonyms. Nothing here is ever joined to real lot cards or the qizil list.
import { useState } from "react";
import { api, ApiError, type MetricRange, type ScenarioData } from "../api";
import { Panel } from "../components/Panel";
import { EmptyState, ErrorState, LoadingBlock } from "../components/States";
import { fmtDec, fmtInt, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { useApi } from "../useApi";

const LEVELS = ["oson", "o'rta", "qiyin"] as const;
const LINK_KEYS = ["same_founder", "relative_founders", "same_ip", "same_esign", "same_phone", "einvoice_link", "customs_link",
  "official_relative"];

function SynthBadge({ big = false }: { big?: boolean }) {
  const t = uz.ssenariy;
  return big ? (
    <p role="note" className="rounded-md border-2 border-dashed border-ink-2 bg-surface-2 px-4 py-3 text-[15px] font-bold uppercase tracking-wide text-ink">
      {t.badge}
    </p>
  ) : (
    <span title={t.badge} className="ml-2 inline-flex items-center whitespace-nowrap rounded-full border border-dashed border-ink-2 px-2 py-0.5 align-middle text-[11px] font-bold tracking-wide text-ink-2">
      {t.badgeShort}
    </span>
  );
}

function Compare({ title, note, today, after }: { title: string; note: string; today: MetricRange; after: MetricRange }) {
  const t = uz.ssenariy;
  const cell = (label: string, m: MetricRange, strong: boolean) => (
    <div className="px-4 py-4 sm:px-5">
      <p className="text-sm font-semibold text-ink-2">{label}</p>
      <p className={`figure mt-1 text-[40px] font-bold leading-tight tnum ${strong ? "text-accent" : "text-ink"}`}>
        {fmtDec(m.mean, 2)}
        <SynthBadge />
      </p>
      <p className="text-sm text-muted tnum">{t.range(fmtDec(m.min, 2), fmtDec(m.max, 2))}</p>
    </div>
  );
  return (
    <Panel title={title} note={note} bodyClassName="">
      <div className="grid grid-cols-1 gap-px bg-line sm:grid-cols-2 [&>*]:bg-surface">
        {cell(t.today, today, false)}
        {cell(t.after, after, true)}
      </div>
    </Panel>
  );
}

function Sources({ d, level }: { d: ScenarioData; level: string }) {
  const t = uz.ssenariy;
  const r = d.results[level];
  const rows = LINK_KEYS.filter((k) => k in r.coef)
    .map((k) => ({ k, coef: r.coef[k], pos: r.link_rates_pos[k] ?? 0, neg: r.link_rates_neg[k] ?? 0 }))
    .sort((a, b) => b.coef - a.coef);
  const max = Math.max(1e-9, ...rows.map((x) => x.coef));
  return (
    <Panel title={<>{t.sourcesTitle}<SynthBadge /></>} note={t.sourcesNote}>
      <ul className="space-y-4">
        {rows.map((x) => (
          <li key={x.k}>
            <div className="mb-1 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-0.5">
              <span className="text-[15px] font-semibold text-ink">{t.links[x.k] ?? x.k}</span>
              <span className="text-sm text-muted tnum">
                {t.coef}: <span className="font-semibold text-ink">{fmtDec(x.coef, 2)}</span> · {t.inGroups}: {fmtPct(x.pos)} · {t.inInnocent}: {fmtPct(x.neg)}
                <SynthBadge />
              </span>
            </div>
            <span className="block h-2 w-full rounded-full bg-line" aria-hidden>
              <span className="block h-full rounded-full bg-accent-solid" style={{ width: `${Math.max(2, (Math.max(0, x.coef) / max) * 100)}%` }} />
            </span>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

export default function Ssenariy() {
  const t = uz.ssenariy;
  const { data, error, reload } = useApi((s) => api.scenario(s), "scenario-integration");
  const [level, setLevel] = useState<string>("o'rta");

  return (
    <div className="space-y-6">
      <SynthBadge big />
      <div className="max-w-3xl">
        <h1 className="page-title">{t.title}</h1>
        <p className="mt-2 text-[17px] text-ink-2">{t.lead}</p>
      </div>

      {error && !data ? (
        error instanceof ApiError && error.status === 404 ? <EmptyState title={t.empty} /> : <ErrorState error={error} onRetry={reload} />
      ) : !data ? (
        <LoadingBlock rows={6} />
      ) : !data.results[level] ? (
        <EmptyState title={t.empty} />
      ) : (
        <>
          <fieldset>
            <legend className="mb-2 text-sm font-semibold text-ink-2">{t.level}</legend>
            <div className="inline-flex flex-wrap gap-1 rounded-md border border-line bg-surface p-1">
              {LEVELS.filter((l) => l in data.results).map((l) => (
                <button
                  key={l}
                  type="button"
                  aria-pressed={level === l}
                  onClick={() => setLevel(l)}
                  className={`h-11 min-w-24 rounded px-4 text-[15px] font-semibold ${
                    level === l ? "bg-accent-solid text-on-accent" : "text-ink-2 hover:bg-surface-hover"
                  }`}
                >
                  {t.levels[l] ?? l}
                </button>
              ))}
            </div>
          </fieldset>

          <div className="grid gap-6 lg:grid-cols-2">
            <Compare
              title={t.prAuc}
              note={t.prAucNote(fmtDec(data.results[level].base_rate, 2))}
              today={data.results[level].faqat_ochiq_data.pr_auc}
              after={data.results[level].integratsiya_bilan.pr_auc}
            />
            <Compare
              title={t.recall(fmtPct(data.k_share))}
              note={t.howK(fmtPct(data.k_share))}
              today={data.results[level].faqat_ochiq_data.recall_at_k}
              after={data.results[level].integratsiya_bilan.recall_at_k}
            />
          </div>

          <Sources d={data} level={level} />

          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title={t.vmTitle}>
              <p className="text-[15px] leading-relaxed">{t.vmText}</p>
            </Panel>
            <Panel title={t.meaningTitle}>
              <ul className="list-disc space-y-2 pl-5 text-[15px] leading-relaxed">
                {t.meaning.map((m) => <li key={m}>{m}</li>)}
              </ul>
            </Panel>
          </div>

          <Panel title={t.howTitle}>
            <ul className="list-disc space-y-2 pl-5 text-[15px] leading-relaxed">
              <li>{t.howBase(fmtInt(data.n_lots))}</li>
              <li>{t.howRates(fmtPct(data.rate_a), fmtPct(data.rate_b))}</li>
              <li>{t.howModel(data.seeds?.length ?? 0)}</li>
              <li>{t.howK(fmtPct(data.k_share))}</li>
              <li>{t.howPseudo}</li>
            </ul>
          </Panel>

          <SynthBadge big />
        </>
      )}
    </div>
  );
}
