import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { fmtInt } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";

/* Simple line icons (24px grid, currentColor). */
const ICONS: Record<string, ReactNode> = {
  nazorat: (
    <path d="M9 5h6M9 3h6a1 1 0 0 1 1 1v1H8V4a1 1 0 0 1 1-1ZM6 5h12v16H6zM9 11l2 2 4-4M9 17h6" />
  ),
  lots: <path d="M4 6h16M4 12h16M4 18h10M18 16l2 2 2-2" />,
  tarmoq: (
    <>
      <circle cx="6" cy="6" r="2.5" />
      <circle cx="18" cy="7" r="2.5" />
      <circle cx="12" cy="18" r="2.5" />
      <path d="M8.2 7.1 15.6 6.8M7.4 8.1l3.5 7.7M16.8 9.2l-3.6 6.7" />
    </>
  ),
  xarita: <path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Zm0 0v14m6-12v14" />,
  tahlil: <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />,
  komissiya: (
    <>
      <circle cx="9" cy="8" r="3" />
      <path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 4.5a3 3 0 0 1 0 6M18 14c2 .8 3 2.9 3 6" />
    </>
  ),
  about: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v6M12 7.5v.01" />
    </>
  ),
};

function Card({ k, to, count, unit }: { k: string; to: string; count?: number | null; unit?: string }) {
  const nav = uz.nav as unknown as Record<string, string>;
  const svc = (uz.services as unknown as Record<string, { desc: string; unit: string }>)[k];
  return (
    <Link to={to} className="panel card-hover group flex min-h-[148px] flex-col gap-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <span aria-hidden className="flex size-12 items-center justify-center rounded-lg bg-accent-soft text-accent">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            {ICONS[k]}
          </svg>
        </span>
        {count !== undefined && (
          <span className="text-right">
            <span className="figure block text-2xl font-bold text-ink">{count === null ? "—" : fmtInt(count)}</span>
            {unit && <span className="block text-xs text-muted">{unit}</span>}
          </span>
        )}
      </div>
      <div>
        <h3 className="text-[17px] font-semibold text-ink group-hover:text-accent">{nav[k]}</h3>
        <p className="mt-1 text-sm text-muted">{svc?.desc}</p>
      </div>
    </Link>
  );
}

/** Portal-style section cards for the overview: icon, title, short description and a live count. */
export default function ServiceCards({ redLots }: { redLots: number }) {
  const { mask } = useMask();
  const q = useApi((s) => api.queue({ window: 14, limit: 1, offset: 0 }, mask, s), `sc-q-${mask}`);
  const n = useApi((s) => api.network({ limit_nodes: 10 }, mask, s), `sc-n-${mask}`);
  const k = useApi((s) => api.komCustomers(mask, s), `sc-k-${mask}`);
  const e = useApi((s) => api.eda(true, s), "sc-eda");
  return (
    <section aria-label={uz.overview.sections}>
      <h2 className="mb-3 text-lg font-semibold">{uz.overview.sections}</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Card k="nazorat" to="/nazorat" count={q.data ? q.data.kpis.red : null} unit={uz.services.nazorat.unit} />
        <Card k="lots" to="/lots" count={redLots} unit={uz.services.lots.unit} />
        <Card k="tarmoq" to="/tarmoq" count={n.data ? n.data.metrics.total_nodes ?? n.data.metrics.nodes : null} unit={uz.services.tarmoq.unit} />
        <Card k="xarita" to="/xarita" count={14} unit={uz.services.xarita.unit} />
        <Card k="tahlil" to="/tahlil" count={e.data ? e.data.volumes.protocols : null} unit={uz.services.tahlil.unit} />
        <Card k="komissiya" to="/komissiya" count={k.data ? k.data.customers.length : null} unit={uz.services.komissiya.unit} />
        <Card k="about" to="/haqida" />
      </div>
    </section>
  );
}
