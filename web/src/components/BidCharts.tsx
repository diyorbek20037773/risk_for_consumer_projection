// Bid-level facts for the lot card and the commission desk: price axis, submission timeline, pair history.
// Committee view may mark a decorative bid (only when the model's decorative/cover signal fired);
// the commission view is always neutral (accent blue, no callouts, no risk colours).
import { useEffect, useRef, useState } from "react";
import type { Bidder, PairHistory as PairData } from "../api";
import { fmtDate, fmtDateTime, fmtDec } from "../format";
import { uz } from "../i18n/uz";
import { useTheme } from "../theme";

type Tone = "committee" | "commission";

export function useWidth<T extends HTMLElement>(initial = 520) {
  const ref = useRef<T>(null);
  const [w, setW] = useState(initial);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const measure = () => {
      const v = Math.floor(el.getBoundingClientRect().width);
      if (v > 0) setW(Math.max(260, v));
    };
    measure();
    // ResizeObserver plus a delayed re-measure: the grid may switch to two columns after first paint.
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    const t1 = window.setTimeout(measure, 120);
    const t2 = window.setTimeout(measure, 600);
    window.addEventListener("resize", measure);
    return () => {
      ro.disconnect();
      window.clearTimeout(t1);
      window.clearTimeout(t2);
      window.removeEventListener("resize", measure);
    };
  }, []);
  return { ref, w };
}

function short(name: string, n = 24) {
  return name.length > n ? `${name.slice(0, n - 1)}…` : name;
}

function anchorFor(x: number, w: number): "start" | "middle" | "end" {
  if (x < w * 0.22) return "start";
  if (x > w * 0.78) return "end";
  return "middle";
}

/* ---------------------------------------------------------------- price axis */
export function PriceAxis({
  bidders,
  start,
  tone,
  decorativeSignal = false,
}: {
  bidders: Bidder[];
  start: number | null | undefined;
  tone: Tone;
  decorativeSignal?: boolean;
}) {
  const { colors: c } = useTheme();
  const { ref, w } = useWidth<HTMLDivElement>();
  const pts = bidders
    .filter((b) => b.qualified !== false && b.price_total && b.price_total > 0)
    .map((b) => ({
      name: b.name,
      rank: b.rank,
      win: b.is_winner,
      pct: start ? ((b.price_total as number) / start) * 100 : NaN,
    }))
    .filter((p) => Number.isFinite(p.pct))
    .sort((a, b) => a.pct - b.pct);
  if (!start || pts.length === 0) return null;

  const all = [...pts.map((p) => p.pct), 100];
  const lo = Math.min(...all);
  const hi = Math.max(...all);
  const zoom = hi - lo < 1;
  const pad = zoom ? Math.max(0.05, (hi - lo) * 0.18) : Math.max(0.5, (hi - lo) * 0.08);
  const dmin = lo - pad;
  const dmax = hi + pad;
  const L = 16;
  const R = w - 16;
  const x = (v: number) => L + ((v - dmin) / (dmax - dmin)) * (R - L);
  const lanes = Math.min(3, pts.length);
  const axisY = 30 + lanes * 26;
  const H = axisY + 46;
  const nd = zoom ? 2 : 1;
  const ticks = Array.from({ length: 5 }, (_, i) => dmin + ((dmax - dmin) * i) / 4);
  const spread = pts.length >= 2 ? pts[pts.length - 1].pct - pts[0].pct : null;

  return (
    <div ref={ref} className="w-full min-w-0 overflow-hidden" style={{ containerType: "inline-size" }}>
      <svg viewBox={`0 0 ${w} ${H}`} width="100%" role="img" aria-label={uz.bids.priceTitle} className="block">
        {/* axis + ticks */}
        <line x1={L} x2={R} y1={axisY} y2={axisY} stroke={c.lineStrong} strokeWidth={1.5} />
        {ticks.map((t, i) => (
          <g key={t}>
            <line x1={x(t)} x2={x(t)} y1={axisY} y2={axisY + 5} stroke={c.lineStrong} />
            <text x={x(t)} y={axisY + 18} fontSize={12} fill={c.muted}
              textAnchor={i === 0 ? "start" : i === ticks.length - 1 ? "end" : "middle"}>{fmtDec(t, nd)}%</text>
          </g>
        ))}
        {/* starting price reference */}
        <line x1={x(100)} x2={x(100)} y1={12} y2={axisY + 6} stroke={c.ink} strokeWidth={2.5} />
        <text x={x(100)} y={H - 6} fontSize={12} fontWeight={600} fill={c.ink} textAnchor={anchorFor(x(100), w)}>
          {uz.bids.startLine} (100%)
        </text>
        {/* bids */}
        {pts.map((p, i) => {
          const px = x(p.pct);
          const lane = i % lanes;
          const ly = axisY - 20 - lane * 26;
          const deco = tone === "committee" && decorativeSignal && !p.win && p.pct >= 99;
          const fill = tone === "commission" ? c.accentSolid : p.win ? c.accentSolid : c.ink2;
          const role = p.win ? uz.bids.winner : p.rank ? uz.bids.rank(p.rank) : "";
          const label = `${short(p.name)} · ${role} · ${fmtDec(p.pct, nd)}%`;
          const anchor = anchorFor(px, w);
          return (
            <g key={`${p.name}-${i}`}>
              <line x1={px} x2={px} y1={ly + 4} y2={axisY - 7} stroke={c.faint} strokeDasharray="2 2" />
              <circle cx={px} cy={axisY} r={6.5} fill={fill} stroke={deco ? c.riskRed : c.surface} strokeWidth={deco ? 3 : 1.5} />
              <text x={px} y={ly} fontSize={12.5} fill={c.ink} textAnchor={anchor} fontWeight={p.win ? 600 : 400}>
                {label}
                {deco && <tspan fill={c.riskRed} fontWeight={600}>{`  ${uz.bids.decorative}`}</tspan>}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="mt-1 flex flex-wrap justify-between gap-2 text-sm">
        {spread !== null && <span className="font-semibold text-ink-2">{uz.bids.spread(`${fmtDec(spread, 2)}%`)}</span>}
        {zoom && <span className="text-muted">{uz.bids.zoom(fmtDec(dmin, 2), fmtDec(dmax, 2))}</span>}
      </div>
    </div>
  );
}

/* ---------------------------------------------------------------- submission timeline */
function gapText(min: number) {
  if (min < 180) return uz.bids.gapMin(Math.round(min));
  if (min < 72 * 60) return uz.bids.gapHours(Math.round(min / 60));
  return uz.bids.gapDays(Math.round(min / 1440));
}

export function SubmitTimeline({ bidders }: { bidders: Bidder[] }) {
  const { colors: c } = useTheme();
  const { ref, w } = useWidth<HTMLDivElement>();
  const pts = bidders
    .filter((b) => b.submitted_at)
    .map((b) => ({ name: b.name, t: new Date(b.submitted_at as string).getTime(), iso: b.submitted_at as string }))
    .filter((p) => Number.isFinite(p.t))
    .sort((a, b) => a.t - b.t);
  if (pts.length < 2) return <p className="text-sm text-muted">{uz.bids.noTimes}</p>;

  let best = 1;
  for (let i = 2; i < pts.length; i++) if (pts[i].t - pts[i - 1].t < pts[best].t - pts[best - 1].t) best = i;
  const t0 = pts[0].t;
  const t1 = pts[pts.length - 1].t;
  const span = Math.max(t1 - t0, 30 * 60 * 1000);
  const L = 20;
  const R = w - 20;
  const x = (t: number) => L + ((t - t0) / span) * (R - L);
  const lanes = Math.min(3, pts.length);
  const axisY = 26 + lanes * 26;
  const H = axisY + 60;
  const ga = x(pts[best - 1].t);
  const gb = x(pts[best].t);
  const gm = (pts[best].t - pts[best - 1].t) / 60000;
  const pill = gapText(gm);
  const pw = pill.length * 7 + 18;
  const pcx = Math.min(Math.max((ga + gb) / 2, L + pw / 2), R - pw / 2);

  return (
    <div ref={ref} className="w-full min-w-0 overflow-hidden" style={{ containerType: "inline-size" }}>
      <svg viewBox={`0 0 ${w} ${H}`} width="100%" role="img" aria-label={uz.bids.timeTitle} className="block">
        <line x1={L} x2={R} y1={axisY} y2={axisY} stroke={c.lineStrong} strokeWidth={1.5} />
        {pts.map((p, i) => {
          const px = x(p.t);
          const ly = axisY - 18 - (i % lanes) * 26;
          return (
            <g key={`${p.name}-${i}`}>
              <line x1={px} x2={px} y1={ly + 4} y2={axisY - 6} stroke={c.faint} strokeDasharray="2 2" />
              <circle cx={px} cy={axisY} r={6} fill={c.accentSolid} stroke={c.surface} strokeWidth={1.5} />
              <text x={px} y={ly} fontSize={12.5} fill={c.ink} textAnchor={anchorFor(px, w)}>
                {`${short(p.name, 22)} · ${fmtDateTime(p.iso)}`}
              </text>
            </g>
          );
        })}
        {/* bracket joining the two closest submissions */}
        <path d={`M${ga},${axisY + 10} v8 H${gb} v-8`} fill="none" stroke={c.ink2} strokeWidth={1.5} />
        <line x1={(ga + gb) / 2} x2={pcx} y1={axisY + 18} y2={axisY + 26} stroke={c.ink2} strokeWidth={1.5} />
        <rect x={pcx - pw / 2} y={axisY + 26} width={pw} height={24} rx={12} fill={c.surface} stroke={c.ink2} />
        <text x={pcx} y={axisY + 42} fontSize={12.5} fontWeight={600} fill={c.ink} textAnchor="middle">{pill}</text>
      </svg>
    </div>
  );
}

/* ---------------------------------------------------------------- pair history */
export function PairHistoryView({ pair, tone }: { pair: PairData | { available: boolean; count: number }; tone: Tone }) {
  if (!pair.available) return null;
  if (pair.count === 0) return <p className="text-[15px] text-ink-2">{uz.bids.pairNone}</p>;
  if (tone === "commission" || !("items" in pair) || !pair.items) {
    return <p className="text-[15px] text-ink-2">{uz.bids.pairFact(pair.count)}</p>;
  }
  // Neutral tones only (no risk or accent colour); the meaning is written on every chip and in the counts line.
  const cls = {
    a: "border-line-strong bg-surface-2 text-ink",
    b: "border-line-strong bg-surface text-ink-2",
    other: "border-dashed border-line bg-canvas text-muted",
  } as const;
  const short = { a: uz.bids.pairShortA, b: uz.bids.pairShortB, other: uz.bids.pairShortO } as const;
  const long = { a: uz.bids.pairLegendA, b: uz.bids.pairLegendB, other: uz.bids.pairLegendO } as const;
  const n = { a: 0, b: 0, other: 0 };
  pair.items.forEach((it) => { n[it.won] += 1; });
  return (
    <div className="space-y-3">
      <p className="text-[15px] font-semibold text-ink">
        {uz.bids.pairFact(pair.count)}. {uz.bids.pairStats(pair.b_reserve ?? 0, pair.b_wins ?? 0)}
      </p>
      <ul className="flex flex-wrap gap-1.5" aria-label={uz.bids.pairTitle}>
        {pair.items.map((it) => (
          <li key={it.trade_id} title={`${it.trade_id} · ${fmtDate(it.date)} · ${long[it.won]}`}
            className={`rounded border px-1.5 py-0.5 text-xs font-medium ${cls[it.won]}`}>
            {short[it.won]}
            <span className="sr-only">{` — ${it.trade_id}: ${long[it.won]}`}</span>
          </li>
        ))}
      </ul>
      <p className="text-sm text-ink-2">
        {(["a", "b", "other"] as const).map((k, i) => (
          <span key={k}>{i > 0 && " · "}{long[k]}: <span className="font-semibold tnum">{n[k]}</span></span>
        ))}
      </p>
    </div>
  );
}
