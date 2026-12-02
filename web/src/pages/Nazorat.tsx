import { Fragment, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, type AuditEntry, type Queue, type QueueItem, type Settings } from "../api";
import { lotHref, Pagination } from "../components/LotTable";
import { Panel } from "../components/Panel";
import { RiskBadge } from "../components/Risk";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDate, fmtDateTime, fmtInt, fmtMoney } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { ROLE_ACTOR, useSession } from "../session";
import { useTheme } from "../theme";
import { useApi } from "../useApi";

const t = uz.nazorat;
const LIMIT = 20;
const input = "h-11 w-full rounded-md border border-line-strong px-3 text-[15px] text-ink hover:border-faint tnum";
const select = "h-11 w-full rounded-md border border-line-strong px-2 text-[15px] text-ink hover:border-faint";

function fmtHours(h: number) {
  return h < 48 ? t.hoursValue(fmtInt(h)) : t.daysValue(fmtInt(h / 24));
}

function Kpi({ label, value, note, tone }: { label: string; value: string; note: string; tone?: "red" | "gold" }) {
  return (
    <div className={`px-5 py-4 ${tone === "gold" ? "border-l-4 border-l-gold" : ""}`}>
      <p className="text-[15px] font-semibold text-ink-2">{label}</p>
      <p className={`figure mt-1 text-[32px] font-bold leading-tight ${tone === "red" ? "text-risk-red-ink" : "text-ink"}`}>{value}</p>
      <p className="text-sm text-muted">{note}</p>
    </div>
  );
}

/* ---------------------------------------------------------------- capacity (collapsed by default) */
function CapacityPanel({ q, actor, onSaved }: { q: Queue; actor: string; onSaved: () => void }) {
  const [st, setSt] = useState<Settings>(q.settings);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => setSt(q.settings), [q.settings]);
  const limit = st.staff * st.per_day;
  const fits = Math.min(q.kpis.open_red, limit);
  const wait = Math.max(0, q.kpis.open_red - limit);
  const dirty = st.staff !== q.settings.staff || st.per_day !== q.settings.per_day || st.sla_hours !== q.settings.sla_hours;
  const num = (v: string, lo: number, hi: number) => Math.max(lo, Math.min(hi, Math.round(Number(v) || lo)));
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-3">
        <div>
          <label htmlFor="c-staff" className="mb-1 block text-sm font-semibold text-ink-2">{t.staff}</label>
          <input id="c-staff" type="number" min={1} max={50} className={input} value={st.staff}
            onChange={(e) => setSt({ ...st, staff: num(e.target.value, 1, 50) })} />
        </div>
        <div>
          <label htmlFor="c-per" className="mb-1 block text-sm font-semibold text-ink-2">{t.perDay}</label>
          <input id="c-per" type="number" min={1} max={100} className={input} value={st.per_day} aria-describedby="c-per-hint"
            onChange={(e) => setSt({ ...st, per_day: num(e.target.value, 1, 100) })} />
          <p id="c-per-hint" className="mt-1 text-sm text-muted">{t.perDayHint}</p>
        </div>
        <div>
          <label htmlFor="c-sla" className="mb-1 block text-sm font-semibold text-ink-2">{t.sla}</label>
          <input id="c-sla" type="number" min={1} max={720} className={input} value={st.sla_hours} aria-describedby="c-sla-hint"
            onChange={(e) => setSt({ ...st, sla_hours: num(e.target.value, 1, 720) })} />
          <p id="c-sla-hint" className="mt-1 text-sm text-muted">{t.slaHint}</p>
        </div>
      </div>
      <div className="rounded-md bg-surface-2 px-4 py-3">
        <p className="text-[15px]">
          {t.dailyLimit}: <span className="tnum">{st.staff} × {st.per_day} =</span>{" "}
          <span className="figure text-xl font-bold">{fmtInt(limit)}</span>
        </p>
        <p className="mt-1 text-[15px] text-ink-2">{t.fitsToday(fmtInt(fits))}</p>
        <p className={`text-[15px] ${wait > 0 ? "font-semibold text-risk-red-ink" : "text-muted"}`}>{t.waitToday(fmtInt(wait))}</p>
      </div>
      <div className="flex items-center gap-3">
        <button
          type="button"
          disabled={!dirty || busy}
          onClick={async () => {
            setBusy(true);
            setMsg(null);
            try {
              await api.saveSettings(actor, st);
              setMsg(t.saved);
              onSaved();
            } catch (e) {
              setMsg(`${t.saveError} ${e instanceof Error ? e.message : ""}`);
            } finally {
              setBusy(false);
            }
          }}
          className="btn-primary inline-flex h-11 items-center rounded-md px-4 font-semibold disabled:cursor-not-allowed disabled:opacity-50"
        >
          {t.saveSettings}
        </button>
        {msg && <span className="text-sm text-muted" role="status">{msg}</span>}
      </div>
    </div>
  );
}

function LoadChart({ q }: { q: Queue }) {
  const { colors: c } = useTheme();
  return (
    <div>
      <div className="h-[220px]">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={q.chart} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
            <CartesianGrid vertical={false} stroke={c.line} />
            <XAxis dataKey="date" tickFormatter={(d: string) => d.slice(8, 10) + "." + d.slice(5, 7)} tick={{ fontSize: 13, fill: c.muted }}
              tickLine={false} axisLine={{ stroke: c.lineStrong }} interval="preserveStartEnd" minTickGap={16} />
            <YAxis tick={{ fontSize: 13, fill: c.muted }} tickLine={false} axisLine={false} width={44} allowDecimals={false} />
            <Tooltip
              formatter={(v: number, name: string) => [fmtInt(v), name === "red" ? t.chartRed : t.chartCap]}
              labelFormatter={(d: string) => fmtDate(d)}
              contentStyle={{ borderRadius: 10, borderColor: c.line, background: c.surface, color: c.ink, fontSize: 14 }}
              labelStyle={{ color: c.ink }}
              itemStyle={{ color: c.ink2 }}
            />
            <Bar dataKey="red" fill={c.riskRed} radius={[3, 3, 0, 0]} maxBarSize={22} isAnimationActive={false} />
            <Line dataKey="capacity" stroke={c.accent} strokeWidth={2} strokeDasharray="6 4" dot={false} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-2 flex flex-wrap gap-4 text-sm text-ink-2">
        <span className="inline-flex items-center gap-2"><span aria-hidden className="size-3 rounded-sm bg-risk-red" />{t.chartRed}</span>
        <span className="inline-flex items-center gap-2"><span aria-hidden className="h-0.5 w-5 border-t-2 border-dashed border-accent" />{t.chartCap}</span>
      </div>
    </div>
  );
}

/* ---------------------------------------------------------------- small pieces */
function RoutingTags({ it }: { it: QueueItem }) {
  if (!it.routing.length) return <span className="text-faint">—</span>;
  return (
    <div className="flex flex-wrap gap-1.5">
      {it.routing.map((r) => (
        <span key={r.key} title={r.note}
          className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${
            r.key === "customer_supplier" ? "border border-ink-2 text-ink" : "bg-accent-soft text-accent"
          }`}>
          {r.label}
        </span>
      ))}
    </div>
  );
}

function StatusChip({ it }: { it: QueueItem }) {
  const open = it.review.status === "yangi" || it.review.status === "korib_chiqilmoqda";
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${open ? "bg-surface-2 text-ink-2" : "bg-accent-soft text-accent"}`}>
      {it.review.status_label}
    </span>
  );
}

function SlotTag({ it }: { it: QueueItem }) {
  return (
    <div className="mt-1 flex flex-wrap gap-1.5 text-xs font-semibold">
      {it.from_commission && (
        <span className="rounded-full bg-accent-solid px-2 py-0.5 text-on-accent" title={it.referred_at ? t.fromCommissionHint(fmtDateTime(it.referred_at)) : undefined}>
          {t.fromCommission}
        </span>
      )}
      {it.overdue && <span className="text-risk-red-ink">{t.overdue}</span>}
      {it.slot === "today" && <span className="text-accent">{t.slotToday}</span>}
      {it.slot === "waiting" && <span className="text-muted">{t.slotWaiting}</span>}
      {it.review.urgent && <span className="text-ink-2">{t.urgent}</span>}
      {it.ai_tag && <span className="rounded-full bg-accent-soft px-2 py-0.5 text-accent">{t.aiTag}</span>}
    </div>
  );
}

/* ---------------------------------------------------------------- decision drawer */
type Decision = "korib_chiqilmoqda" | "asossiz" | "ogohlantirish" | "toxtatish";

function DecisionDrawer({ it, q, actor, onClose, onSaved }: {
  it: QueueItem; q: Queue; actor: string; onClose: () => void; onSaved: () => void;
}) {
  const [decision, setDecision] = useState<Decision>(
    (["korib_chiqilmoqda", "asossiz", "ogohlantirish", "toxtatish"].includes(it.review.status) ? it.review.status : "korib_chiqilmoqda") as Decision,
  );
  const [assignee, setAssignee] = useState(it.review.assignee ?? actor);
  const [urgent, setUrgent] = useState(it.review.urgent);
  const [reason, setReason] = useState("");
  const [touched, setTouched] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  const first = useRef<HTMLInputElement>(null);

  useEffect(() => {
    first.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "Tab" && panel.current) {
        const f = panel.current.querySelectorAll<HTMLElement>("button, input, select, textarea, a[href]");
        const list = Array.from(f).filter((x) => !x.hasAttribute("disabled"));
        if (!list.length) return;
        const a = list[0];
        const z = list[list.length - 1];
        if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); }
        else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const options: { v: Decision; label: string; disabled?: boolean }[] = [
    { v: "korib_chiqilmoqda", label: t.toReview },
    { v: "asossiz", label: t.closeUnfounded },
    { v: "ogohlantirish", label: t.warnCustomer },
    { v: "toxtatish", label: t.recommendStop, disabled: urgent },
  ];
  const reasonMissing = !reason.trim();
  const inspectors = Array.from({ length: Math.max(q.settings.staff, 3) }, (_, i) => t.inspector(i + 1));

  const save = async () => {
    setTouched(true);
    if (reasonMissing) return;
    setBusy(true);
    setErr(null);
    try {
      await api.saveReview(it.trade_id, actor, { status: decision, assignee, urgent, reason: reason.trim() });
      onSaved();
      onClose();
    } catch (e) {
      setErr(e instanceof Error ? e.message : t.saveError);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end" role="presentation">
      <button type="button" aria-label={t.cancel} onClick={onClose} className="absolute inset-0 bg-black/40" tabIndex={-1} />
      <div ref={panel} role="dialog" aria-modal="true" aria-labelledby="dd-title"
        className="relative flex h-full w-full max-w-md flex-col overflow-y-auto border-l border-line bg-surface shadow-[0_8px_32px_var(--color-shadow)]">
        <div className="border-b border-line px-5 py-4">
          <h2 id="dd-title" className="text-lg font-semibold">{t.decideTitle}</h2>
          <p className="mt-1 text-sm text-muted">{it.lot_number}: <span className="line-clamp-2">{it.title}</span></p>
          <div className="mt-2"><RiskBadge level={it.risk_level} score={it.risk_score} size="sm" /></div>
        </div>
        <div className="flex-1 space-y-5 px-5 py-4">
          <fieldset>
            <legend className="mb-2 text-sm font-semibold text-ink-2">{t.decide}</legend>
            <div className="space-y-1.5">
              {options.map((o, i) => (
                <label key={o.v} className={`flex min-h-11 cursor-pointer items-center gap-3 rounded-md border px-3 ${
                  decision === o.v ? "border-accent-solid bg-accent-soft" : "border-line hover:bg-surface-hover"
                } ${o.disabled ? "cursor-not-allowed opacity-50" : ""}`}>
                  <input ref={i === 0 ? first : undefined} type="radio" name="decision" value={o.v} checked={decision === o.v}
                    disabled={o.disabled} onChange={() => setDecision(o.v)} className="size-4 accent-[var(--color-accent-solid)]" />
                  <span className="text-[15px]">{o.label}</span>
                </label>
              ))}
            </div>
          </fieldset>
          <div>
            <label htmlFor="dd-assignee" className="mb-1 block text-sm font-semibold text-ink-2">{t.assignee}</label>
            <select id="dd-assignee" className={select} value={assignee ?? ""} onChange={(e) => setAssignee(e.target.value)}>
              {inspectors.map((x) => <option key={x}>{x}</option>)}
            </select>
          </div>
          <label className="flex min-h-11 cursor-pointer items-center gap-3 text-[15px]">
            <input type="checkbox" className="size-5 accent-[var(--color-accent-solid)]" checked={urgent}
              onChange={(e) => { setUrgent(e.target.checked); if (e.target.checked && decision === "toxtatish") setDecision("ogohlantirish"); }} />
            <span>{t.urgent}<span className="block text-sm text-muted">{t.urgentHint}</span></span>
          </label>
          <div>
            <label htmlFor="dd-reason" className="mb-1 block text-sm font-semibold text-ink-2">{t.reason}</label>
            <textarea id="dd-reason" rows={4} maxLength={2000} value={reason} onChange={(e) => setReason(e.target.value)}
              onBlur={() => setTouched(true)} aria-invalid={touched && reasonMissing} aria-describedby="dd-reason-hint"
              className={`w-full rounded-md border px-3 py-2 text-[15px] ${touched && reasonMissing ? "border-risk-red" : "border-line-strong"}`} />
            <p id="dd-reason-hint" className={`mt-1 text-sm ${touched && reasonMissing ? "text-risk-red-ink" : "text-muted"}`}>{t.reasonHint}</p>
          </div>
          <p className="text-sm text-muted">{t.decideNote}</p>
          {err && <p role="alert" className="text-sm text-risk-red-ink">{err}</p>}
        </div>
        <div className="flex gap-2 border-t border-line px-5 py-4">
          <button type="button" onClick={save} disabled={busy}
            className="btn-primary inline-flex h-11 flex-1 items-center justify-center rounded-md px-4 font-semibold disabled:opacity-50">
            {t.save}
          </button>
          <button type="button" onClick={onClose}
            className="inline-flex h-11 items-center rounded-md border border-line-strong px-4 font-semibold hover:bg-surface-hover">
            {t.cancel}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ---------------------------------------------------------------- queue */
function QueueTable({ q, onDecide }: { q: Queue; onDecide: (it: QueueItem, el: HTMLElement) => void }) {
  return (
    <>
      <div className="hidden overflow-x-auto lg:block">
        <table className="w-full border-collapse text-left text-[15px]">
          <thead>
            <tr className="border-b border-line text-sm text-muted">
              <th scope="col" className="py-2.5 pl-4 pr-2 font-semibold">{uz.risk.score}</th>
              <th scope="col" className="px-2 py-2.5 font-semibold">{uz.fields.lot}</th>
              <th scope="col" className="px-2 py-2.5 text-right font-semibold">{uz.fields.contractPrice}</th>
              <th scope="col" className="px-2 py-2.5 font-semibold">{t.hours}</th>
              <th scope="col" className="px-2 py-2.5 font-semibold">{uz.fields.signal}</th>
              <th scope="col" className="px-2 py-2.5 font-semibold">{t.routing}</th>
              <th scope="col" className="px-2 py-2.5 font-semibold">{t.status}</th>
              <th scope="col" className="py-2.5 pl-2 pr-4"><span className="sr-only">{t.decide}</span></th>
            </tr>
          </thead>
          <tbody>
            {q.items.map((it) => (
              <Fragment key={it.deal_id}>
                <tr className={`border-b border-line align-top ${it.from_commission ? "bg-accent-soft" : it.overdue ? "bg-risk-red-soft/40" : ""}`}>
                  <td className="py-3 pl-4 pr-2">
                    <RiskBadge level={it.risk_level} score={it.risk_score} size="sm" />
                    <SlotTag it={it} />
                  </td>
                  <td className="max-w-[300px] px-2 py-3">
                    <Link to={lotHref(it)} className="font-semibold text-accent tnum hover:underline">{it.lot_number}</Link>
                    <p className="line-clamp-2 text-sm text-ink-2" title={it.title}>{it.title}</p>
                    <p className="line-clamp-1 text-sm text-muted">{it.customer_name}</p>
                    <p className="line-clamp-1 text-sm text-muted">{uz.fields.winner}: {it.winner_name || "—"}</p>
                  </td>
                  <td className="whitespace-nowrap px-2 py-3 text-right tnum">{fmtMoney(it.contract_amount)}</td>
                  <td className="whitespace-nowrap px-2 py-3 tnum">
                    {fmtHours(it.hours_since)}
                    <p className="text-sm text-faint">{fmtDate(it.protocol_date)}</p>
                  </td>
                  <td className="max-w-[260px] px-2 py-3">
                    <p className="line-clamp-3 text-sm text-ink-2">
                      {it.top_reason_source === "pu" && <span className="mr-1 font-semibold text-accent">{t.aiReason}:</span>}
                      {it.top_reason || "—"}
                    </p>
                  </td>
                  <td className="max-w-[170px] px-2 py-3"><RoutingTags it={it} /></td>
                  <td className="px-2 py-3">
                    <StatusChip it={it} />
                    {it.review.assignee && <p className="mt-1 text-xs text-muted">{it.review.assignee}</p>}
                  </td>
                  <td className="py-3 pl-2 pr-4">
                    <button type="button" onClick={(e) => onDecide(it, e.currentTarget)}
                      className="inline-flex h-11 items-center rounded-md border border-line-strong px-4 font-semibold text-accent hover:bg-accent-soft">
                      {t.decide}
                    </button>
                  </td>
                </tr>
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="divide-y divide-line lg:hidden">
        {q.items.map((it) => (
          <li key={it.deal_id} className="px-4 py-3">
            <div className="flex items-center justify-between gap-3">
              <Link to={lotHref(it)} className="font-semibold text-accent tnum">{it.lot_number}</Link>
              <RiskBadge level={it.risk_level} score={it.risk_score} size="sm" />
            </div>
            <p className="mt-0.5 line-clamp-1 text-[15px]">{it.title}</p>
            <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
              <span className="tnum">{fmtMoney(it.contract_amount)}</span>
              <span className="tnum">{fmtHours(it.hours_since)}</span>
              <StatusChip it={it} />
            </div>
            <div className="mt-2 flex items-center justify-between gap-3">
              <SlotTag it={it} />
              <button type="button" onClick={(e) => onDecide(it, e.currentTarget)}
                className="inline-flex h-11 shrink-0 items-center rounded-md border border-line-strong px-4 font-semibold text-accent hover:bg-accent-soft">
                {t.decide}
              </button>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

function AuditLog({ entries }: { entries: AuditEntry[] }) {
  return (
    <Panel title={t.audit} bodyClassName="">
      {entries.length === 0 ? (
        <p className="px-5 py-4 text-muted">{t.auditEmpty}</p>
      ) : (
        <ol className="max-h-[360px] divide-y divide-line overflow-y-auto">
          {entries.map((e, i) => (
            <li key={`${e.ts}-${i}`} className="px-4 py-2.5 text-sm sm:px-5">
              <p>
                <span className="tnum text-muted">{fmtDateTime(e.ts)}</span>{" "}
                <span className="font-semibold">{e.actor}</span>
                {e.trade_id && (
                  <>
                    {" "}
                    <Link to={`/lots/${e.trade_id}`} className="text-accent tnum hover:underline">{e.trade_id}</Link>
                  </>
                )}
              </p>
              <p className="break-words text-ink-2">{e.details}</p>
            </li>
          ))}
        </ol>
      )}
    </Panel>
  );
}

/* ---------------------------------------------------------------- page */
export default function Nazorat() {
  const { mask } = useMask();
  const { role } = useSession();
  const actor = ROLE_ACTOR[role];
  const roleName = uz.roles[role].name;
  const [win, setWin] = useState(14);
  const [level, setLevel] = useState<string>("flagged");
  const [offset, setOffset] = useState(0);
  const [drawer, setDrawer] = useState<QueueItem | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const trigger = useRef<HTMLElement | null>(null);
  const { data: q, error, loading, reload } = useApi(
    (s) => api.queue({ window: win, level: level === "all" ? undefined : level, limit: LIMIT, offset }, mask, s),
    `${win}-${level}-${offset}-${mask}`,
  );
  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(null), 3000);
    return () => window.clearTimeout(id);
  }, [toast]);

  const seg = (active: boolean) =>
    `flex h-11 flex-1 items-center justify-center whitespace-nowrap rounded-[8px] px-3 text-[15px] font-semibold ${
      active ? "bg-surface text-ink ring-1 ring-line-strong" : "text-muted hover:text-ink"
    }`;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-3xl">
          <h1 className="page-title">{t.title}</h1>
          <p className="mt-1 text-muted">{t.lead}</p>
        </div>
        <p className="text-sm text-muted">{t.actingAs(roleName)}</p>
      </div>

      {error && !q ? (
        <ErrorState error={error} onRetry={reload} />
      ) : !q ? (
        <>
          <Skeleton className="h-32 w-full" />
          <LoadingBlock rows={8} />
        </>
      ) : (
        <>
          <section aria-label={t.title}
            className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line xl:grid-cols-5 [&>*]:bg-surface">
            <Kpi label={t.kpiAwaiting} value={fmtInt(q.kpis.awaiting)} note={win ? t.window14 : t.windowAll} />
            <Kpi label={t.kpiRed} value={fmtInt(q.kpis.red)} note={t.kpiRedNote} tone="red" />
            <Kpi label={t.kpiQueue} value={`${fmtInt(q.kpis.queue_today)} / ${fmtInt(q.kpis.capacity)}`} note={t.kpiQueueNote(fmtInt(q.kpis.waiting))} />
            <Kpi label={t.kpiOverdue} value={fmtInt(q.kpis.overdue)} note={t.kpiOverdueNote(q.settings.sla_hours)} tone={q.kpis.overdue ? "red" : undefined} />
            {q.kpis.reviewed_count > 0 ? (
              <Kpi label={t.kpiValue} value={fmtMoney(q.kpis.reviewed_amount)} tone="gold"
                note={t.kpiValueNote(fmtInt(q.kpis.reviewed_count), fmtMoney(q.kpis.stopped_amount))} />
            ) : (
              <Kpi label={t.kpiValue} value="—" note={t.kpiValueNone} />
            )}
          </section>
          {q.kpis.sample && win > 0 && <p className="text-sm text-muted">{t.sampleNote}</p>}

          <Panel
            title={t.queue}
            note={t.queueNote}
            bodyClassName=""
            actions={
              <div className="flex flex-wrap gap-2">
                <div className="flex flex-wrap rounded-md border border-line-strong bg-surface-2 p-0.5" role="group" aria-label={uz.lots.level}>
                  {([["flagged", t.flagged], ["qizil", t.onlyRed], ["ai", t.onlyAi], ["commission", t.onlyCommission], ["all", t.all]] as const).map(([v, label]) => (
                    <button key={v} type="button" aria-pressed={level === v} className={seg(level === v)}
                      onClick={() => { setLevel(v); setOffset(0); }}>
                      {label}
                    </button>
                  ))}
                </div>
                <div className="flex rounded-md border border-line-strong bg-surface-2 p-0.5" role="group" aria-label={t.hours}>
                  <button type="button" aria-pressed={win === 14} className={seg(win === 14)} onClick={() => { setWin(14); setOffset(0); }}>{t.window14}</button>
                  <button type="button" aria-pressed={win === 0} className={seg(win === 0)} onClick={() => { setWin(0); setOffset(0); }}>{t.windowAll}</button>
                </div>
              </div>
            }
          >
            <div className={loading ? "opacity-60 transition-opacity" : ""}>
              {q.items.length === 0 ? (
                <div className="p-4">
                  <EmptyState title={t.emptyTitle} hint={t.emptyHint}
                    action={win ? (
                      <button type="button" onClick={() => setWin(0)} className="btn-primary inline-flex h-11 items-center rounded-md px-4 font-semibold">
                        {t.windowAll}
                      </button>
                    ) : undefined} />
                </div>
              ) : (
                <>
                  <QueueTable q={q} onDecide={(it, el) => { trigger.current = el; setDrawer(it); }} />
                  <Pagination total={q.total} limit={LIMIT} offset={offset} onChange={setOffset} />
                </>
              )}
            </div>
          </Panel>

          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title={t.chart} note={t.chartNote}>
              <LoadChart q={q} />
            </Panel>
            <AuditLog entries={q.audit} />
          </div>

          <details className="panel group">
            <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-5 py-3">
              <span>
                <span className="block text-lg font-semibold">{t.capacity}</span>
                <span className="block text-sm text-muted">{t.capacityNote}</span>
              </span>
              <span aria-hidden className="text-muted transition-transform group-open:rotate-180">▾</span>
            </summary>
            <div className="border-t border-line px-5 py-4">
              <CapacityPanel q={q} actor={actor} onSaved={reload} />
            </div>
          </details>

          <p className="text-sm text-muted">
            {q.kpis.unscored > 0 && <>{t.unscoredNote(fmtInt(q.kpis.unscored))} </>}
            {q.disclaimer}
          </p>
        </>
      )}

      {drawer && q && (
        <DecisionDrawer
          it={drawer}
          q={q}
          actor={actor}
          onClose={() => { setDrawer(null); trigger.current?.focus(); }}
          onSaved={() => { setToast(t.logged); reload(); }}
        />
      )}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex justify-center px-4">
        {toast && (
          <div className="pointer-events-auto rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-canvas shadow-[0_8px_24px_var(--color-shadow)]">
            {toast}
          </div>
        )}
      </div>
    </div>
  );
}
