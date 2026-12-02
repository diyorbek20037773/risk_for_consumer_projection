import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, ApiError, type Bidder, type LotDetail } from "../api";
import { ButtonLink, ExternalButton } from "../components/Buttons";
import { Panel } from "../components/Panel";
import { RiskBadge, RiskRuler } from "../components/Risk";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDateTime, fmtDec, fmtInt, fmtMoney, fmtMoneyExact, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";
import { lotHref } from "../components/LotTable";
import LegalRef from "../components/LegalRef";
import { PairHistoryView, PriceAxis, SubmitTimeline } from "../components/BidCharts";

function EntityLink({ id, name, masked }: { id: string; name: string; masked?: boolean }) {
  if (!id) return <span>{name || "—"}</span>;
  return (
    <Link to={`/companies/${encodeURIComponent(id)}`} className="text-accent hover:underline">
      {name || id}
      {masked && <span className="ml-2 rounded bg-canvas px-1.5 py-0.5 text-xs font-semibold text-muted">{uz.company.masked}</span>}
    </Link>
  );
}

function Facts({ d }: { d: LotDetail }) {
  const rows: [string, ReactNode][] = [
    [uz.fields.customer, <EntityLink id={d.customer_stir} name={d.customer_name} />],
    [uz.fields.winner, <EntityLink id={d.winner_stir} name={d.winner_name} masked={d.winner_masked} />],
    [uz.fields.startPrice, <span className="tnum">{fmtMoneyExact(d.start_amount)}</span>],
    [uz.fields.contractPrice, <span className="tnum">{fmtMoneyExact(d.contract_amount)}</span>],
    [uz.fields.priceDrop, <span className="tnum">{fmtPct(d.price_drop)}</span>],
    [uz.fields.participants, <span className="tnum">{fmtInt(d.n_participants)}</span>],
    [uz.fields.date, <span className="tnum">{fmtDateTime(d.protocol_date)}</span>],
  ];
  if (d.protocol.available && d.protocol.eval_method) {
    rows.push([uz.lot.evalMethod, d.protocol.eval_method]);
  }
  if (d.protocol.available && d.protocol.commission_size) {
    rows.push([uz.lot.commission, <span className="tnum">{d.protocol.commission_size}</span>]);
  }
  return (
    <dl className="grid grid-cols-1 gap-x-6 sm:grid-cols-[minmax(150px,auto)_1fr]">
      {rows.map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="pt-2.5 text-sm text-muted sm:border-b sm:border-line sm:py-2.5">{k}</dt>
          <dd className="border-b border-line pb-2.5 text-[15px] sm:py-2.5">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

function bidderStatus(b: Bidder) {
  if (b.qualified === false) return uz.lot.disqualified;
  if (b.is_winner) return uz.lot.winner;
  if (b.is_reserve) return uz.lot.reserve;
  return uz.lot.qualified;
}

function SignalDot({ on }: { on: boolean }) {
  if (!on) return null;
  return (
    <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-risk-red-ink">
      <span aria-hidden className="size-2 rounded-full bg-risk-red" />
      {uz.lot.signalFlag}
    </span>
  );
}

function BidderHints({ b }: { b: Bidder }) {
  if (b.hints.length === 0) {
    return b.has_signal ? <span className="text-sm text-ink-2">{uz.lot.winnerLotSignal}</span> : <span className="text-faint">—</span>;
  }
  return (
    <ul className="space-y-1">
      {b.hints.map((h) => (
        <li key={h} className="text-sm text-ink-2">
          {h}
        </li>
      ))}
    </ul>
  );
}

function BidderName({ b, link = true }: { b: Bidder; link?: boolean }) {
  if (!link) return <span className="font-semibold">{b.name}</span>;
  return (
    <Link to={`/companies/${encodeURIComponent(b.node_id)}`} className="font-semibold text-accent hover:underline">
      {b.name}
    </Link>
  );
}

export function Bidders({ protocol: p, linkCompanies = true }: { protocol: LotDetail["protocol"]; linkCompanies?: boolean }) {
  if (!p.available || p.bidders.length === 0) {
    return <EmptyState title={uz.lot.noProtocol} hint={uz.lot.noProtocolHint} />;
  }
  return (
    <>
      <div className="hidden overflow-x-auto lg:block">
        <table className="w-full border-collapse text-left text-[15px]">
          <thead>
            <tr className="border-b border-line text-sm text-muted">
              <th scope="col" className="py-2 pr-3 font-semibold">{uz.lot.rank}</th>
              <th scope="col" className="px-3 py-2 font-semibold">{uz.lot.bidder}</th>
              <th scope="col" className="px-3 py-2 text-right font-semibold">{uz.lot.price}</th>
              <th scope="col" className="px-3 py-2 text-right font-semibold">{uz.lot.diff}</th>
              <th scope="col" className="px-3 py-2 text-right font-semibold">{uz.lot.tech}</th>
              <th scope="col" className="px-3 py-2 text-right font-semibold">{uz.lot.final}</th>
              <th scope="col" className="px-3 py-2 font-semibold">{uz.lot.submitted}</th>
              <th scope="col" className="px-3 py-2 font-semibold">{uz.lot.status}</th>
              <th scope="col" className="py-2 pl-3 font-semibold">{uz.lot.hints}</th>
            </tr>
          </thead>
          <tbody>
            {p.bidders.map((b, i) => (
              <tr key={`${b.node_id}-${i}`} className={`border-b border-line align-top last:border-b-0 ${b.is_winner ? "bg-canvas" : ""}`}>
                <td className="py-3 pr-3 text-lg font-semibold tnum">{b.rank ?? "—"}</td>
                <td className="max-w-[220px] px-3 py-3">
                  <BidderName b={b} link={linkCompanies} />
                  <div className="mt-1">
                    <SignalDot on={b.has_signal} />
                  </div>
                </td>
                <td className="whitespace-nowrap px-3 py-3 text-right tnum">{fmtMoneyExact(b.price_total)}</td>
                <td className="whitespace-nowrap px-3 py-3 text-right tnum">{b.is_winner ? "—" : fmtPct(b.price_diff, true)}</td>
                <td className="px-3 py-3 text-right tnum">{fmtDec(b.tech_score)}</td>
                <td className="px-3 py-3 text-right font-semibold tnum">{fmtDec(b.final_score)}</td>
                <td className="whitespace-nowrap px-3 py-3 text-sm tnum">{fmtDateTime(b.submitted_at)}</td>
                <td className="px-3 py-3 text-sm">
                  {bidderStatus(b)}
                  {b.qualified === false && b.disqualify_reason && (
                    <p className="mt-1 line-clamp-3 text-faint" title={b.disqualify_reason}>
                      {b.disqualify_reason}
                    </p>
                  )}
                </td>
                <td className="max-w-[320px] py-3 pl-3">
                  <BidderHints b={b} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="space-y-3 lg:hidden">
        {p.bidders.map((b, i) => (
          <li key={`${b.node_id}-${i}`} className={`rounded-md border border-line p-3 ${b.is_winner ? "bg-canvas" : ""}`}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <span className="mr-2 font-semibold tnum">{b.rank ?? "—"}.</span>
                <BidderName b={b} link={linkCompanies} />
              </div>
              <span className="shrink-0 text-sm text-muted">{bidderStatus(b)}</span>
            </div>
            <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-sm tnum">
              <dt className="text-muted">{uz.lot.price}</dt>
              <dd>{fmtMoneyExact(b.price_total)}</dd>
              <dt className="text-muted">{uz.lot.diff}</dt>
              <dd>{b.is_winner ? "—" : fmtPct(b.price_diff, true)}</dd>
              <dt className="text-muted">{uz.lot.final}</dt>
              <dd>{fmtDec(b.final_score)}</dd>
              <dt className="text-muted">{uz.lot.submitted}</dt>
              <dd>{fmtDateTime(b.submitted_at)}</dd>
            </dl>
            <div className="mt-2 space-y-1">
              <SignalDot on={b.has_signal} />
              <BidderHints b={b} />
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}

function Rules({ d }: { d: LotDetail }) {
  const sorted = [...d.rules].sort((a, b) => Number(b.active) - Number(a.active));
  return (
    <ul className="grid gap-2 sm:grid-cols-2">
      {sorted.map((r) => (
        <li
          key={r.key}
          className={`rounded-md border px-3 py-2.5 ${r.active ? "border-risk-red/40 bg-risk-red-soft" : "border-line bg-surface"}`}
        >
          <div className="flex items-start justify-between gap-3">
            <span className={`text-[15px] font-semibold ${r.active ? "text-ink" : "text-muted"}`}>{r.label}</span>
            <span className={`shrink-0 text-sm ${r.active ? "font-semibold text-risk-red-ink" : "text-faint"}`}>
              {r.active ? uz.lot.ruleOn : uz.lot.ruleOff}
            </span>
          </div>
          <p className="mt-0.5 text-sm text-muted">{r.description}</p>
        </li>
      ))}
    </ul>
  );
}

/** PU review-priority block: a rank among scored protocol lots, never a probability or a verdict. */
function AiPriority({ pu }: { pu: LotDetail["pu"] }) {
  const [done, setDone] = useState<Record<number, boolean>>({});
  return (
    <Panel title={uz.lot.aiTitle}>
      {!pu.available ? (
        <p className="text-muted">{uz.lot.aiNoProtocol}</p>
      ) : (
        <div className="space-y-4">
          <div>
            <span className="inline-flex items-center rounded-full bg-accent-soft px-3 py-1 text-sm font-semibold text-accent">
              {uz.lot.aiBadge(pu.top_pct ?? 100)}
            </span>
            <p className="mt-2 text-sm text-muted">{uz.lot.aiNote}</p>
          </div>
          <div className="grid gap-6 md:grid-cols-2">
            <div>
              <h3 className="mb-2 text-[15px] font-semibold">{uz.lot.aiWhy}</h3>
              <ul className="space-y-1.5">
                {pu.reasons.map((r) => (
                  <li key={r} className="flex gap-2 text-[15px]">
                    <span aria-hidden className="mt-2 size-1.5 shrink-0 rounded-full bg-accent-solid" />
                    {r}
                  </li>
                ))}
              </ul>
            </div>
            <fieldset>
              <legend className="mb-2 text-[15px] font-semibold">{uz.lot.aiChecks}</legend>
              <ul className="space-y-1">
                {pu.checks.map((c, i) => (
                  <li key={c}>
                    <label className="flex min-h-11 cursor-pointer items-start gap-3 py-1.5 text-[15px]">
                      <input
                        type="checkbox"
                        checked={!!done[i]}
                        onChange={(e) => setDone({ ...done, [i]: e.target.checked })}
                        className="mt-0.5 size-5 shrink-0 accent-[var(--color-accent-solid)]"
                      />
                      <span className={done[i] ? "text-muted line-through" : ""}>{c}</span>
                    </label>
                  </li>
                ))}
              </ul>
            </fieldset>
          </div>
        </div>
      )}
    </Panel>
  );
}

export default function LotCard() {
  const { tradeId = "" } = useParams();
  const [sp] = useSearchParams();
  const dealId = sp.get("deal");
  const { mask } = useMask();
  const { data: d, error, loading, reload } = useApi((s) => api.lot(tradeId, dealId, mask, s), `${tradeId}-${dealId}-${mask}`);
  const navigate = useNavigate();
  // Opened by full lot number (or another alias): move to the canonical /lots/<trade_id> URL.
  useEffect(() => {
    if (d && String(d.trade_id) !== tradeId) navigate(`/lots/${d.trade_id}?deal=${d.deal_id}`, { replace: true });
  }, [d, tradeId, navigate]);
  const threshold = d?.red_threshold ?? null;

  if (error && !d) {
    if (error instanceof ApiError && error.status === 404) {
      return (
        <EmptyState
          title={uz.lot.notFound}
          hint={uz.lot.notFoundHint}
          action={
            <ButtonLink to="/lots" variant="primary">
              {uz.lot.toList}
            </ButtonLink>
          }
        />
      );
    }
    return <ErrorState error={error} onRetry={reload} />;
  }
  if (!d) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-2/3" />
        <Skeleton className="h-40 w-full" />
        <LoadingBlock rows={6} />
      </div>
    );
  }

  const red = d.risk_level === "qizil";
  return (
    <article className={`space-y-6 ${loading ? "opacity-70" : ""}`}>
      <div>
        <Link to="/lots" className="inline-flex h-11 items-center text-[15px] font-semibold text-accent hover:underline">
          {uz.lot.backToList}
        </Link>
        <p className="text-sm text-muted">
          {uz.lot.title}, {uz.fields.lotNumber.toLowerCase()} <span className="tnum">{d.lot_number}</span>
        </p>
        <h1 className="mt-1 max-w-4xl text-2xl font-bold leading-snug sm:text-[28px]">{d.title}</h1>
      </div>

      {/* Hero: the verdict and where the score sits on the scale */}
      <section
        aria-label={uz.risk.level}
        className={`rounded-lg border bg-surface p-5 sm:p-6 ${red ? "border-risk-red/50" : "border-line"}`}
      >
        <div className="grid items-end gap-6 lg:grid-cols-[auto_1fr_auto]">
          <div>
            <p className="text-sm text-muted">{uz.risk.score}</p>
            <p className={`figure text-[56px] font-bold leading-none ${red ? "text-risk-red-ink" : "text-risk-green-ink"}`}>
              {d.risk_score}
              <span className="text-2xl font-normal text-faint">/100</span>
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <RiskBadge level={d.risk_level} size="lg" />
              <span className="text-[15px] font-semibold text-ink-2">{red ? uz.risk.redLong : uz.risk.greenLong}</span>
              {d.review && d.review.status !== "yangi" && (
                <span className="inline-flex items-center rounded-full border border-line px-3 py-1 text-sm text-ink-2">
                  {uz.lot.reviewStatus}: {d.review.status_label}
                </span>
              )}
            </div>
            <p className="mt-2 text-sm font-semibold text-ink-2">{d.verdict}</p>
          </div>
          <div className="min-w-0 lg:px-4">
            <RiskRuler score={d.risk_score} level={d.risk_level} threshold={threshold} />
          </div>
          <div className="flex flex-col gap-2 sm:flex-row lg:flex-col">
            <ExternalButton href={api.pdfUrl(d.trade_id, d.deal_id, mask)} variant="primary">
              {uz.lot.sendPdf}
            </ExternalButton>
            {d.winner_stir && <ButtonLink to={`/kompaniya/${encodeURIComponent(d.winner_stir)}`}>{uz.lot.viewGraph}</ButtonLink>}
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-5">
        <Panel title={uz.lot.why} className="lg:col-span-3">
          {d.reason_items.length ? (
            <ol className="space-y-3">
              {d.reason_items.map((r, i) => (
                <li key={`${r.key}-${i}`} className="flex gap-3">
                  <span
                    aria-hidden
                    className={`mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full text-sm font-semibold tnum ${
                      red ? "bg-risk-red-soft text-risk-red-ink" : "bg-surface-2 text-ink-2"
                    }`}
                  >
                    {i + 1}
                  </span>
                  <span className="min-w-0">
                    <span className="block text-[17px] leading-relaxed text-ink">
                      {r.text}
                      <LegalRef code={r.vm653} />
                    </span>
                    {r.check && (
                      <span className="mt-0.5 block text-sm text-ink-2">
                        <span className="font-semibold">{uz.lot.checkPrefix}:</span> {r.check}
                      </span>
                    )}
                  </span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="text-muted">{uz.lot.whyEmpty}</p>
          )}
          {d.top_anomaly_feature && (
            <p className="mt-4 text-sm text-muted">
              {uz.lot.anomaly}: <span className="text-ink-2">{d.top_anomaly_feature.label}</span>
            </p>
          )}
          <div className={`mt-5 rounded-md border-l-4 bg-canvas px-4 py-3 ${red ? "border-risk-red" : "border-risk-green"}`}>
            <p className="text-sm font-semibold text-ink-2">{uz.lot.recommendation}</p>
            <p className="mt-0.5 text-[15px] text-ink">{d.recommendation.text}</p>
            {d.recommendation.notes.map((n) => (
              <p key={n} className="mt-1 text-sm text-muted">
                {n}
              </p>
            ))}
          </div>
        </Panel>
        <Panel title={uz.lot.facts} className="lg:col-span-2" bodyClassName="px-4 pb-2 sm:px-5">
          <Facts d={d} />
          <a
            href={d.lot_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-2 inline-flex h-11 items-center text-[15px] font-semibold text-accent hover:underline"
          >
            {uz.common.openSource}
          </a>
        </Panel>
      </div>

      {d.protocol.available && d.protocol.bidders.length > 0 && (
        <>
          <div className="grid gap-6 xl:grid-cols-2">
            <Panel title={uz.bids.priceTitle} note={uz.bids.priceNote}>
              <PriceAxis bidders={d.protocol.bidders} start={d.protocol.start_amount ?? d.start_amount} tone="committee"
                decorativeSignal={d.decorative_signal} />
            </Panel>
            <Panel title={uz.bids.timeTitle} note={uz.bids.timeNote}>
              <SubmitTimeline bidders={d.protocol.bidders} />
            </Panel>
          </div>
          {d.pair.available && (
            <Panel title={uz.bids.pairTitle} note={uz.bids.pairNote}>
              <PairHistoryView pair={d.pair} tone="committee" />
            </Panel>
          )}
        </>
      )}

      <AiPriority pu={d.pu} />

      <Panel title={uz.lot.bidders} note={uz.lot.biddersNote}>
        <Bidders protocol={d.protocol} />
      </Panel>

      <Panel title={uz.lot.rules} note={uz.lot.rulesNote}>
        <Rules d={d} />
      </Panel>

      {d.other_deals.length > 0 && (
        <Panel title={uz.lot.otherDeals} bodyClassName="">
          <ul className="divide-y divide-line">
            {d.other_deals.map((o) => (
              <li key={o.deal_id}>
                <Link to={lotHref({ trade_id: d.trade_id, deal_id: o.deal_id })} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-canvas sm:px-5">
                  <span className="text-[15px]">{o.winner_name}</span>
                  <span className="flex items-center gap-3">
                    <span className="text-sm text-muted tnum">{fmtMoney(o.contract_amount)}</span>
                    <RiskBadge level={o.risk_level} score={o.risk_score} size="sm" />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Panel>
      )}

      <p className="rounded-md border border-line bg-surface px-4 py-3 text-sm text-muted">
        {d.disclaimer} {uz.footer.sources}.
      </p>
    </article>
  );
}
