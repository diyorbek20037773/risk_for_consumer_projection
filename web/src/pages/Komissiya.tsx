import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, type CommissionReport } from "../api";
import { Panel } from "../components/Panel";
import { RiskBadge } from "../components/Risk";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDateTime, fmtInt, fmtMoneyExact, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";
import { Bidders } from "./LotCard";

const t = uz.komissiya;
const CURRENT_STEP = 3; // "Risk tekshiruvi" — the check happens before the protocol is finalised and the contract signed
const select = "h-11 w-full rounded-md border border-line-strong bg-surface px-3 text-[15px] text-ink hover:border-faint";

function Stepper() {
  return (
    <ol className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6" aria-label="Xarid jarayoni">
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
            <span className={`text-sm tnum ${cur ? "text-accent" : "text-muted"}`}>{i + 1}-bosqich</span>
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
  const btn = "inline-flex h-11 items-center justify-center rounded-md px-4 text-[15px] font-semibold disabled:cursor-not-allowed disabled:opacity-50";
  return (
    <Panel title={t.actions}>
      <label htmlFor="k-comment" className="mb-1 block text-sm font-semibold text-ink-2">{t.commentLabel}</label>
      <textarea id="k-comment" rows={3} maxLength={2000} value={comment} onChange={(e) => setComment(e.target.value)}
        aria-describedby="k-comment-hint"
        className="w-full rounded-md border border-line-strong bg-surface px-3 py-2 text-[15px] hover:border-faint" />
      <p id="k-comment-hint" className="mt-1 text-sm text-muted">{t.commentHint}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" disabled={busy} onClick={() => run("explain")} className={`${btn} bg-accent text-white hover:bg-accent-hover`}>
          {t.actExplain}
        </button>
        <button type="button" disabled={busy} onClick={() => run("refer")} className={`${btn} border border-line-strong bg-surface hover:bg-canvas`}>
          {t.actRefer}
        </button>
        <button type="button" disabled={busy || !comment.trim()} onClick={() => run("no_risk")} className={`${btn} border border-line-strong bg-surface hover:bg-canvas`}>
          {t.actNoRisk}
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
              <li key={c.ts + c.action}>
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

function Report({ r, onDone }: { r: CommissionReport; onDone: () => void }) {
  const red = r.risk_level === "qizil";
  return (
    <div className="space-y-6">
      <section className={`rounded-lg border bg-surface p-5 ${red ? "border-risk-red/50" : "border-line"}`}>
        <p className="text-sm text-muted">{uz.fields.lotNumber} <span className="tnum">{r.lot_number}</span></p>
        <h2 className="mt-0.5 text-xl font-semibold leading-snug">{r.title}</h2>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <RiskBadge level={r.risk_level} score={r.risk_score} size="lg" />
          <span className="text-[15px] font-semibold text-ink-2">{red ? uz.risk.redLong : uz.risk.greenLong}</span>
        </div>
        <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2 text-[15px] sm:grid-cols-4">
          <div><dt className="text-sm text-muted">{uz.fields.startPrice}</dt><dd className="tnum">{fmtMoneyExact(r.start_amount)}</dd></div>
          <div><dt className="text-sm text-muted">{uz.fields.contractPrice}</dt><dd className="tnum">{fmtMoneyExact(r.contract_amount)}</dd></div>
          <div><dt className="text-sm text-muted">{uz.fields.priceDrop}</dt><dd className="tnum">{fmtPct(r.price_drop)}</dd></div>
          <div><dt className="text-sm text-muted">{uz.fields.participants}</dt><dd className="tnum">{fmtInt(r.n_participants)}</dd></div>
        </dl>
      </section>

      {r.mode === "committee_review" ? (
        <div className="rounded-lg border border-line bg-surface p-5">
          <p className="text-lg font-semibold">{t.committeeReview}</p>
          <p className="mt-1 text-muted">{t.committeeReviewHint}</p>
        </div>
      ) : (
        <>
          <Panel title={t.signals} note={t.signalsNote}>
            {r.reasons.length ? (
              <ol className="space-y-3">
                {r.reasons.map((x, i) => (
                  <li key={x} className="flex gap-3">
                    <span aria-hidden className={`flex size-7 shrink-0 items-center justify-center rounded-full text-sm font-semibold ${red ? "bg-risk-red-soft text-risk-red-ink" : "bg-canvas text-ink-2"}`}>{i + 1}</span>
                    <span className="text-[17px] leading-relaxed">{x}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="text-muted">{t.noSignals}</p>
            )}
            <div className={`mt-5 rounded-md border-l-4 bg-canvas px-4 py-3 ${red ? "border-risk-red" : "border-risk-green"}`}>
              <p className="text-sm font-semibold text-ink-2">{uz.lot.recommendation}</p>
              <p className="mt-0.5 text-[15px]">{r.recommendation.text}</p>
              {r.recommendation.notes.map((n) => <p key={n} className="mt-1 text-sm text-muted">{n}</p>)}
            </div>
          </Panel>
          <Panel title={uz.lot.bidders} note={uz.lot.biddersNote}>
            <Bidders protocol={r.protocol} linkCompanies={false} />
          </Panel>
        </>
      )}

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
        <h1 className="text-[28px] font-semibold leading-tight tracking-tight sm:text-[32px]">{t.title}</h1>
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
                    {c.customer_name.slice(0, 70)} ({t.lotsCount(c.lots, c.red)})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="k-lot" className="mb-1 block text-sm font-semibold text-ink-2">{t.lot}</label>
              <select id="k-lot" className={select} value={lotKey} disabled={!lots.length} onChange={(e) => set({ lot: e.target.value })}>
                {lots.map((l) => (
                  <option key={l.deal_id} value={`${l.trade_id}:${l.deal_id}`}>
                    {l.risk_level === "qizil" ? uz.risk.red : uz.risk.green} {l.risk_score} — {l.lot_number} — {l.title.slice(0, 60)}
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
