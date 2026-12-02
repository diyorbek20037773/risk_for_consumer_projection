import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, type LotQuery } from "../api";
import { ExternalButton } from "../components/Buttons";
import LotTable, { Pagination } from "../components/LotTable";
import { EmptyState, ErrorState, LoadingBlock } from "../components/States";
import { fmtInt } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";

const LIMIT = 25;
const LEVELS: { v: string; label: string }[] = [
  { v: "qizil", label: uz.risk.red },
  { v: "yashil", label: uz.risk.green },
  { v: "all", label: uz.common.all },
];

const fieldBase =
  "h-11 rounded-md border border-line-strong bg-surface px-3 text-[15px] text-ink placeholder:text-faint hover:border-faint";
const field = `${fieldBase} w-full`;

export default function Lots() {
  const { mask } = useMask();
  const [sp, setSp] = useSearchParams();
  const level = sp.get("level") ?? "qizil";
  const q = sp.get("q") ?? "";
  const offset = Number(sp.get("offset") ?? 0) || 0;
  const [qDraft, setQDraft] = useState(q);

  useEffect(() => setQDraft(q), [q]);

  const update = (patch: Record<string, string | null>, keepOffset = false) => {
    const next = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(patch)) {
      if (v === null || v === "") next.delete(k);
      else next.set(k, v);
    }
    if (!keepOffset) next.delete("offset");
    setSp(next, { replace: true });
  };

  // Debounce free-text search
  useEffect(() => {
    if (qDraft === q) return;
    const t = window.setTimeout(() => update({ q: qDraft.trim() || null }), 350);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [qDraft]);

  const query: LotQuery = useMemo(
    () => ({
      level: level === "all" ? undefined : level,
      q: q || undefined,
      customer_stir: sp.get("customer_stir") || undefined,
      winner_stir: sp.get("winner_stir") || undefined,
      date_from: sp.get("date_from") || undefined,
      date_to: sp.get("date_to") || undefined,
      min_score: sp.get("min_score") || undefined,
      region: sp.get("region") || undefined,
      sort: sp.get("sort") || "score",
      order: sp.get("order") || "desc",
      limit: LIMIT,
      offset,
    }),
    [sp, level, q, offset],
  );
  const key = JSON.stringify(query) + mask;
  const { data, error, loading, reload } = useApi((s) => api.lots(query, mask, s), key);

  const hasFilters =
    level !== "qizil" || !!q || ["customer_stir", "winner_stir", "date_from", "date_to", "min_score", "region"].some((k) => sp.get(k));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="page-title">{uz.lots.title}</h1>
          <p className="mt-1 text-muted">{uz.lots.lead}</p>
        </div>
        <ExternalButton href={api.csvUrl({ ...query, limit: undefined, offset: undefined }, mask)} download>
          {uz.lots.exportCsv}
        </ExternalButton>
      </div>

      <form
        role="search"
        aria-label={uz.lots.filters}
        onSubmit={(e) => {
          e.preventDefault();
          update({ q: qDraft.trim() || null });
        }}
        className="grid grid-cols-1 gap-4 rounded-lg border border-line bg-surface p-4 sm:grid-cols-2 lg:grid-cols-12"
      >
        <div className="sm:col-span-2 lg:col-span-4">
          <label htmlFor="f-q" className="mb-1 block text-sm font-semibold text-ink-2">
            {uz.lots.search}
          </label>
          <input
            id="f-q"
            type="search"
            value={qDraft}
            onChange={(e) => setQDraft(e.target.value)}
            placeholder={uz.lots.searchPlaceholder}
            className={field}
            autoComplete="off"
          />
        </div>
        <fieldset className="lg:col-span-3">
          <legend className="mb-1 block text-sm font-semibold text-ink-2">{uz.lots.level}</legend>
          <div className="flex h-11 rounded-md border border-line-strong bg-canvas p-0.5">
            {LEVELS.map((l) => {
              const active = level === l.v;
              return (
                <button
                  key={l.v}
                  type="button"
                  aria-pressed={active}
                  onClick={() => update({ level: l.v === "qizil" ? null : l.v })}
                  className={`flex flex-1 items-center justify-center gap-1.5 rounded-[5px] px-2 text-[15px] font-semibold ${
                    active ? "bg-surface text-ink shadow-[0_1px_2px_var(--color-shadow)] ring-1 ring-line-strong" : "text-muted hover:text-ink"
                  }`}
                >
                  {l.v !== "all" && (
                    <span aria-hidden className={`size-2 rounded-full ${l.v === "qizil" ? "bg-risk-red" : "bg-risk-green"}`} />
                  )}
                  {l.label}
                </button>
              );
            })}
          </div>
        </fieldset>
        <div className="lg:col-span-2">
          <label htmlFor="f-from" className="mb-1 block text-sm font-semibold text-ink-2">
            {uz.lots.dateFrom}
          </label>
          <input
            id="f-from"
            type="date"
            value={sp.get("date_from") ?? ""}
            onChange={(e) => update({ date_from: e.target.value || null })}
            className={field}
          />
        </div>
        <div className="lg:col-span-2">
          <label htmlFor="f-to" className="mb-1 block text-sm font-semibold text-ink-2">
            {uz.lots.dateTo}
          </label>
          <input
            id="f-to"
            type="date"
            value={sp.get("date_to") ?? ""}
            onChange={(e) => update({ date_to: e.target.value || null })}
            className={field}
          />
        </div>
        <div className="sm:col-span-2 lg:col-span-1">
          <label htmlFor="f-min" className="mb-1 block text-sm font-semibold text-ink-2">
            {uz.lots.minScore}
          </label>
          <input
            id="f-min"
            type="number"
            inputMode="numeric"
            min={0}
            max={100}
            value={sp.get("min_score") ?? ""}
            onChange={(e) => update({ min_score: e.target.value || null })}
            className={field}
          />
        </div>

        <div className="flex flex-wrap items-center gap-3 sm:col-span-2 lg:col-span-12">
          <label htmlFor="f-sort" className="text-sm font-semibold text-ink-2">
            {uz.lots.sort}
          </label>
          <select
            id="f-sort"
            value={`${query.sort}:${query.order}`}
            onChange={(e) => {
              const [s, o] = e.target.value.split(":");
              update({ sort: s === "score" ? null : s, order: o === "desc" ? null : o });
            }}
            className={`${fieldBase} w-64 max-w-full pr-8`}
          >
            <option value="score:desc">{uz.lots.sortScore}</option>
            <option value="date:desc">{uz.lots.sortDate}</option>
            <option value="amount:desc">{uz.lots.sortAmount}</option>
          </select>
          {sp.get("customer_stir") && (
            <span className="inline-flex h-9 items-center gap-2 rounded-full bg-accent-soft px-3 text-sm text-accent">
              {uz.lots.customerFilter}: <span className="tnum">{sp.get("customer_stir")}</span>
            </span>
          )}
          {sp.get("region") && (
            <span className="inline-flex h-9 items-center gap-2 rounded-full bg-accent-soft px-3 text-sm text-accent">
              {uz.lots.regionFilter}: {sp.get("region")}
            </span>
          )}
          {sp.get("winner_stir") && (
            <span className="inline-flex h-9 items-center gap-2 rounded-full bg-accent-soft px-3 text-sm text-accent">
              {uz.lots.winnerFilter}: <span className="tnum">{sp.get("winner_stir")}</span>
            </span>
          )}
          {hasFilters && (
            <button
              type="button"
              onClick={() => {
                setQDraft("");
                setSp(new URLSearchParams(), { replace: true });
              }}
              className="ml-auto inline-flex h-11 items-center rounded-md px-3 text-[15px] font-semibold text-accent hover:bg-accent-soft"
            >
              {uz.lots.reset}
            </button>
          )}
        </div>
      </form>

      <section className="rounded-lg border border-line bg-surface" aria-busy={loading}>
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <p className="font-semibold tnum" aria-live="polite">
            {data ? uz.lots.found(fmtInt(data.total)) : uz.common.loading}
          </p>
        </div>
        {error && !data ? (
          <div className="p-4">
            <ErrorState error={error} onRetry={reload} />
          </div>
        ) : !data ? (
          <div className="p-4">
            <LoadingBlock rows={8} />
          </div>
        ) : data.items.length === 0 ? (
          <div className="p-4">
            <EmptyState
              title={uz.lots.emptyTitle}
              hint={uz.lots.emptyHint}
              action={
                hasFilters ? (
                  <button
                    type="button"
                    onClick={() => {
                      setQDraft("");
                      setSp(new URLSearchParams(), { replace: true });
                    }}
                    className="inline-flex h-11 items-center rounded-md bg-accent-solid px-4 font-semibold text-on-accent hover:bg-accent-solid-hover"
                  >
                    {uz.lots.reset}
                  </button>
                ) : undefined
              }
            />
          </div>
        ) : (
          <div className={loading ? "opacity-60 transition-opacity" : ""}>
            <LotTable items={data.items} />
            <Pagination
              total={data.total}
              limit={LIMIT}
              offset={offset}
              onChange={(o) => {
                update({ offset: o ? String(o) : null }, true);
                window.scrollTo({ top: 0 });
              }}
            />
          </div>
        )}
      </section>
    </div>
  );
}
