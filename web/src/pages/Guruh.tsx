import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, type GroupDetail } from "../api";
import { useWidth } from "../components/BidCharts";
import { ButtonLink } from "../components/Buttons";
import { Panel } from "../components/Panel";
import { EmptyState, ErrorState, LoadingBlock, Skeleton } from "../components/States";
import { fmtDate, fmtInt, fmtMoney } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useTheme } from "../theme";
import { useApi } from "../useApi";

const t = uz.guruh;

function short(s: string, n = 26) {
  return s.length > n ? `${s.slice(0, n - 1)}…` : s;
}

/** Firms on a ring; curved directed edges (refuser → taker) labelled "N ta lot"; reciprocal pairs highlighted. */
function Ring({ g, selected, onSelect }: { g: GroupDetail; selected: string | null; onSelect: (id: string | null) => void }) {
  const { colors: c } = useTheme();
  const { ref, w } = useWidth<HTMLDivElement>(640);
  const n = g.nodes.length;
  const H = Math.round(Math.min(600, Math.max(360, w * 0.72)));
  const cx = w / 2;
  const cy = H / 2;
  const R = Math.max(90, Math.min(w, H) / 2 - 110);
  const maxDeg = Math.max(1, ...g.nodes.map((x) => x.refused + x.taken));
  const pos = new Map(
    g.nodes.map((x, i) => {
      const a = -Math.PI / 2 + (2 * Math.PI * i) / n;
      return [x.id, { x: cx + R * Math.cos(a), y: cy + R * Math.sin(a), a, r: 9 + 11 * Math.sqrt((x.refused + x.taken) / maxDeg) }];
    }),
  );
  const marker = (k: string) => `ring-arrow-${k}`;

  return (
    <div ref={ref} className="w-full min-w-0 overflow-hidden" style={{ containerType: "inline-size" }}>
      <svg viewBox={`0 0 ${w} ${H}`} width="100%" role="img" aria-label={t.title(g.id)} className="block">
        <defs>
          {[["n", c.faint], ["r", c.accentSolid], ["s", c.ink]].map(([k, col]) => (
            <marker key={k} id={marker(k)} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill={col} />
            </marker>
          ))}
        </defs>
        <circle cx={cx} cy={cy} r={R} fill="none" stroke={c.line} strokeDasharray="3 5" />
        {g.edges.map((e) => {
          const A = pos.get(e.source);
          const B = pos.get(e.target);
          if (!A || !B) return null;
          const dx = B.x - A.x;
          const dy = B.y - A.y;
          const len = Math.hypot(dx, dy) || 1;
          // control point offset perpendicular to A→B, so A→B and B→A bend to opposite sides
          const k = 0.2 * len;
          const qx = (A.x + B.x) / 2 + (-dy / len) * k;
          const qy = (A.y + B.y) / 2 + (dx / len) * k;
          const sa = { x: A.x + ((qx - A.x) / Math.hypot(qx - A.x, qy - A.y)) * (A.r + 2), y: A.y + ((qy - A.y) / Math.hypot(qx - A.x, qy - A.y)) * (A.r + 2) };
          const eb = { x: B.x + ((qx - B.x) / Math.hypot(qx - B.x, qy - B.y)) * (B.r + 4), y: B.y + ((qy - B.y) / Math.hypot(qx - B.x, qy - B.y)) * (B.r + 4) };
          const lx = 0.25 * sa.x + 0.5 * qx + 0.25 * eb.x;
          const ly = 0.25 * sa.y + 0.5 * qy + 0.25 * eb.y;
          const active = !selected || e.source === selected || e.target === selected;
          const col = selected && active ? c.ink : e.reciprocal ? c.accentSolid : c.faint;
          const mk = selected && active ? "s" : e.reciprocal ? "r" : "n";
          const label = t.edge(e.weight);
          const lw = label.length * 6.6 + 10;
          return (
            <g key={`${e.source}-${e.target}`} opacity={active ? 1 : 0.15}>
              <path d={`M${sa.x},${sa.y} Q${qx},${qy} ${eb.x},${eb.y}`} fill="none" stroke={col}
                strokeWidth={1.4 + Math.min(4, Math.log2(e.weight + 1) * 1.3) + (e.reciprocal ? 0.6 : 0)} markerEnd={`url(#${marker(mk)})`} />
              <rect x={lx - lw / 2} y={ly - 10} width={lw} height={20} rx={10} fill={c.surface} stroke={e.reciprocal ? c.accentSolid : c.line} />
              <text x={lx} y={ly + 4} fontSize={12} fontWeight={600} fill={e.reciprocal ? c.accent : c.ink2} textAnchor="middle">{label}</text>
            </g>
          );
        })}
        {g.nodes.map((x) => {
          const p = pos.get(x.id)!;
          const on = selected === x.id;
          const dim = selected && !on && !g.edges.some((e) => (e.source === selected && e.target === x.id) || (e.target === selected && e.source === x.id));
          const lx = cx + (R + p.r + 12) * Math.cos(p.a);
          const ly = cy + (R + p.r + 12) * Math.sin(p.a);
          const cos = Math.cos(p.a);
          const anchor = Math.abs(cos) < 0.3 ? "middle" : cos > 0 ? "start" : "end";
          return (
            <g key={x.id} opacity={dim ? 0.35 : 1} style={{ cursor: "pointer" }} role="button" tabIndex={0}
              aria-pressed={on} aria-label={x.name}
              onClick={() => onSelect(on ? null : x.id)}
              onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); onSelect(on ? null : x.id); } }}>
              <circle cx={p.x} cy={p.y} r={p.r + (on ? 5 : 0)} fill={on ? c.accentSolid : c.surface} stroke={c.accentSolid} strokeWidth={on ? 3 : 2.5} />
              <text x={lx} y={ly + (Math.sin(p.a) > 0.3 ? 12 : Math.sin(p.a) < -0.3 ? -4 : 4)} fontSize={13} fontWeight={600} fill={c.ink} textAnchor={anchor}>
                {short(x.name)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function Guruh() {
  const { id = "" } = useParams();
  const { mask } = useMask();
  const { data: g, error, reload } = useApi((s) => api.group(id, mask, s), `grp-${id}-${mask}`);
  const [sel, setSel] = useState<string | null>(null);
  const names = useMemo(() => new Map((g?.nodes ?? []).map((x) => [x.id, x.name])), [g]);
  const lots = useMemo(() => (g ? g.lots.filter((l) => !sel || l.refuser === sel || l.taker === sel) : []), [g, sel]);

  if (error && !g) {
    if (error instanceof ApiError && error.status === 404) {
      return <EmptyState title={t.notFound} action={<ButtonLink to="/guruhlar" variant="primary">{t.openList}</ButtonLink>} />;
    }
    return <ErrorState error={error} onRetry={reload} />;
  }
  if (!g) return <div className="space-y-6"><Skeleton className="h-9 w-1/2" /><LoadingBlock rows={6} /></div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-3xl">
          <h1 className="page-title">{t.title(g.id)}</h1>
          <p className="mt-1 text-muted">{t.lead}</p>
        </div>
        <ButtonLink to="/guruhlar">{t.openList}</ButtonLink>
      </div>

      <section className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line lg:grid-cols-4 [&>*]:bg-surface">
        <div className="px-5 py-4"><p className="text-sm text-muted">{t.firms}</p><p className="figure text-[28px] font-bold">{fmtInt(g.stats.members)}</p></div>
        <div className="px-5 py-4"><p className="text-sm text-muted">{t.lots}</p><p className="figure text-[28px] font-bold">{fmtInt(g.stats.lots)}</p></div>
        <div className="px-5 py-4"><p className="text-sm text-muted">{t.loops} / {t.reciprocal}</p><p className="figure text-[28px] font-bold">{fmtInt(g.stats.loops)} / {fmtInt(g.stats.reciprocal)}</p></div>
        <div className="px-5 py-4"><p className="text-sm text-muted">{t.value}</p><p className="figure text-[28px] font-bold">{fmtMoney(g.stats.value)}</p></div>
      </section>

      <div className="grid gap-6 xl:grid-cols-[1fr_360px]">
        <Panel title={t.stats(g.stats.lots, g.stats.loops, g.stats.reciprocal)} note={t.ringHint}>
          <Ring g={g} selected={sel} onSelect={setSel} />
          <div className="mt-2 flex flex-wrap gap-4 text-sm text-ink-2">
            <span className="inline-flex items-center gap-2">
              <svg width="26" height="10" aria-hidden><line x1="1" y1="5" x2="20" y2="5" stroke="currentColor" strokeWidth="2" /><path d="M19,1 L25,5 L19,9 z" fill="currentColor" /></svg>
              {t.legendDir}
            </span>
            <span className="inline-flex items-center gap-2"><span aria-hidden className="h-1 w-6 rounded bg-accent-solid" />{t.legendRecip}</span>
          </div>
        </Panel>
        <Panel title={t.firms} bodyClassName="">
          <ul className="divide-y divide-line">
            {[...g.nodes].sort((a, b) => b.refused + b.taken - (a.refused + a.taken)).map((x) => (
              <li key={x.id}>
                <button type="button" onClick={() => setSel(sel === x.id ? null : x.id)} aria-pressed={sel === x.id}
                  className={`block w-full px-4 py-2.5 text-left hover:bg-surface-hover ${sel === x.id ? "bg-accent-soft" : ""}`}>
                  <span className="block text-[15px] font-semibold">{x.name}</span>
                  <span className="block text-sm text-muted tnum">{t.refused}: {x.refused} · {t.taken}: {x.taken}</span>
                </button>
              </li>
            ))}
          </ul>
        </Panel>
      </div>

      <Panel
        title={t.lots}
        note={sel ? t.filteredBy(names.get(sel) ?? sel) : undefined}
        bodyClassName=""
        actions={sel ? (
          <button type="button" onClick={() => setSel(null)} className="inline-flex h-11 items-center rounded-md px-3 font-semibold text-accent hover:bg-accent-soft">{t.clear}</button>
        ) : undefined}
      >
        <div className="hidden overflow-x-auto md:block">
          <table className="w-full border-collapse text-left text-[15px]">
            <thead>
              <tr className="border-b border-line text-sm text-muted">
                <th scope="col" className="py-2.5 pl-5 pr-3 font-semibold">{uz.fields.lot}</th>
                <th scope="col" className="px-3 py-2.5 font-semibold">{t.refuser}</th>
                <th scope="col" className="px-3 py-2.5 font-semibold">{t.taker}</th>
                <th scope="col" className="px-3 py-2.5 font-semibold">{t.refusedAt} / {t.takenAt}</th>
                <th scope="col" className="px-3 py-2.5 pr-5 text-right font-semibold">{t.lotValue}</th>
              </tr>
            </thead>
            <tbody>
              {lots.map((l) => (
                <tr key={`${l.trade_id}-${l.taken_at}`} className="border-b border-line align-top last:border-b-0">
                  <td className="py-2.5 pl-5 pr-3"><Link to={`/lots/${l.trade_id}`} className="font-semibold text-accent tnum hover:underline">{l.lot_number || l.trade_id}</Link></td>
                  <td className="px-3 py-2.5 text-sm">{l.refuser_name}</td>
                  <td className="px-3 py-2.5 text-sm">{l.taker_name}</td>
                  <td className="whitespace-nowrap px-3 py-2.5 text-sm tnum">{fmtDate(l.refused_at)} → {fmtDate(l.taken_at)}</td>
                  <td className="whitespace-nowrap px-3 py-2.5 pr-5 text-right tnum">{fmtMoney(l.value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <ul className="divide-y divide-line md:hidden">
          {lots.map((l) => (
            <li key={`${l.trade_id}-${l.taken_at}`} className="px-4 py-3 text-sm">
              <Link to={`/lots/${l.trade_id}`} className="font-semibold text-accent tnum">{l.lot_number || l.trade_id}</Link>
              <p className="mt-0.5">{l.refuser_name} → {l.taker_name}</p>
              <p className="text-muted tnum">{fmtDate(l.refused_at)} → {fmtDate(l.taken_at)}, {fmtMoney(l.value)}</p>
            </li>
          ))}
        </ul>
      </Panel>
      <p className="text-sm text-muted">{t.note} {g.disclaimer}</p>
    </div>
  );
}
