import { Link, useNavigate } from "react-router-dom";
import type { LotItem } from "../api";
import { fmtDate, fmtInt, fmtMoney, fmtPct } from "../format";
import { uz } from "../i18n/uz";
import { RiskBadge, ScoreBar } from "./Risk";

export function lotHref(l: { trade_id: number; deal_id: number }) {
  return `/lots/${l.trade_id}?deal=${l.deal_id}`;
}

/** Risky-lots table on ≥ md screens, stacked cards on phones. */
export default function LotTable({ items, showSignal = true }: { items: LotItem[]; showSignal?: boolean }) {
  const nav = useNavigate();
  return (
    <>
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full border-collapse text-left text-[15px]">
          <thead>
            <tr className="border-b border-line text-sm text-muted">
              <th scope="col" className="py-2.5 pl-4 pr-3 font-semibold">{uz.risk.score}</th>
              <th scope="col" className="px-3 py-2.5 font-semibold">{uz.fields.lot}</th>
              <th scope="col" className="px-3 py-2.5 font-semibold">{uz.fields.customer}</th>
              <th scope="col" className="px-3 py-2.5 font-semibold">{uz.fields.winner}</th>
              <th scope="col" className="px-3 py-2.5 text-right font-semibold">{uz.fields.contractPrice}</th>
              <th scope="col" className="px-3 py-2.5 text-right font-semibold">{uz.fields.participants}</th>
              {showSignal && <th scope="col" className="px-3 py-2.5 pr-4 font-semibold">{uz.fields.signal}</th>}
            </tr>
          </thead>
          <tbody>
            {items.map((l) => (
              <tr
                key={l.deal_id}
                onClick={(e) => {
                  if ((e.target as HTMLElement).closest("a")) return;
                  nav(lotHref(l));
                }}
                className="cursor-pointer border-b border-line align-top last:border-b-0 hover:bg-canvas"
              >
                <td className="py-3 pl-4 pr-3">
                  <ScoreBar score={l.risk_score} level={l.risk_level} />
                </td>
                <td className="max-w-[300px] px-3 py-3">
                  <Link to={lotHref(l)} className="font-semibold text-accent tnum hover:underline">
                    {l.lot_number}
                  </Link>
                  <p className="line-clamp-2 text-sm text-ink-2" title={l.title}>
                    {l.title}
                  </p>
                  <p className="text-sm text-faint tnum">{fmtDate(l.protocol_date)}</p>
                </td>
                <td className="max-w-[220px] px-3 py-3">
                  <p className="line-clamp-2 text-sm" title={l.customer_name}>
                    {l.customer_name}
                  </p>
                </td>
                <td className="max-w-[200px] px-3 py-3">
                  <p className="line-clamp-2 text-sm" title={l.winner_name}>
                    {l.winner_name || "—"}
                  </p>
                </td>
                <td className="whitespace-nowrap px-3 py-3 text-right tnum">
                  {fmtMoney(l.contract_amount)}
                  <p className="text-sm text-faint">
                    {uz.fields.priceDrop.toLowerCase()} {fmtPct(l.price_drop)}
                  </p>
                </td>
                <td className="px-3 py-3 text-right tnum">{fmtInt(l.n_participants)}</td>
                {showSignal && (
                  <td className="max-w-[300px] px-3 py-3 pr-4">
                    <p className="line-clamp-2 text-sm text-ink-2">{l.top_reason || "—"}</p>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ul className="divide-y divide-line md:hidden">
        {items.map((l) => (
          <li key={l.deal_id}>
            <Link to={lotHref(l)} className="block px-4 py-4 hover:bg-canvas">
              <div className="flex items-center justify-between gap-3">
                <span className="font-semibold text-accent tnum">{l.lot_number}</span>
                <RiskBadge level={l.risk_level} score={l.risk_score} size="sm" />
              </div>
              <p className="mt-1 line-clamp-2 text-[15px] text-ink">{l.title}</p>
              <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5 text-sm">
                <dt className="text-muted">{uz.fields.customer}</dt>
                <dd className="truncate">{l.customer_name}</dd>
                <dt className="text-muted">{uz.fields.winner}</dt>
                <dd className="truncate">{l.winner_name || "—"}</dd>
                <dt className="text-muted">{uz.fields.contractPrice}</dt>
                <dd className="tnum">{fmtMoney(l.contract_amount)}</dd>
              </dl>
              {showSignal && l.top_reason && <p className="mt-2 text-sm text-ink-2">{l.top_reason}</p>}
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

export function Pagination({
  total,
  limit,
  offset,
  onChange,
}: {
  total: number;
  limit: number;
  offset: number;
  onChange: (offset: number) => void;
}) {
  const page = Math.floor(offset / limit) + 1;
  const pages = Math.max(1, Math.ceil(total / limit));
  const btn =
    "inline-flex h-11 min-w-11 items-center justify-center rounded-md border border-line-strong bg-surface px-3 font-semibold text-ink hover:bg-canvas disabled:cursor-not-allowed disabled:opacity-40";
  return (
    <nav aria-label={uz.common.page} className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-4 py-3">
      <span className="text-sm text-muted tnum">
        {uz.common.page} {fmtInt(page)} / {fmtInt(pages)}
      </span>
      <div className="flex gap-2">
        <button type="button" className={btn} disabled={page <= 1} onClick={() => onChange(Math.max(0, offset - limit))}>
          {uz.common.prev}
        </button>
        <button type="button" className={btn} disabled={page >= pages} onClick={() => onChange(offset + limit)}>
          {uz.common.next}
        </button>
      </div>
    </nav>
  );
}
