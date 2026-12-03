// "Loyiha holati (MVP)": the whole project on one page for the jury (interim review). Every number comes from
// GET /api/status (scripts/make_status.py); nothing here is hardcoded. Cell values stay Uzbek; headings/labels are i18n.
import { useMemo, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, ApiError, type ProjectStatus, type StatusKpi, type StatusModel } from "../api";
import { Panel } from "../components/Panel";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDate, fmtDateTime, fmtDec, fmtInt } from "../format";
import { uz } from "../i18n/uz";
import { useTheme, type ThemeColors } from "../theme";
import { useApi } from "../useApi";

const t = uz.holat;
const REPO = "https://github.com/diyorbek20037773/risk_for_consumer_projection";
const DOC = (p: string) => `${REPO}/blob/main/${p}`;

/* ---------------------------------------------------------------- formatting helpers */
/** Value already in percent (e.g. 4.7) → "4,7%"; 0 decimals at ≥ 10%. */
function pct(v: number | null | undefined): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${Math.abs(v) < 10 ? fmtDec(v, 1) : fmtInt(v)}%`;
}
const metric = (v: number | null | undefined) => fmtDec(v, 3);
const num = (v: unknown) => (typeof v === "number" ? fmtInt(v) : v === null || v === undefined ? "—" : String(v));
/** Leading integer of "1 — eng yuqori" → 1 (unknown → 99, sorted last). */
const prio = (s: string) => {
  const m = /^\s*(\d+)/.exec(s);
  return m ? Number(m[1]) : 99;
};

function tip(c: ThemeColors) {
  return {
    contentStyle: { borderRadius: 10, borderColor: c.line, background: c.surface, color: c.ink, fontSize: 14 },
    labelStyle: { color: c.ink },
    itemStyle: { color: c.ink2 },
  };
}

/* ---------------------------------------------------------------- building blocks */
const SECTIONS = ["pipe", "sources", "eda", "feats", "splits", "models", "placebo", "thresholds", "validation", "synthetic", "todo", "team"] as const;
type SecKey = (typeof SECTIONS)[number];
const secTitle = (k: SecKey) => (t[k] as unknown as { title: string }).title;

function Sec({ id, n, title, intro, children }: { id: SecKey; n: number; title: string; intro?: ReactNode; children: ReactNode }) {
  return (
    <section id={`holat-${id}`} aria-labelledby={`holat-${id}-h`} className="scroll-mt-32 space-y-4">
      <div className="max-w-4xl">
        <h2 id={`holat-${id}-h`} className="flex items-baseline gap-3 text-2xl font-bold text-ink">
          <span aria-hidden className="figure flex size-9 shrink-0 items-center justify-center self-center rounded-full bg-accent-soft text-base text-accent tnum">
            {n}
          </span>
          <span>{title}</span>
        </h2>
        {intro && <p className="mt-2 text-[17px] leading-relaxed text-ink-2">{intro}</p>}
      </div>
      {children}
    </section>
  );
}

function Take({ children }: { children: ReactNode }) {
  return <p className="mt-3 border-l-4 border-accent-solid pl-3 text-[15px] text-ink-2">{children}</p>;
}

interface Col<R> {
  key: string;
  label: string;
  right?: boolean;
  render?: (r: R) => ReactNode;
  className?: string;
}

/** Plain bordered table inside its own horizontal scroll container (no page-level horizontal scroll). */
function Table<R>({ cols, rows, rowClass, caption }: { cols: Col<R>[]; rows: R[]; rowClass?: (r: R, i: number) => string; caption?: string }) {
  if (!rows.length) return <EmptyState title={uz.common.noData} />;
  return (
    <div className="overflow-x-auto rounded-lg border border-line bg-surface">
      <table className="w-full border-collapse text-left text-[15px]">
        {caption && <caption className="sr-only">{caption}</caption>}
        <thead>
          <tr className="border-b border-line bg-surface-2 text-sm text-muted">
            {cols.map((c) => (
              <th key={c.key} scope="col" className={`px-3 py-2.5 font-semibold ${c.right ? "text-right" : ""}`}>{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className={`border-b border-line align-top last:border-b-0 ${rowClass?.(r, i) ?? ""}`}>
              {cols.map((c) => (
                <td key={c.key} className={`px-3 py-2.5 ${c.right ? "whitespace-nowrap text-right tnum" : "min-w-[8rem] break-words"} ${c.className ?? ""}`}>
                  {c.render ? c.render(r) : num((r as Record<string, unknown>)[c.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Seg<T extends string>({ legend, value, options, onChange, label }: {
  legend: string;
  value: T;
  options: T[];
  onChange: (v: T) => void;
  label?: (v: T) => string;
}) {
  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-semibold text-ink-2">{legend}</legend>
      <div className="inline-flex flex-wrap gap-1 rounded-md border border-line bg-surface p-1">
        {options.map((o) => (
          <button
            key={o}
            type="button"
            aria-pressed={value === o}
            onClick={() => onChange(o)}
            className={`min-h-11 rounded px-3 text-[15px] font-semibold ${value === o ? "bg-accent-solid text-on-accent" : "text-ink-2 hover:bg-surface-hover"}`}
          >
            {label ? label(o) : o}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

function Tag({ children, tone = "accent" }: { children: ReactNode; tone?: "accent" | "muted" }) {
  return (
    <span className={`ml-2 inline-flex whitespace-nowrap rounded-full px-2 py-0.5 align-middle text-xs font-semibold ${
      tone === "accent" ? "bg-accent-solid text-on-accent" : "border border-line-strong text-muted"
    }`}>
      {children}
    </span>
  );
}

function SynthBadge() {
  return (
    <p role="note" className="inline-block rounded-md border-2 border-dashed border-ink-2 bg-surface-2 px-4 py-2 text-[15px] font-bold uppercase tracking-wide text-ink">
      {t.synthetic.badge}
    </p>
  );
}

/* ---------------------------------------------------------------- 1. hero + KPI */
function Hero({ k }: { k: StatusKpi | undefined }) {
  const K = t.kpi;
  const cards: { label: string; value: string; sub?: string; gold?: boolean }[] = k
    ? [
        { label: K.lots, value: fmtInt(k.lots_total), sub: K.period(fmtDate(k.date_from), fmtDate(k.date_to)) },
        { label: K.red, value: fmtInt(k.red_total), sub: K.redSub(pct(k.red_share)), gold: true },
        { label: K.pre, value: fmtInt(k.pre_contract_total), sub: K.preSub(fmtInt(k.pre_contract_red)) },
        { label: K.capacity, value: fmtInt(k.capacity_per_day), sub: K.capacitySub },
        { label: K.protocols, value: fmtInt(k.protocols_total), sub: K.protocolsSub(fmtInt(k.protocol_bids)) },
        { label: K.icppa, value: fmtInt(k.icppa_lots) },
        { label: K.registry, value: fmtInt(k.registry_firms) },
        {
          label: K.maxScore,
          value: `${fmtInt(k.max_score)} / 100`,
          sub: k.indicators_scored !== undefined && k.indicators_total !== undefined
            ? K.maxScoreSub(fmtInt(k.indicators_scored), fmtInt(k.indicators_total)) : undefined,
        },
      ]
    : [];
  return (
    <div className="space-y-5">
      <div className="max-w-4xl">
        <h1 className="page-title">{t.title}</h1>
        <p className="mt-3 text-xl font-semibold leading-snug text-ink">{t.purpose}</p>
        <p className="mt-2 text-[17px] text-ink-2">{t.lead}</p>
      </div>
      {cards.length > 0 && (
        <div className="grid grid-cols-1 gap-px overflow-hidden rounded-lg border border-line bg-line min-[420px]:grid-cols-2 lg:grid-cols-4 [&>*]:bg-surface">
          {cards.map((c) => (
            <div key={c.label} className={`px-5 py-4 ${c.gold ? "border-l-4 border-l-gold" : ""}`}>
              <p className="text-sm font-semibold text-ink-2">{c.label}</p>
              <p className="figure mt-1 text-[34px] font-bold leading-tight tnum">{c.value}</p>
              {c.sub && <p className="mt-0.5 text-sm text-muted">{c.sub}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Toc() {
  return (
    <nav aria-label={t.toc}>
      <ol className="flex flex-wrap gap-2">
        {SECTIONS.map((k, i) => (
          <li key={k}>
            <a href={`#holat-${k}`} className="inline-flex min-h-11 items-center rounded-full border border-line bg-surface px-3 text-sm font-semibold text-ink-2 hover:border-accent hover:text-accent">
              <span className="mr-1.5 text-muted tnum">{i + 2}.</span>{secTitle(k)}
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}

/* ---------------------------------------------------------------- 2. pipeline */
function Pipeline() {
  const P = t.pipe;
  return (
    <Sec id="pipe" n={2} title={P.title}>
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title={P.problemTitle}><p className="text-[17px] leading-relaxed">{P.problem}</p></Panel>
        <Panel title={P.solutionTitle}><p className="text-[17px] leading-relaxed">{P.solution}</p></Panel>
      </div>
      <Panel title={P.howTitle}>
        <ol className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {P.steps.map((s, i) => (
            <li key={s.title} className={`flex gap-3 rounded-md border p-4 ${i === 4 ? "border-accent bg-accent-soft" : "border-line bg-canvas"}`}>
              <span aria-hidden className="figure flex size-9 shrink-0 items-center justify-center rounded-full bg-accent-solid text-base font-bold text-on-accent tnum">
                {i + 1}
              </span>
              <div className="min-w-0">
                <p className="text-[17px] font-semibold text-ink">{s.title}</p>
                <p className="mt-1 text-[15px] leading-relaxed text-ink-2">{s.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </Panel>
    </Sec>
  );
}

/* ---------------------------------------------------------------- 3. sources */
function Sources({ d }: { d: ProjectStatus }) {
  const C = t.sources.cols;
  return (
    <Sec id="sources" n={3} title={t.sources.title} intro={t.sources.intro}>
      <Table
        caption={t.sources.title}
        rows={d.sources}
        rowClass={(r) => (r.turi.toUpperCase().includes("SINTETIK") ? "bg-surface-2" : "")}
        cols={[
          { key: "manba", label: C.manba, render: (r) => <span className="font-semibold">{r.manba}</span> },
          { key: "nima", label: C.nima, className: "min-w-[14rem]" },
          { key: "qatorlar", label: C.qatorlar, right: true },
          { key: "davr", label: C.davr },
          { key: "turi", label: C.turi, render: (r) => (r.turi.toUpperCase().includes("SINTETIK")
            ? <span className="rounded border border-dashed border-ink-2 px-1.5 py-0.5 text-sm font-bold">{r.turi}</span> : r.turi) },
          { key: "holat", label: C.holat },
        ]}
      />
    </Sec>
  );
}

/* ---------------------------------------------------------------- 4. EDA */
function Eda({ d }: { d: ProjectStatus }) {
  const { colors: c } = useTheme();
  const E = t.eda;
  const rows = d.competition;
  const two = rows.find((r) => r.ishtirokchilar === "2");
  const many = rows.find((r) => r.ishtirokchilar.includes("+")) ?? rows[rows.length - 1];
  const chart = (key: "ulush" | "narx_pasayishi_mediana", label: string) => (
    <div className="h-[260px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke={c.line} />
          <XAxis dataKey="ishtirokchilar" tick={{ fontSize: 14, fill: c.muted }} tickLine={false} axisLine={{ stroke: c.lineStrong }} />
          <YAxis tickFormatter={(x: number) => pct(x)} tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={false} width={52} />
          <Tooltip
            {...tip(c)}
            formatter={(x: number, _n, p) => [key === "ulush" ? `${pct(x)} (${fmtInt((p.payload as { lotlar: number }).lotlar)} ${E.lots.toLowerCase()})` : pct(x), label]}
            labelFormatter={(n) => `${E.bidders}: ${n}`}
          />
          <Bar dataKey={key} fill={c.accent} radius={[4, 4, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
  return (
    <Sec id="eda" n={4} title={E.title} intro={E.intro}>
      {rows.length === 0 ? (
        <EmptyState title={uz.common.noData} />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <Panel title={E.shareTitle}>
            {chart("ulush", E.share)}
            {two && <Take>{E.shareTake(pct(two.ulush))}</Take>}
          </Panel>
          <Panel title={E.dropTitle}>
            {chart("narx_pasayishi_mediana", E.drop)}
            {two && many && <Take>{E.dropTake(pct(two.narx_pasayishi_mediana), pct(many.narx_pasayishi_mediana))}</Take>}
          </Panel>
        </div>
      )}
      <Panel title={E.featTitle}>
        <ul className="grid gap-3 md:grid-cols-3">
          {E.feat.map((f) => (
            <li key={f.name} className="rounded-md border border-line bg-canvas p-4">
              <p className="text-[17px] font-semibold">{f.name}</p>
              <p className="mt-1 text-[15px] leading-relaxed text-ink-2">{f.text}</p>
            </li>
          ))}
        </ul>
        <Take>{E.history}</Take>
      </Panel>
    </Sec>
  );
}

/* ---------------------------------------------------------------- 5. features */
function Features({ d }: { d: ProjectStatus }) {
  const { colors: c } = useTheme();
  const F = t.feats;
  const C = F.cols;
  const observed = (h: string) => h.trim().toLowerCase() === "kuzatuvda";
  const scored = d.indicators.filter((r) => r.ball > 0).sort((a, b) => b.ball - a.ball);
  return (
    <Sec id="feats" n={5} title={F.title} intro={F.intro}>
      <p className="text-[15px] font-semibold text-ink-2">{F.scored(fmtInt(scored.length), fmtInt(d.indicators.length))}</p>
      <div className="space-y-4">
        <Table
          caption={F.title}
          rows={d.indicators}
          rowClass={(r) => (observed(r.holat) ? "opacity-55" : "")}
          cols={[
            { key: "indikator", label: C.indikator, render: (r) => <span className="font-mono text-sm">{r.indikator}</span> },
            { key: "yonalish", label: C.yonalish },
            { key: "og_irlik_usuli", label: C.og_irlik_usuli },
            { key: "yonishlar", label: C.yonishlar, right: true },
            { key: "buyurtmachilar", label: C.buyurtmachilar, right: true },
            { key: "og_irlik", label: C.og_irlik, right: true, render: (r) => fmtDec(r.og_irlik, 2) },
            { key: "ball", label: C.ball, right: true, render: (r) => <span className="font-semibold">{fmtInt(r.ball)}</span> },
            { key: "holat", label: C.holat, render: (r) => (observed(r.holat) ? <span className="italic text-muted">{r.holat}</span> : r.holat) },
          ]}
        />
        <Panel title={F.chart}>
          {scored.length === 0 ? (
            <p className="text-muted">{uz.common.noData}</p>
          ) : (
            <div className="max-w-4xl" style={{ height: Math.max(200, scored.length * 30 + 30) }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={scored} layout="vertical" margin={{ top: 4, right: 24, bottom: 0, left: 4 }}>
                  <CartesianGrid horizontal={false} stroke={c.line} />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={{ stroke: c.lineStrong }} />
                  <YAxis type="category" dataKey="indikator" width={170} tick={{ fontSize: 12, fill: c.ink2 }} tickLine={false} axisLine={false} interval={0} />
                  <Tooltip {...tip(c)} formatter={(x: number) => [fmtInt(x), C.ball]} />
                  <Bar dataKey="ball" fill={c.accent} radius={[0, 4, 4, 0]} isAnimationActive={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Panel>
      </div>
    </Sec>
  );
}

/* ---------------------------------------------------------------- 6. splits */
function Splits({ d }: { d: ProjectStatus }) {
  const C = t.splits.cols;
  return (
    <Sec id="splits" n={6} title={t.splits.title} intro={t.splits.intro}>
      <Table
        caption={t.splits.title}
        rows={d.splits}
        cols={[
          { key: "bosqich", label: C.bosqich, render: (r) => <span className="font-semibold">{r.bosqich}</span> },
          { key: "label_y", label: C.label_y },
          { key: "qatorlar", label: C.qatorlar, right: true, render: (r) => (r.qatorlar ? fmtInt(r.qatorlar) : "—") },
          { key: "bolinish", label: C.bolinish, className: "min-w-[14rem]" },
          { key: "maqsad", label: C.maqsad },
        ]}
      />
    </Sec>
  );
}

/* ---------------------------------------------------------------- 7. models */
const isRule = (m: string) => m.toLowerCase().startsWith("rule");
const isIF = (m: string) => m.toLowerCase().includes("isolationforest");

function Models({ d }: { d: ProjectStatus }) {
  const { colors: c } = useTheme();
  const M = t.models;
  const C = M.cols;
  const toplams = useMemo(() => Array.from(new Set(d.models.map((m) => m.toplam))), [d.models]);
  const sinovs = useMemo(() => Array.from(new Set(d.models.map((m) => m.sinov))), [d.models]);
  const [toplam, setToplam] = useState<string>(toplams[0] ?? "");
  const [sinov, setSinov] = useState<string>(sinovs[0] ?? "");
  const rows = d.models.filter((m) => m.toplam === toplam && m.sinov === sinov);
  const best = rows.reduce<StatusModel | null>((b, r) => ((r.pr_auc ?? -1) > (b?.pr_auc ?? -1) ? r : b), null);
  const chance = rows.find((r) => typeof r.tasodifiy === "number")?.tasodifiy ?? null;

  // "ML within one country": best PR-AUC of the first dataset under the first (in-country CV) test.
  const inCountry = d.models.filter((m) => m.toplam === toplams[0] && m.sinov === sinovs[0] && !isRule(m.model) && !isIF(m.model));
  const mlBest = inCountry.reduce((b, r) => Math.max(b, r.pr_auc ?? 0), 0);

  const metricCols: Col<StatusModel>[] = (["pr_auc", "roc_auc", "precision", "recall", "f1", "fpr", "precision_at_10"] as const).map((k) => ({
    key: k,
    label: C[k],
    right: true,
    render: (r: StatusModel) => metric(r[k]),
  }));
  const chartData = rows.map((r) => ({ model: r.model, pr_auc: r.pr_auc ?? 0 }));
  const colour = (m: string) => (isIF(m) ? c.faint : isRule(m) ? c.clusters[3] : c.accent);

  return (
    <Sec id="models" n={7} title={M.title} intro={M.intro}>
      <Panel title={M.messagesTitle}>
        <ul className="space-y-2 text-[17px] leading-relaxed">
          {mlBest > 0 && <li className="flex gap-2"><span aria-hidden className="text-accent">●</span><span>{M.msgMl(fmtDec(mlBest, 2))}</span></li>}
          <li className="flex gap-2"><span aria-hidden className="text-accent">●</span><span>{M.msgIf}</span></li>
          <li className="flex gap-2"><span aria-hidden className="text-accent">●</span><span>{M.msgPu}</span></li>
        </ul>
      </Panel>

      {d.models.length === 0 ? (
        <EmptyState title={uz.common.noData} />
      ) : (
        <>
          <div className="flex flex-wrap gap-4">
            <Seg legend={M.toplam} value={toplam} options={toplams} onChange={setToplam} />
            <Seg legend={M.sinov} value={sinov} options={sinovs} onChange={setSinov} />
          </div>
          <p className="text-sm text-muted">{M.toplamNote}</p>
          <div className="space-y-4">
            <Table
              caption={`${M.title}: ${toplam} — ${sinov}`}
              rows={rows}
              rowClass={(r) => (r === best ? "bg-accent-soft" : isIF(r.model) ? "opacity-60" : "")}
              cols={[
                {
                  key: "model",
                  label: C.model,
                  render: (r) => (
                    <span className="whitespace-nowrap">
                      <span className={r === best ? "font-semibold text-accent" : ""}>{r.model}</span>
                      {r === best && <Tag>{M.best}</Tag>}
                      {isIF(r.model) && <Tag tone="muted">{M.removed}</Tag>}
                      {isRule(r.model) && r !== best && <Tag tone="muted">{M.rule}</Tag>}
                    </span>
                  ),
                },
                ...metricCols,
              ]}
            />
            <Panel title={M.chart} note={`${toplam} — ${sinov}`}>
              <div className="h-[300px] max-w-4xl">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ top: 4, right: 24, bottom: 0, left: 4 }}>
                    <CartesianGrid horizontal={false} stroke={c.line} />
                    <XAxis type="number" domain={[0, 1]} ticks={[0, 0.2, 0.4, 0.6, 0.8, 1]} tickFormatter={(x: number) => fmtDec(x, 1)} tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={{ stroke: c.lineStrong }} />
                    <YAxis type="category" dataKey="model" width={150} tick={{ fontSize: 12, fill: c.ink2 }} tickLine={false} axisLine={false} interval={0} />
                    <Tooltip {...tip(c)} formatter={(x: number) => [metric(x), "PR-AUC"]} />
                    {chance !== null && <ReferenceLine x={chance} stroke={c.ink2} strokeDasharray="4 4" />}
                    <Bar dataKey="pr_auc" radius={[0, 4, 4, 0]} isAnimationActive={false}>
                      {chartData.map((r) => <Cell key={r.model} fill={colour(r.model)} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <Take>{chance !== null ? M.chance(fmtDec(chance, 2)) : M.chanceGeneric}</Take>
            </Panel>
          </div>
        </>
      )}

      <Panel title={M.puTitle} note={M.puIntro} bodyClassName="p-4 sm:p-5 space-y-3">
        <Table
          caption={M.puTitle}
          rows={d.pu}
          cols={[
            { key: "model", label: M.puCols.model, render: (r) => <span className="font-semibold">{r.model}</span> },
            { key: "pr_auc", label: M.puCols.pr_auc, right: true, render: (r) => metric(r.pr_auc) },
            { key: "roc_auc", label: M.puCols.roc_auc, right: true, render: (r) => metric(r.roc_auc) },
            { key: "tasodifiy", label: M.puCols.tasodifiy, right: true, render: (r) => metric(r.tasodifiy) },
          ]}
        />
        <p className="text-[15px] font-semibold text-ink-2">{M.msgPu}</p>
      </Panel>
    </Sec>
  );
}

/* ---------------------------------------------------------------- 8. placebo */
function Placebo({ d }: { d: ProjectStatus }) {
  const C = t.placebo.cols;
  return (
    <Sec id="placebo" n={8} title={t.placebo.title} intro={t.placebo.intro}>
      <Table
        caption={t.placebo.title}
        rows={d.placebo}
        cols={[
          { key: "signal", label: C.signal, render: (r) => <span className="font-mono text-sm">{r.signal}</span> },
          { key: "kuzatilgan", label: C.kuzatilgan, right: true },
          { key: "placebo_ortacha", label: C.placebo_ortacha, right: true, render: (r) => fmtDec(r.placebo_ortacha, 1) },
          { key: "p", label: C.p, right: true, render: (r) => fmtDec(r.p, 3) },
          { key: "buyurtmachilar", label: C.buyurtmachilar, right: true },
          { key: "xulosa", label: C.xulosa },
        ]}
      />
    </Sec>
  );
}

/* ---------------------------------------------------------------- 9. thresholds */
function Thresholds({ d }: { d: ProjectStatus }) {
  const T = t.thresholds;
  const C = T.cols;
  const last = d.thresholds.length - 1;
  return (
    <Sec id="thresholds" n={9} title={T.title} intro={T.intro}>
      <Table
        caption={T.title}
        rows={d.thresholds}
        rowClass={(_r, i) => (i === last ? "bg-accent-soft font-semibold" : "")}
        cols={[
          { key: "qadam", label: C.qadam, className: "min-w-[14rem]", render: (r) => (
            <>{r.qadam}{d.thresholds.indexOf(r) === last && <Tag>{T.current}</Tag>}</>
          ) },
          { key: "qizil", label: C.qizil, right: true },
          { key: "shartnomagacha", label: C.shartnomagacha, right: true },
          { key: "muammo", label: C.muammo, className: "min-w-[14rem]" },
        ]}
      />
      <Panel>
        <p className="text-[17px] font-semibold text-ink">{T.currentRule}</p>
        <p className="mt-2 text-[15px] leading-relaxed text-ink-2">{T.why}</p>
      </Panel>
    </Sec>
  );
}

/* ---------------------------------------------------------------- 10. validation */
function Validation({ d }: { d: ProjectStatus }) {
  const V = t.validation;
  const C = V.cols;
  const main = d.validation.reduce<ProjectStatus["validation"][number] | null>((b, r) => (r.lotlar > (b?.lotlar ?? -1) ? r : b), null);
  return (
    <Sec id="validation" n={10} title={V.title} intro={V.intro}>
      <Table
        caption={V.title}
        rows={d.validation}
        rowClass={(r) => (r === main ? "font-semibold" : "")}
        cols={[
          { key: "toplam", label: C.toplam, className: "min-w-[12rem]" },
          { key: "lotlar", label: C.lotlar, right: true },
          { key: "qizil", label: C.qizil, right: true },
          { key: "ball_0_dan_katta", label: C.ball_0_dan_katta, right: true },
          { key: "tasodifan_kutilgan_qizil", label: C.tasodifan_kutilgan_qizil, right: true, render: (r) => fmtDec(r.tasodifan_kutilgan_qizil, 1) },
          { key: "xulosa", label: C.xulosa },
        ]}
      />
      <Panel title={V.honestTitle} className="border-l-4 border-l-gold">
        {main && <p className="text-[17px] leading-relaxed">{V.honest(fmtInt(main.qizil), fmtInt(main.lotlar))}</p>}
        <p className="mt-2 text-[17px] font-semibold leading-relaxed text-ink">{V.next}</p>
      </Panel>
      {d.registry_test && d.registry_test.length > 0 && (
        <Panel title={V.regTitle} note={V.regNote} bodyClassName="p-4 sm:p-5">
          <Table
            caption={V.regTitle}
            rows={d.registry_test}
            cols={[
              { key: "boglanish", label: V.regCols.boglanish, className: "min-w-[14rem]" },
              { key: "real", label: V.regCols.real, right: true, render: (r) => <><span className="font-semibold">{pct(r.real_ishlar_pct)}</span> <span className="text-muted">({r.real_n})</span></> },
              { key: "nazorat", label: V.regCols.nazorat, right: true, render: (r) => <>{pct(r.nazorat_pct)} <span className="text-muted">({r.nazorat_n})</span></> },
            ]}
          />
        </Panel>
      )}
    </Sec>
  );
}

/* ---------------------------------------------------------------- 11. synthetic */
function Synthetic({ d }: { d: ProjectStatus }) {
  const S = t.synthetic;
  const C = S.cols;
  const two = (v: number) => fmtDec(v, 2);
  return (
    <Sec id="synthetic" n={11} title={S.title} intro={S.intro}>
      <SynthBadge />
      <Table
        caption={`${S.title} — ${S.badge}`}
        rows={d.synthetic}
        cols={[
          { key: "daraja", label: C.daraja, render: (r) => <span className="font-semibold">{S.levels[r.daraja] ?? r.daraja}</span> },
          { key: "bugun_ochiq_data", label: C.bugun_ochiq_data, right: true, render: (r) => two(r.bugun_ochiq_data) },
          { key: "minimal_4", label: C.minimal_4, right: true, render: (r) => two(r.minimal_4) },
          { key: "barcha_integratsiyalar", label: C.barcha_integratsiyalar, right: true, render: (r) => two(r.barcha_integratsiyalar) },
          { key: "recall_minimal_4", label: C.recall_minimal_4, right: true, render: (r) => pct(r.recall_minimal_4) },
          { key: "recall_barcha", label: C.recall_barcha, right: true, render: (r) => pct(r.recall_barcha) },
          { key: "tasodifiy", label: C.tasodifiy, right: true, render: (r) => two(r.tasodifiy) },
        ]}
      />
      <Link to="/ssenariy" className="inline-flex min-h-11 items-center text-[17px] font-semibold text-accent hover:underline">{S.open}</Link>
    </Sec>
  );
}

/* ---------------------------------------------------------------- 12. todo */
function Todo({ d }: { d: ProjectStatus }) {
  const C = t.todo.cols;
  const rows = d.todo.map((r, i) => ({ r, i })).sort((a, b) => prio(a.r.muhimlik) - prio(b.r.muhimlik) || a.i - b.i).map((x) => x.r);
  return (
    <Sec id="todo" n={12} title={t.todo.title} intro={t.todo.intro}>
      <Table
        caption={t.todo.title}
        rows={rows}
        cols={[
          { key: "muhimlik", label: C.muhimlik, render: (r) => (
            <span className={`whitespace-nowrap ${prio(r.muhimlik) === 1 ? "font-semibold text-accent" : ""}`}>{r.muhimlik}</span>
          ) },
          { key: "vazifa", label: C.vazifa, className: "min-w-[16rem]" },
          { key: "kim", label: C.kim },
          { key: "holat", label: C.holat },
        ]}
      />
    </Sec>
  );
}

/* ---------------------------------------------------------------- 13. team */
function Team({ d }: { d: ProjectStatus }) {
  return (
    <Sec id="team" n={13} title={t.team.title} intro={t.team.intro}>
      {d.team.length === 0 ? (
        <EmptyState title={uz.common.noData} />
      ) : (
        <ul className="grid gap-4 md:grid-cols-3">
          {d.team.map((m) => (
            <li key={m.ism} className="rounded-lg border border-line bg-surface p-5">
              <p className="text-lg font-semibold text-ink">{m.ism}</p>
              <p className="mt-0.5 text-[15px] font-semibold text-accent">{m.rol}</p>
              <p className="mt-2 text-[15px] text-ink-2">{m.vazifa}</p>
            </li>
          ))}
        </ul>
      )}
    </Sec>
  );
}

/* ---------------------------------------------------------------- 14. footer */
function Footer({ d }: { d: ProjectStatus }) {
  const F = t.footer;
  const a = (href: string, label: string) => (
    <a href={href} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center font-semibold text-accent hover:underline">{label}</a>
  );
  return (
    <footer className="flex flex-wrap items-center gap-x-6 gap-y-1 border-t border-line pt-4 text-[15px] text-muted">
      <span className="tnum">{F.status(fmtDateTime(d.generated_at))}</span>
      {a(REPO, F.repo)}
      {a(DOC("docs/model_v2.md"), F.model)}
      {a(DOC("docs/benchmark.md"), F.bench)}
    </footer>
  );
}

/* ---------------------------------------------------------------- page */
export default function Holat() {
  const { data, error, reload } = useApi((s) => api.status(s), "project-status");
  if (error && !data) {
    return (
      <div className="space-y-6">
        <Hero k={undefined} />
        {error instanceof ApiError && error.status === 404 ? <EmptyState title={t.empty} /> : <ErrorState error={error} onRetry={reload} />}
      </div>
    );
  }
  if (!data) {
    return (
      <div className="space-y-6">
        <Hero k={undefined} />
        <Skeleton className="h-40 w-full" />
        <LoadingBlock rows={8} />
      </div>
    );
  }
  return (
    <div className="space-y-12">
      <div className="space-y-5">
        <Hero k={data.kpi?.[0]} />
        <Toc />
      </div>
      <Pipeline />
      <Sources d={data} />
      <Eda d={data} />
      <Features d={data} />
      <Splits d={data} />
      <Models d={data} />
      <Placebo d={data} />
      <Thresholds d={data} />
      <Validation d={data} />
      <Synthetic d={data} />
      <Todo d={data} />
      <Team d={data} />
      <Footer d={data} />
    </div>
  );
}
