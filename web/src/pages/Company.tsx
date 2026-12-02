import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, type Company as CompanyData } from "../api";
import { ButtonLink } from "../components/Buttons";
import LotTable from "../components/LotTable";
import { Panel } from "../components/Panel";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDate, fmtInt, fmtMoney, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";

function Stat({ label, value, tone }: { label: string; value: string; tone?: "red" }) {
  return (
    <div className="px-4 py-4 sm:px-5">
      <p className="text-sm text-muted">{label}</p>
      <p className={`mt-0.5 text-[28px] font-semibold leading-tight tnum ${tone === "red" ? "text-risk-red-ink" : "text-ink"}`}>{value}</p>
    </div>
  );
}

function StatBand({ children }: { children: ReactNode }) {
  return (
    <div className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line lg:grid-cols-4 [&>*]:bg-surface">
      {children}
    </div>
  );
}

function Supplier({ c, id }: { c: NonNullable<CompanyData["supplier"]>; id: string }) {
  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h2 className="text-xl font-semibold">{uz.company.asSupplier}</h2>
        <span className="text-sm text-muted tnum">
          {fmtDate(c.first_date)} – {fmtDate(c.last_date)}
        </span>
      </div>
      <StatBand>
        <Stat label={uz.company.wins} value={fmtInt(c.wins)} />
        <Stat label={uz.company.redLots} value={fmtInt(c.red_lots)} tone={c.red_lots > 0 ? "red" : undefined} />
        <Stat label={uz.company.amount} value={fmtMoney(c.amount)} />
        <Stat label={uz.company.avgDrop} value={fmtPct(c.avg_price_drop)} />
      </StatBand>
      <div className="grid gap-6 lg:grid-cols-5">
        <Panel title={uz.company.topCustomers} className="lg:col-span-2" bodyClassName="">
          <ul className="divide-y divide-line">
            {c.top_customers.map((t) => (
              <li key={t.customer_stir}>
                <Link to={`/companies/${encodeURIComponent(t.customer_stir)}`} className="flex items-baseline justify-between gap-3 px-4 py-3 hover:bg-canvas sm:px-5">
                  <span className="line-clamp-2 text-[15px]">{t.customer_name}</span>
                  <span className="shrink-0 text-sm tnum">
                    {fmtInt(t.wins)}
                    {t.red > 0 && <span className="ml-2 font-semibold text-risk-red-ink">{fmtInt(t.red)} qizil</span>}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel
          title={uz.company.history}
          className="lg:col-span-3"
          bodyClassName=""
          actions={
            <ButtonLink to={`/lots?level=all&winner_stir=${encodeURIComponent(id)}`} variant="ghost">
              {uz.company.allLots}
            </ButtonLink>
          }
        >
          <LotTable items={c.history.slice(0, 15)} showSignal={false} />
        </Panel>
      </div>
    </section>
  );
}

function Customer({ c, id }: { c: NonNullable<CompanyData["customer"]>; id: string }) {
  return (
    <section className="space-y-4">
      <h2 className="text-xl font-semibold">{uz.company.asCustomer}</h2>
      <StatBand>
        <Stat label={uz.company.lotsCount} value={fmtInt(c.lots)} />
        <Stat label={uz.company.redLots} value={fmtInt(c.red_lots)} tone={c.red_lots > 0 ? "red" : undefined} />
        <Stat label={uz.company.amount} value={fmtMoney(c.amount)} />
        <Stat label={uz.company.suppliers} value={fmtInt(c.suppliers)} />
      </StatBand>
      <div className="grid gap-6 lg:grid-cols-5">
        <Panel title={uz.company.topSuppliers} className="lg:col-span-2" bodyClassName="">
          <ul className="divide-y divide-line">
            {c.top_suppliers.map((t) => (
              <li key={t.winner_stir}>
                <Link to={`/companies/${encodeURIComponent(t.winner_stir)}`} className="block px-4 py-3 hover:bg-canvas sm:px-5">
                  <div className="flex items-baseline justify-between gap-3">
                    <span className="line-clamp-1 text-[15px]">{t.winner_name}</span>
                    <span className="shrink-0 text-sm tnum">
                      {fmtInt(t.wins)} <span className="text-muted">({fmtPct(t.share)})</span>
                    </span>
                  </div>
                  <span className="mt-1.5 block h-1.5 w-full rounded-full bg-line" aria-hidden>
                    <span className="block h-full rounded-full bg-accent" style={{ width: `${Math.max(2, t.share * 100)}%` }} />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel
          title={uz.company.history}
          className="lg:col-span-3"
          bodyClassName=""
          actions={
            <ButtonLink to={`/lots?level=all&customer_stir=${encodeURIComponent(id)}`} variant="ghost">
              {uz.company.allLots}
            </ButtonLink>
          }
        >
          <LotTable items={c.history.slice(0, 15)} showSignal={false} />
        </Panel>
      </div>
    </section>
  );
}

function BidderSection({ b }: { b: NonNullable<CompanyData["bidder"]> }) {
  return (
    <section className="space-y-4">
      <h2 className="text-xl font-semibold">{uz.company.asBidder}</h2>
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="grid grid-cols-3 gap-px self-start overflow-hidden rounded-lg border border-line bg-line lg:col-span-2 [&>*]:bg-surface">
          <Stat label={uz.company.protocols} value={fmtInt(b.protocols)} />
          <Stat label={uz.company.wins} value={fmtInt(b.wins)} />
          <Stat label={uz.company.second} value={fmtInt(b.second)} />
        </div>
        <Panel title={uz.company.coBidders} className="lg:col-span-3" bodyClassName="">
          {b.co_bidders.length === 0 ? (
            <p className="px-5 py-4 text-muted">{uz.common.noData}</p>
          ) : (
            <ul className="divide-y divide-line">
              {b.co_bidders.map((p) => (
                <li key={p.node_id}>
                  <Link to={`/companies/${encodeURIComponent(p.node_id)}`} className="flex items-baseline justify-between gap-3 px-4 py-3 hover:bg-canvas sm:px-5">
                    <span className="text-[15px]">{p.name}</span>
                    <span className="shrink-0 text-sm text-muted tnum">
                      {uz.company.coCount}: <span className="font-semibold text-ink">{p.count}</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>
    </section>
  );
}

export default function Company() {
  const { stir = "" } = useParams();
  const { mask } = useMask();
  const { data: c, error, loading, reload } = useApi((s) => api.company(stir, mask, s), `${stir}-${mask}`);

  if (error && !c) {
    if (error instanceof ApiError && error.status === 404) {
      return (
        <EmptyState
          title={uz.company.notFound}
          hint={uz.company.notFoundHint}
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
  if (!c) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-9 w-1/2" />
        <Skeleton className="h-28 w-full" />
        <LoadingBlock rows={6} />
      </div>
    );
  }
  const linkId = c.stir || c.id;
  return (
    <div className={`space-y-8 ${loading ? "opacity-70" : ""}`}>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="text-sm text-muted">{uz.company.title}</p>
          <h1 className="text-[28px] font-semibold leading-tight tracking-tight sm:text-[32px]">{c.name}</h1>
          <p className="mt-1 text-muted">
            {c.stir && (
              <>
                {uz.common.stir} <span className="tnum">{c.stir}</span>
              </>
            )}
            {c.masked && <span className="ml-3 rounded bg-surface px-2 py-0.5 text-sm font-semibold text-muted ring-1 ring-line">{uz.company.masked}</span>}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {(c.stir || c.id) && <ButtonLink to={`/kompaniya/${encodeURIComponent(c.stir || c.id)}`}>{uz.tarmoq.openProfile}</ButtonLink>}
          {c.roles.includes("bidder") && <ButtonLink to={`/graph?company=${encodeURIComponent(c.id)}`}>{uz.company.viewGraph}</ButtonLink>}
        </div>
      </div>
      {c.supplier && <Supplier c={c.supplier} id={linkId} />}
      {c.bidder && <BidderSection b={c.bidder} />}
      {c.customer && <Customer c={c.customer} id={linkId} />}
      <p className="rounded-md border border-line bg-surface px-4 py-3 text-sm text-muted">{c.disclaimer}</p>
    </div>
  );
}
