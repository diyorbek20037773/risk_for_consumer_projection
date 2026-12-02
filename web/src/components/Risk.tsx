import type { Level } from "../api";
import { uz } from "../i18n/uz";

/** Binary risk badge: colour is always paired with the text label and the 0–100 score. */
export function RiskBadge({ level, score, size = "md" }: { level: Level; score?: number; size?: "sm" | "md" | "lg" }) {
  const red = level === "qizil";
  const pad = size === "lg" ? "px-3 py-1.5 text-base" : size === "sm" ? "px-2 py-0.5 text-sm" : "px-2.5 py-1 text-sm";
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full font-semibold whitespace-nowrap tnum ${pad} ${
        red ? "bg-risk-red-soft text-risk-red-ink" : "bg-risk-green-soft text-risk-green-ink"
      }`}
    >
      <span aria-hidden className={`size-2 rounded-full ${red ? "bg-risk-red" : "bg-risk-green"}`} />
      {red ? uz.risk.red : uz.risk.green}
      {score !== undefined && <span className="font-normal opacity-80">{score}</span>}
    </span>
  );
}

/** Compact score bar for tables: number + 0–100 track. */
export function ScoreBar({ score, level }: { score: number; level: Level }) {
  const red = level === "qizil";
  return (
    <span className="inline-flex items-center gap-2" title={`${uz.risk.score}: ${score} / 100`}>
      <span className={`w-7 text-right font-semibold tnum ${red ? "text-risk-red-ink" : "text-ink-2"}`}>{score}</span>
      <span className="relative h-1.5 w-14 rounded-full bg-line" aria-hidden>
        <span
          className={`absolute inset-y-0 left-0 rounded-full ${red ? "bg-risk-red" : "bg-risk-green"}`}
          style={{ width: `${Math.max(3, Math.min(100, score))}%` }}
        />
      </span>
    </span>
  );
}

/**
 * The risk ruler: a 0–100 instrument scale with the decision threshold marked and a pointer
 * at the lot's score. Used as the hero of the lot card.
 */
export function RiskRuler({ score, level, threshold }: { score: number; level: Level; threshold: number | null }) {
  const red = level === "qizil";
  const s = Math.max(0, Math.min(100, score));
  const ticks = Array.from({ length: 11 }, (_, i) => i * 10);
  return (
    <div className="w-full" role="img" aria-label={`${uz.risk.score}: ${score} / 100, ${red ? uz.risk.red : uz.risk.green}`}>
      <div className="relative h-14">
        {/* pointer label */}
        <div
          className="absolute bottom-3 -translate-x-1/2 flex flex-col items-center"
          style={{ left: `${s}%` }}
        >
          <span className={`text-sm font-semibold tnum ${red ? "text-risk-red-ink" : "text-risk-green-ink"}`}>{score}</span>
          <span className={`mt-0.5 h-5 w-0.5 rounded ${red ? "bg-risk-red" : "bg-risk-green"}`} />
        </div>
      </div>
      <div className="relative h-3 rounded-full bg-line overflow-hidden">
        {threshold !== null && (
          <div className="absolute inset-y-0 right-0 bg-risk-red-soft" style={{ left: `${threshold}%` }} />
        )}
        <div
          className={`absolute inset-y-0 left-0 ${red ? "bg-risk-red" : "bg-risk-green"}`}
          style={{ width: `${s}%` }}
        />
      </div>
      <div className="relative mt-1 h-5 text-xs text-faint tnum select-none">
        {ticks.map((t) => (
          <span key={t} className="absolute -translate-x-1/2" style={{ left: `${t}%` }}>
            {t === 0 || t === 100 || t % 20 === 0 ? t : ""}
          </span>
        ))}
        {threshold !== null && (
          <span
            className="absolute -top-5 h-4 border-l-2 border-dashed border-risk-red-ink"
            style={{ left: `${threshold}%` }}
            aria-hidden
          />
        )}
      </div>
      {threshold !== null && <p className="text-sm text-muted">{uz.risk.scaleHint(threshold)}</p>}
    </div>
  );
}
