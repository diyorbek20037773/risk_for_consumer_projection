// Number/date formatting per dashboard-ui: space thousands separator, amounts in mln/mlrd (language-aware units).
import { getLang, uz } from "./i18n/uz";

const NBSP = " ";

export function fmtInt(n: number | null | undefined): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, NBSP);
}

export function fmtDec(n: number | null | undefined, digits = 1): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  // one decimal separator per language: comma for uz/ru, point for en
  const v = n.toFixed(digits);
  return getLang() === "en" ? v : v.replace(".", ",");
}

/** Amount in so'm → "12,4 mlrd so'm" / "340 mln so'm" / "850 ming so'm". */
export function fmtMoney(n: number | null | undefined, unit = true): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  const a = Math.abs(n);
  const U = uz.units;
  const u = unit ? `${NBSP}${U.sum}` : "";
  if (a >= 1e12) return `${fmtDec(n / 1e12, 1)}${NBSP}${U.trln}${u}`;
  if (a >= 1e9) return `${fmtDec(n / 1e9, a >= 1e11 ? 0 : 1)}${NBSP}${U.mlrd}${u}`;
  if (a >= 1e6) return `${fmtDec(n / 1e6, a >= 1e8 ? 0 : 1)}${NBSP}${U.mln}${u}`;
  if (a >= 1e3) return `${fmtInt(n / 1e3)}${NBSP}${U.thousand}${u}`;
  return `${fmtInt(n)}${u}`;
}

/** Exact amount, e.g. "2 990 000 so'm" (for bid tables). */
export function fmtMoneyExact(n: number | null | undefined): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return `${fmtInt(n)}${NBSP}${uz.units.sum}`;
}

/** Share 0..1 → "3,2%" below 10%, "42%" otherwise. */
export function fmtPct(x: number | null | undefined, signed = false): string {
  if (x === null || x === undefined || Number.isNaN(x)) return "—";
  const p = x * 100;
  const s = Math.abs(p) < 10 ? fmtDec(p, 1) : fmtInt(p);
  return `${signed && p > 0 ? "+" : ""}${s}%`;
}

export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return `${String(d.getDate()).padStart(2, "0")}.${String(d.getMonth() + 1).padStart(2, "0")}.${d.getFullYear()}`;
}

export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return `${fmtDate(iso)} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

export function fmtMonth(ym: string): string {
  const [y, m] = ym.split("-");
  return `${uz.months[Number(m) - 1] ?? m} ${y.slice(2)}`;
}
