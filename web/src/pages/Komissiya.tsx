import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, type CommissionReport, type SsIndicator } from "../api";
import { Panel } from "../components/Panel";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDateTime, fmtInt, fmtMoneyExact, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";
import { Bidders } from "./LotCard";
import LegalRef from "../components/LegalRef";
import { PairHistoryView, PriceAxis, SubmitTimeline } from "../components/BidCharts";

const t = uz.komissiya;
const CURRENT_STEP = 3; // "Risk tekshiruvi" — the check happens before the protocol is finalised and the contract signed
const select = "h-11 w-full rounded-md border border-line-strong bg-surface px-3 text-[15px] text-ink hover:border-faint";

function Stepper() {
  return (
    <ol className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6" aria-label={t.process}>
      {t.steps.map((s, i) => {
        const done = i < CURRENT_STEP;
        const cur = i === CURRENT_STEP;
        return (
          <li
            key={s}
            aria-current={cur ? "step" : undefined}
            className={`relative rounded-md border px-3 py-2.5 ${
              cur ? "border-accent bg-accent-soft" : done ? "border-line bg-surface" : "border-dashed border-line-strong bg-canvas"
            }`}
          >
            <span className={`text-sm tnum ${cur ? "text-accent" : "text-muted"}`}>{t.stepN(i + 1)}</span>
            <p className={`text-[15px] font-semibold leading-snug ${cur ? "text-accent" : done ? "text-ink" : "text-muted"}`}>
              {s}
              {i === CURRENT_STEP && <span className="font-normal"> (Risk)</span>}
            </p>
            {cur && <p className="mt-0.5 text-sm text-ink-2">{t.stepRiskNote}</p>}
          </li>
        );
      })}
    </ol>
  );
}

function Actions({ r, onDone }: { r: CommissionReport; onDone: () => void }) {
  const [comment, setComment] = useState("");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    setComment("");
    setMsg(null);
  }, [r.trade_id]);
  const run = async (action: string) => {
    setBusy(true);
    setMsg(null);
    try {
      await api.komAction(r.trade_id, action, comment);
      setMsg({ ok: true, text: t.done });
      setComment("");
      onDone();
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : uz.nazorat.saveError });
    } finally {
      setBusy(false);
    }
  };
  const btn = "inline-flex min-h-11 flex-col items-start justify-center rounded-md px-4 py-1.5 text-left text-[15px] font-semibold disabled:cursor-not-allowed disabled:opacity-50";
  const primary = `${btn} bg-accent-solid text-on-accent hover:bg-accent-solid-hover`;
  const secondary = `${btn} border border-line-strong bg-surface hover:bg-surface-hover`;
  // When bidder signals are strong, asking the bidders first could tip them off: refer to the Committee instead.
  const referFirst = r.recommendation.primary_action === "refer";
  const explainBtn = (
    <button key="explain" type="button" disabled={busy} onClick={() => run("explain")} className={referFirst ? secondary : primary}>
      {t.actExplain}
    </button>
  );
  const referBtn = (
    <button key="refer" type="button" disabled={busy} onClick={() => run("refer")} className={referFirst ? primary : secondary}>
      <span>{t.actRefer}</span>
      <span className="text-xs font-normal opacity-90">{t.actReferNote}</span>
    </button>
  );
  return (
    <Panel title={t.actions}>
      <label htmlFor="k-comment" className="mb-1 block text-sm font-semibold text-ink-2">{t.commentLabel}</label>
      <textarea id="k-comment" rows={3} maxLength={2000} value={comment} onChange={(e) => setComment(e.target.value)}
        aria-describedby="k-comment-hint"
        className="w-full rounded-md border border-line-strong px-3 py-2 text-[15px] hover:border-faint" />
      <p id="k-comment-hint" className="mt-1 text-sm text-muted">{t.commentHint}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        {referFirst ? [referBtn, explainBtn] : [explainBtn, referBtn]}
        <button type="button" disabled={busy || !comment.trim()} onClick={() => run("no_risk")} className={secondary}>
          <span>{t.actNoRisk}</span>
          <span className="text-xs font-normal opacity-90">{t.actNoRiskNote}</span>
        </button>
      </div>
      {msg && (
        <p role={msg.ok ? "status" : "alert"} className={`mt-3 text-sm ${msg.ok ? "text-ink-2" : "text-risk-red-ink"}`}>{msg.text}</p>
      )}
      {r.commission_actions.length > 0 && (
        <div className="mt-4 border-t border-line pt-3">
          <p className="text-sm font-semibold text-ink-2">{t.history}</p>
          <ul className="mt-1 space-y-1 text-sm">
            {r.commission_actions.map((c) => (
              <li key={c.ts + c.action} className="break-words">
                <span className="tnum text-muted">{fmtDateTime(c.ts)}</span> {c.label}
                {c.comment && <span className="text-muted">: {c.comment}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </Panel>
  );
}

/** Supplier–supplier indicator. Deliberately not red/green: it is not the binary risk level. */
function SsChip({ ss }: { ss: SsIndicator }) {
  const strong = ss.level === "strong";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-semibold ${
        strong ? "bg-accent-solid text-on-accent" : ss.level === "some" ? "bg-accent-soft text-accent" : "bg-surface-2 text-muted"
      }`}
    >
      {ss.level === "noprot" ? t.noProtocol : `${t.ssTitle}: ${ss.label}`}
    </span>
  );
}

/** Route A (supplier–supplier) check steps; ticks are local to this browser view. */
function Checklist({ items }: { items: string[] }) {
  const [done, setDone] = useState<Record<number, boolean>>({});
  return (
    <Panel title={t.checksTitle} note={t.checksNote}>
      <ul className="space-y-1">
        {items.map((c, i) => (
          <li key={c}>
            <label className="flex min-h-11 cursor-pointer items-start gap-3 py-1.5 text-[15px]">
              <input type="checkbox" checked={!!done[i]} onChange={(e) => setDone({ ...done, [i]: e.target.checked })}
                className="mt-0.5 size-5 shrink-0 accent-[var(--color-accent-solid)]" />
              <span className={done[i] ? "text-muted line-through" : ""}>{c}</span>
            </label>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function Report({ r, onDone }: { r: CommissionReport; onDone: () => void }) {
  const { mask } = useMask();
  const last = r.commission_actions[r.commission_actions.length - 1];
  return (
    <div className="space-y-6">
      <section className="panel p-5">
        <p className="text-sm text-muted">{uz.fields.lotNumber} <span className="tnum">{r.lot_number}</span></p>
        <h2 className="mt-0.5 text-xl font-semibold leading-snug">{r.title}</h2>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <SsChip ss={r.ss} />
          {last && (
            <span className="inline-flex items-center rounded-full border border-line px-3 py-1 text-sm text-ink-2">
              {t.lastAction}: {last.label}
            </span>
          )}
          <a
            href={api.komPdfUrl(r.trade_id, r.deal_id, mask)}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-11 items-center rounded-md border border-line-strong bg-surface px-4 text-[15px] font-semibold hover:bg-surface-hover sm:ml-auto"
          >
            {t.pdf}
          </a>
        </div>
        <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2 text-[15px] sm:grid-cols-4">
          <div><dt className="text-sm text-muted">{uz.fields.startPrice}</dt><dd className="tnum">{fmtMoneyExact(r.start_amount)}</dd></div>
          <div><dt className="text-sm text-muted">{uz.fields.contractPrice}</dt><dd className="tnum">{fmtMoneyExact(r.contract_amount)}</dd></div>
          <div><dt className="text-sm text-muted">{uz.fields.priceDrop}</dt><dd className="tnum">{fmtPct(r.price_drop)}</dd></div>
          <div><dt className="text-sm text-muted">{uz.fields.participants}</dt><dd className="tnum">{fmtInt(r.n_participants)}</dd></div>
        </dl>
      </section>

      <Panel title={t.ssTitle} note={t.ssNote}>
        {r.ss.available ? (
          <>
            <p className="text-[15px] text-ink-2">
              {t.ssFlags(r.ss.count, r.ss.total)}
              {r.ss.score !== undefined && r.ss.score !== null && (
                <span className="ml-3 text-muted">
                  {t.ssScore}: <span className="figure font-semibold text-ink">{r.ss.score}/100</span>
                </span>
              )}
            </p>
            {r.ss.flags.length ? (
              <ul className="mt-3 space-y-2">
                {r.ss.flags.map((f) => (
                  <li key={f.key} className="flex gap-2.5 text-[16px]">
                    <span aria-hidden className="mt-2 size-2 shrink-0 rounded-full bg-accent-solid" />
                    <span>
                      {f.label}
                      <LegalRef code={f.vm653} />
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-muted">{t.noSignals}</p>
            )}
          </>
        ) : (
          <p className="text-muted">{t.noProtocol}</p>
        )}
        <div className="mt-5 rounded-md border-l-4 border-accent-solid bg-surface-2 px-4 py-3">
          <p className="text-sm font-semibold text-ink-2">{uz.lot.recommendation}</p>
          <p className="mt-0.5 text-[15px]">{r.recommendation.text}</p>
          {r.recommendation.notes.map((n) => (
            <p key={n} className="mt-1 text-sm text-muted">{n}</p>
          ))}
        </div>
      </Panel>

      {r.protocol.available && r.protocol.bidders.length > 0 && (
        <div className="grid gap-6 xl:grid-cols-2">
          <Panel title={uz.bids.priceTitle} note={uz.bids.priceNote}>
            <PriceAxis bidders={r.protocol.bidders} start={r.protocol.start_amount ?? r.start_amount} tone="commission" />
            {r.pair.available && <div className="mt-3"><PairHistoryView pair={r.pair} tone="commission" /></div>}
          </Panel>
          <Panel title={uz.bids.timeTitle} note={uz.bids.timeNote}>
            <SubmitTimeline bidders={r.protocol.bidders} />
          </Panel>
        </div>
      )}

      {r.checks.length > 0 && <Checklist items={r.checks} />}

      <Panel title={uz.lot.bidders} note={uz.lot.biddersNote}>
        <Bidders protocol={r.protocol} linkCompanies={false} />
      </Panel>

      <Actions r={r} onDone={onDone} />
      <p className="rounded-md border border-line bg-surface px-4 py-3 text-sm text-muted">{r.disclaimer} {uz.footer.sources}.</p>
    </div>
  );
}

export default function Komissiya() {
  const { mask } = useMask();
  const [sp, setSp] = useSearchParams();
  const customers = useApi((s) => api.komCustomers(mask, s), `kc-${mask}`);
  const customer = sp.get("customer") || customers.data?.customers[0]?.customer_stir || "";
  const lotsQ = useApi((s) => (customer ? api.komLots(customer, mask, s) : Promise.resolve({ lots: [] })), `kl-${customer}-${mask}`);
  const lots = lotsQ.data?.lots ?? [];
  const lotKey = sp.get("lot") || (lots[0] ? `${lots[0].trade_id}:${lots[0].deal_id}` : "");
  const [tradeId, dealId] = lotKey.split(":");
  const report = useApi(
    (s) => (tradeId ? api.komReport(tradeId, dealId ?? null, mask, s) : Promise.reject(new Error("no lot"))),
    `kr-${lotKey}-${mask}`,
  );
  const set = (patch: Record<string, string | null>) => {
    const n = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(patch)) (v ? n.set(k, v) : n.delete(k));
    setSp(n, { replace: true });
  };

  return (
    <div className="space-y-6">
      <div className="max-w-3xl">
        <h1 className="page-title">{t.title}</h1>
        <p className="mt-1 text-muted">{t.lead}</p>
      </div>
      <Stepper />

      {customers.error && !customers.data ? (
        <ErrorState error={customers.error} onRetry={customers.reload} />
      ) : !customers.data ? (
        <LoadingBlock rows={3} />
      ) : customers.data.customers.length === 0 ? (
        <EmptyState title={t.emptyCustomers} />
      ) : (
        <>
          <div className="grid gap-4 rounded-lg border border-line bg-surface p-4 md:grid-cols-2">
            <div>
              <label htmlFor="k-cust" className="mb-1 block text-sm font-semibold text-ink-2">{t.customer}</label>
              <select id="k-cust" className={select} value={customer} onChange={(e) => set({ customer: e.target.value, lot: null })}>
                {customers.data.customers.map((c) => (
                  <option key={c.customer_stir} value={c.customer_stir}>
                    {c.customer_name.slice(0, 70)} ({t.lotsCount2(c.lots, c.ss_lots)})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="k-lot" className="mb-1 block text-sm font-semibold text-ink-2">{t.lot}</label>
              <select id="k-lot" className={select} value={lotKey} disabled={!lots.length} onChange={(e) => set({ lot: e.target.value })}>
                {lots.map((l) => (
                  <option key={l.deal_id} value={`${l.trade_id}:${l.deal_id}`}>
                    {l.lot_number} — {l.ss.level === "noprot" ? t.noProtocol : l.ss.label} — {l.title.slice(0, 60)}
                  </option>
                ))}
              </select>
            </div>
          </div>
          {report.error && !report.data ? (
            lots.length ? <ErrorState error={report.error} onRetry={report.reload} /> : <Skeleton className="h-40 w-full" />
          ) : !report.data ? (
            <LoadingBlock rows={6} />
          ) : (
            <div className={report.loading ? "opacity-60 transition-opacity" : ""}>
              <Report r={report.data} onDone={report.reload} />
            </div>
          )}
        </>
      )}
    </div>
  );
}
