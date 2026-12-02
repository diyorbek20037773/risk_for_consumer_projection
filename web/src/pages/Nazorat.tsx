import { Fragment, useEffect, useState } from "react";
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
import { useApi } from "../useApi";

const t = uz.nazorat;
const LIMIT = 50;
const ACTOR_KEY = "risk.actor";
const input =
  "h-11 w-full rounded-md border border-line-strong bg-surface px-3 text-[15px] text-ink hover:border-faint tnum";
const select = "h-11 rounded-md border border-line-strong bg-surface px-2 text-[15px] text-ink hover:border-faint";

function readActor(): string {
  try {
    return window.localStorage.getItem(ACTOR_KEY) || t.head;
  } catch {
    return t.head;
  }
}

function fmtHours(h: number) {
  return h < 48 ? t.hoursValue(fmtInt(h)) : t.daysValue(fmtInt(h / 24));
}

function Kpi({ label, value, note, tone }: { label: string; value: string; note: string; tone?: "red" }) {
  return (
    <div className="px-5 py-4">
      <p className="text-[15px] font-semibold text-ink-2">{label}</p>
      <p className={`mt-1 text-[36px] font-semibold leading-tight tracking-tight tnum ${tone === "red" ? "text-risk-red-ink" : "text-ink"}`}>
        {value}
      </p>
      <p className="text-sm text-muted">{note}</p>
    </div>
  );
}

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
    <Panel title={t.capacity} note={t.capacityNote}>
      <div className="grid gap-4 sm:grid-cols-3">
        <div>
          <label htmlFor="c-staff" className="mb-1 block text-sm font-semibold text-ink-2">
            {t.staff}
          </label>
          <input id="c-staff" type="number" min={1} max={50} className={input} value={st.staff}
            onChange={(e) => setSt({ ...st, staff: num(e.target.value, 1, 50) })} />
        </div>
        <div>
          <label htmlFor="c-per" className="mb-1 block text-sm font-semibold text-ink-2">
            {t.perDay}
          </label>
          <input id="c-per" type="number" min={1} max={100} className={input} value={st.per_day} aria-describedby="c-per-hint"
            onChange={(e) => setSt({ ...st, per_day: num(e.target.value, 1, 100) })} />
          <p id="c-per-hint" className="mt-1 text-sm text-muted">{t.perDayHint}</p>
        </div>
        <div>
          <label htmlFor="c-sla" className="mb-1 block text-sm font-semibold text-ink-2">
            {t.sla}
          </label>
          <input id="c-sla" type="number" min={1} max={720} className={input} value={st.sla_hours} aria-describedby="c-sla-hint"
            onChange={(e) => setSt({ ...st, sla_hours: num(e.target.value, 1, 720) })} />
          <p id="c-sla-hint" className="mt-1 text-sm text-muted">{t.slaHint}</p>
        </div>
      </div>
      <div className="mt-4 rounded-md bg-canvas px-4 py-3">
        <p className="text-[15px]">
          {t.dailyLimit}: <span className="tnum">{st.staff} × {st.per_day} =</span>{" "}
          <span className="text-xl font-semibold tnum">{fmtInt(limit)}</span>
        </p>
        <p className="mt-1 text-[15px] text-ink-2">{t.fitsToday(fmtInt(fits))}</p>
        <p className={`text-[15px] ${wait > 0 ? "font-semibold text-risk-red-ink" : "text-muted"}`}>{t.waitToday(fmtInt(wait))}</p>
      </div>
      <div className="mt-4 flex items-center gap-3">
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
          className="inline-flex h-11 items-center rounded-md bg-accent px-4 font-semibold text-white hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
        >
          {t.saveSettings}
        </button>
        {msg && <span className="text-sm text-muted" role="status">{msg}</span>}
      </div>
    </Panel>
  );
}

function LoadChart({ q }: { q: Queue }) {
  return (
    <Panel title={t.chart} note={t.chartNote}>
      <div className="h-[260px]">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={q.chart} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
            <CartesianGrid vertical={false} stroke="#E3E6EB" />
            <XAxis dataKey="date" tickFormatter={(d: string) => d.slice(8, 10) + "." + d.slice(5, 7)} tick={{ fontSize: 13, fill: "#5B6472" }}
              tickLine={false} axisLine={{ stroke: "#CDD2DA" }} interval="preserveStartEnd" minTickGap={16} />
            <YAxis tick={{ fontSize: 13, fill: "#5B6472" }} tickLine={false} axisLine={false} width={44} allowDecimals={false} />
            <Tooltip
              formatter={(v: number, name: string) => [fmtInt(v), name === "red" ? t.chartRed : t.chartCap]}
              labelFormatter={(d: string) => fmtDate(d)}
              contentStyle={{ borderRadius: 6, borderColor: "#E3E6EB", fontSize: 14 }}
            />
            <Bar dataKey="red" fill="#D64545" radius={[3, 3, 0, 0]} maxBarSize={22} isAnimationActive={false} />
            <Line dataKey="capacity" stroke="#1F5FD1" strokeWidth={2} strokeDasharray="6 4" dot={false} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-2 flex flex-wrap gap-4 text-sm text-ink-2">
        <span className="inline-flex items-center gap-2"><span aria-hidden className="size-3 rounded-sm bg-risk-red" />{t.chartRed}</span>
        <span className="inline-flex items-center gap-2"><span aria-hidden className="h-0.5 w-5 border-t-2 border-dashed border-accent" />{t.chartCap}</span>
      </div>
    </Panel>
  );
}

function RoutingTags({ it }: { it: QueueItem }) {
  if (!it.routing.length) return <span className="text-faint">—</span>;
  return (
    <div className="flex flex-wrap gap-1.5">
      {it.routing.map((r) => (
        <span
          key={r.key}
          title={r.note}
          className={`inline-flex items-center rounded px-2 py-0.5 text-sm ${
            r.key === "customer_supplier" ? "border border-ink-2 text-ink" : "bg-accent-soft text-accent"
          }`}
        >
          {r.label}
        </span>
      ))}
    </div>
  );
}

function Workflow({ it, q, actor, onSaved, compact }: { it: QueueItem; q: Queue; actor: string; onSaved: () => void; compact?: boolean }) {
  const [err, setErr] = useState<string | null>(null);
  const save = async (patch: Parameters<typeof api.saveReview>[2]) => {
    setErr(null);
    try {
      await api.saveReview(it.trade_id, actor, patch);
      onSaved();
    } catch (e) {
      setErr(e instanceof Error ? e.message : t.saveError);
    }
  };
  const id = `w-${it.deal_id}`;
  return (
    <div className={compact ? "flex flex-col gap-2" : "flex flex-col gap-2"}>
      <label className="sr-only" htmlFor={`${id}-s`}>{t.status}</label>
      <select id={`${id}-s`} className={`${select} w-full`} value={it.review.status}
        onChange={(e) => save({ status: e.target.value })}>
        {q.statuses.map((s) => (
          <option key={s.key} value={s.key} disabled={s.key === "toxtatish" && it.review.urgent}>
            {s.label}
          </option>
        ))}
      </select>
      <label className="sr-only" htmlFor={`${id}-a`}>{t.assignee}</label>
      <select id={`${id}-a`} className={`${select} w-full`} value={it.review.assignee ?? ""}
        onChange={(e) => (e.target.value ? save({ assignee: e.target.value }) : save({ clear_assignee: true }))}>
        <option value="">{t.unassigned}</option>
        {Array.from({ length: q.settings.staff }, (_, i) => (
          <option key={i} value={t.inspector(i + 1)}>{t.inspector(i + 1)}</option>
        ))}
      </select>
      {err && <p role="alert" className="text-sm text-risk-red-ink">{err}</p>}
    </div>
  );
}

function Details({ it, actor, onSaved }: { it: QueueItem; actor: string; onSaved: () => void }) {
  const [comment, setComment] = useState(it.review.comment);
  const [err, setErr] = useState<string | null>(null);
  const [ok, setOk] = useState(false);
  useEffect(() => setComment(it.review.comment), [it.review.comment]);
  const id = `d-${it.deal_id}`;
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
      <div>
        <label htmlFor={`${id}-c`} className="mb-1 block text-sm font-semibold text-ink-2">{t.comment}</label>
        <textarea id={`${id}-c`} rows={3} maxLength={2000} value={comment} placeholder={t.commentPlaceholder}
          onChange={(e) => { setComment(e.target.value); setOk(false); }}
          className="w-full rounded-md border border-line-strong bg-surface px-3 py-2 text-[15px] hover:border-faint" />
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <button type="button" disabled={comment === it.review.comment}
            onClick={async () => {
              setErr(null);
              try {
                await api.saveReview(it.trade_id, actor, { comment });
                setOk(true);
                onSaved();
              } catch (e) {
                setErr(e instanceof Error ? e.message : t.saveError);
              }
            }}
            className="inline-flex h-11 items-center rounded-md bg-accent px-4 font-semibold text-white hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50">
            {t.saveComment}
          </button>
          <label className="inline-flex min-h-11 cursor-pointer items-center gap-2 text-[15px]">
            <input type="checkbox" className="size-5 accent-[#1F5FD1]" checked={it.review.urgent}
              onChange={async (e) => {
                setErr(null);
                try {
                  await api.saveReview(it.trade_id, actor, { urgent: e.target.checked });
                  onSaved();
                } catch (x) {
                  setErr(x instanceof Error ? x.message : t.saveError);
                }
              }} />
            {t.urgent}
          </label>
          <span className="text-sm text-muted">{t.urgentHint}</span>
          {ok && <span role="status" className="text-sm text-muted">{t.saved}</span>}
        </div>
        {err && <p role="alert" className="mt-2 text-sm text-risk-red-ink">{err}</p>}
      </div>
      <div className="space-y-2 text-sm">
        <p><span className="text-muted">{uz.fields.customer}:</span> {it.customer_name}</p>
        <p><span className="text-muted">{uz.fields.date}:</span> <span className="tnum">{fmtDateTime(it.protocol_date)}</span></p>
        {it.routing.map((r) => (
          <p key={r.key}><span className="text-muted">{r.label}:</span> {r.note}</p>
        ))}
        {it.review.commission.length > 0 && (
          <div>
            <p className="font-semibold text-ink-2">{t.commissionActions}</p>
            <ul className="mt-1 space-y-1">
              {it.review.commission.map((c) => (
                <li key={c.ts + c.action}>
                  <span className="tnum text-muted">{fmtDateTime(c.ts)}</span> {c.label}
                  {c.comment && <span className="text-muted">: {c.comment}</span>}
                </li>
              ))}
            </ul>
          </div>
        )}
        {it.review.updated_by && (
          <p className="text-muted">{it.review.updated_by}, <span className="tnum">{fmtDateTime(it.review.updated_at)}</span></p>
        )}
        <Link to={lotHref(it)} className="inline-flex h-11 items-center font-semibold text-accent hover:underline">{t.openCard}</Link>
      </div>
    </div>
  );
}

function SlotTag({ it }: { it: QueueItem }) {
  return (
    <div className="mt-1 flex flex-wrap gap-1.5 text-sm">
      {it.overdue && <span className="font-semibold text-risk-red-ink">{t.overdue}</span>}
      {it.slot === "today" && <span className="text-accent">{t.slotToday}</span>}
      {it.slot === "waiting" && <span className="text-muted">{t.slotWaiting}</span>}
      {it.review.urgent && <span className="text-ink-2">{t.urgent}</span>}
    </div>
  );
}

function QueueTable({ q, actor, onSaved }: { q: Queue; actor: string; onSaved: () => void }) {
  const [open, setOpen] = useState<number | null>(null);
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
              <th scope="col" className="w-[230px] px-2 py-2.5 font-semibold">{t.status} / {t.assignee}</th>
              <th scope="col" className="py-2.5 pl-2 pr-4"><span className="sr-only">{t.details}</span></th>
            </tr>
          </thead>
          <tbody>
            {q.items.map((it) => (
              <Fragment key={it.deal_id}>
                <tr className={`border-b border-line align-top ${it.overdue ? "bg-risk-red-soft/40" : ""}`}>
                  <td className="py-3 pl-4 pr-2">
                    <RiskBadge level={it.risk_level} score={it.risk_score} size="sm" />
                    <SlotTag it={it} />
                  </td>
                  <td className="max-w-[300px] px-2 py-3">
                    <Link to={lotHref(it)} className="font-semibold text-accent tnum hover:underline">{it.lot_number}</Link>
                    <p className="line-clamp-2 text-sm text-ink-2" title={it.title}>{it.title}</p>
                    <p className="line-clamp-1 text-sm text-muted" title={`${it.customer_name} — ${it.winner_name}`}>
                      {it.customer_name}
                    </p>
                    <p className="line-clamp-1 text-sm text-muted">{uz.fields.winner}: {it.winner_name || "—"}</p>
                  </td>
                  <td className="whitespace-nowrap px-2 py-3 text-right tnum">{fmtMoney(it.contract_amount)}</td>
                  <td className="whitespace-nowrap px-2 py-3 tnum">
                    {fmtHours(it.hours_since)}
                    <p className="text-sm text-faint">{fmtDate(it.protocol_date)}</p>
                  </td>
                  <td className="max-w-[260px] px-2 py-3">
                    <p className="line-clamp-3 text-sm text-ink-2">{it.top_reason || "—"}</p>
                  </td>
                  <td className="max-w-[170px] px-2 py-3"><RoutingTags it={it} /></td>
                  <td className="px-2 py-3"><Workflow it={it} q={q} actor={actor} onSaved={onSaved} /></td>
                  <td className="py-3 pl-2 pr-4">
                    <button type="button" aria-expanded={open === it.deal_id}
                      onClick={() => setOpen(open === it.deal_id ? null : it.deal_id)}
                      className="inline-flex h-11 items-center rounded-md px-3 font-semibold text-accent hover:bg-accent-soft">
                      {open === it.deal_id ? t.hide : t.details}
                    </button>
                  </td>
                </tr>
                {open === it.deal_id && (
                  <tr className="border-b border-line bg-canvas">
                    <td colSpan={8} className="px-4 py-4"><Details it={it} actor={actor} onSaved={onSaved} /></td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="divide-y divide-line lg:hidden">
        {q.items.map((it) => (
          <li key={it.deal_id} className="space-y-2 px-4 py-4">
            <div className="flex items-start justify-between gap-3">
              <Link to={lotHref(it)} className="font-semibold text-accent tnum">{it.lot_number}</Link>
              <RiskBadge level={it.risk_level} score={it.risk_score} size="sm" />
            </div>
            <p className="line-clamp-2 text-[15px]">{it.title}</p>
            <p className="text-sm text-muted">{it.customer_name}</p>
            <p className="text-sm tnum">{fmtMoney(it.contract_amount)}, {fmtHours(it.hours_since)}</p>
            <SlotTag it={it} />
            {it.top_reason && <p className="text-sm text-ink-2">{it.top_reason}</p>}
            <RoutingTags it={it} />
            <Workflow it={it} q={q} actor={actor} onSaved={onSaved} compact />
            <button type="button" aria-expanded={open === it.deal_id} onClick={() => setOpen(open === it.deal_id ? null : it.deal_id)}
              className="inline-flex h-11 items-center rounded-md px-3 font-semibold text-accent hover:bg-accent-soft">
              {open === it.deal_id ? t.hide : t.details}
            </button>
            {open === it.deal_id && <Details it={it} actor={actor} onSaved={onSaved} />}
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
              <p className="text-ink-2">{e.details}</p>
            </li>
          ))}
        </ol>
      )}
    </Panel>
  );
}

export default function Nazorat() {
  const { mask } = useMask();
  const [actor, setActor] = useState(readActor);
  const [win, setWin] = useState(14);
  const [level, setLevel] = useState<string>("qizil");
  const [offset, setOffset] = useState(0);
  const { data: q, error, loading, reload } = useApi(
    (s) => api.queue({ window: win, level: level === "all" ? undefined : level, limit: LIMIT, offset }, mask, s),
    `${win}-${level}-${offset}-${mask}`,
  );
  useEffect(() => {
    try {
      window.localStorage.setItem(ACTOR_KEY, actor);
    } catch {
      /* storage unavailable */
    }
  }, [actor]);

  const staff = q?.settings.staff ?? 10;
  const actors = [t.head, ...Array.from({ length: staff }, (_, i) => t.inspector(i + 1))];
  const seg = (active: boolean) =>
    `flex h-11 flex-1 items-center justify-center whitespace-nowrap rounded-[5px] px-3 text-[15px] font-semibold ${
      active ? "bg-surface text-ink ring-1 ring-line-strong shadow-[0_1px_2px_rgba(22,26,33,0.06)]" : "text-muted hover:text-ink"
    }`;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-3xl">
          <h1 className="text-[28px] font-semibold leading-tight tracking-tight sm:text-[32px]">{t.title}</h1>
          <p className="mt-1 text-muted">{t.lead}</p>
        </div>
        <div>
          <label htmlFor="n-actor" className="mb-1 block text-sm font-semibold text-ink-2">{t.actor}</label>
          <select id="n-actor" value={actors.includes(actor) ? actor : t.head} onChange={(e) => setActor(e.target.value)}
            className={`${select} w-56`} aria-describedby="n-actor-hint">
            {actors.map((a) => <option key={a}>{a}</option>)}
          </select>
          <p id="n-actor-hint" className="mt-1 text-sm text-muted">{t.actorHint}</p>
        </div>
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
            className="grid grid-cols-1 gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 xl:grid-cols-5 [&>*]:bg-surface">
            <Kpi label={t.kpiAwaiting} value={fmtInt(q.kpis.awaiting)} note={win ? t.window14 : t.windowAll} />
            <Kpi label={t.kpiRed} value={fmtInt(q.kpis.red)} note={t.kpiRedNote} tone="red" />
            <Kpi label={t.kpiQueue} value={`${fmtInt(q.kpis.queue_today)} / ${fmtInt(q.kpis.capacity)}`} note={t.kpiQueueNote(fmtInt(q.kpis.waiting))} />
            <Kpi label={t.kpiOverdue} value={fmtInt(q.kpis.overdue)} note={t.kpiOverdueNote(q.settings.sla_hours)} tone={q.kpis.overdue ? "red" : undefined} />
            <Kpi label={t.kpiValue} value={fmtMoney(q.kpis.reviewed_amount)} note={t.kpiValueNote(fmtInt(q.kpis.reviewed_count), fmtMoney(q.kpis.stopped_amount))} />
          </section>

          <div className="grid gap-6 lg:grid-cols-2">
            <CapacityPanel q={q} actor={actor} onSaved={reload} />
            <LoadChart q={q} />
          </div>

          <Panel
            title={t.queue}
            note={t.queueNote}
            bodyClassName=""
            actions={
              <div className="flex flex-wrap gap-2">
                <div className="flex rounded-md border border-line-strong bg-canvas p-0.5" role="group" aria-label={uz.lots.level}>
                  <button type="button" aria-pressed={level === "qizil"} className={seg(level === "qizil")} onClick={() => { setLevel("qizil"); setOffset(0); }}>{t.onlyRed}</button>
                  <button type="button" aria-pressed={level === "all"} className={seg(level === "all")} onClick={() => { setLevel("all"); setOffset(0); }}>{t.all}</button>
                </div>
                <div className="flex rounded-md border border-line-strong bg-canvas p-0.5" role="group" aria-label={t.hours}>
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
                      <button type="button" onClick={() => setWin(0)}
                        className="inline-flex h-11 items-center rounded-md bg-accent px-4 font-semibold text-white hover:bg-accent-hover">
                        {t.windowAll}
                      </button>
                    ) : undefined} />
                </div>
              ) : (
                <>
                  <QueueTable q={q} actor={actor} onSaved={reload} />
                  <Pagination total={q.total} limit={LIMIT} offset={offset} onChange={setOffset} />
                </>
              )}
            </div>
          </Panel>

          <AuditLog entries={q.audit} />

          <p className="text-sm text-muted">
            {q.kpis.unscored > 0 && <>{t.unscoredNote(fmtInt(q.kpis.unscored))} </>}
            {q.disclaimer}
          </p>
        </>
      )}
    </div>
  );
}
