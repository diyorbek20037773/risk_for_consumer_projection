import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { LANGS, uz, type Lang } from "../i18n/uz";
import { useMask } from "../mask";
import { COMMISSION_ALLOWED, ROLE_HOME, useSession, type Role } from "../session";
import { useTheme } from "../theme";
import { ButtonLink } from "./Buttons";
import { EmptyState } from "./States";
import ErrorBoundary from "./ErrorBoundary";

type NavKey = "overview" | "nazorat" | "lots" | "tarmoq" | "xarita" | "tahlil" | "ssenariy" | "komissiya" | "about" | "holat";
interface NavItem {
  key: NavKey;
  to: string;
  end?: boolean;
  roles: Role[];
}

const COMMITTEE: Role[] = ["inspector", "head"];
const ALL: Role[] = ["inspector", "head", "commission"];

// Order differs per role: the inspector's working page comes first.
const NAV: Record<Role, NavItem[]> = {
  inspector: [
    { key: "nazorat", to: "/nazorat", roles: COMMITTEE },
    { key: "overview", to: "/", end: true, roles: COMMITTEE },
    { key: "lots", to: "/lots", roles: COMMITTEE },
    { key: "tarmoq", to: "/tarmoq", roles: COMMITTEE },
    { key: "xarita", to: "/xarita", roles: COMMITTEE },
    { key: "tahlil", to: "/tahlil", roles: COMMITTEE },
    { key: "ssenariy", to: "/ssenariy", roles: COMMITTEE },
    { key: "komissiya", to: "/komissiya", roles: ALL },
    { key: "about", to: "/haqida", roles: ALL },
    { key: "holat", to: "/holat", roles: ALL },
  ],
  head: [
    { key: "overview", to: "/", end: true, roles: COMMITTEE },
    { key: "nazorat", to: "/nazorat", roles: COMMITTEE },
    { key: "lots", to: "/lots", roles: COMMITTEE },
    { key: "tarmoq", to: "/tarmoq", roles: COMMITTEE },
    { key: "xarita", to: "/xarita", roles: COMMITTEE },
    { key: "tahlil", to: "/tahlil", roles: COMMITTEE },
    { key: "ssenariy", to: "/ssenariy", roles: COMMITTEE },
    { key: "komissiya", to: "/komissiya", roles: ALL },
    { key: "about", to: "/haqida", roles: ALL },
    { key: "holat", to: "/holat", roles: ALL },
  ],
  commission: [
    { key: "komissiya", to: "/komissiya", roles: ALL },
    { key: "about", to: "/haqida", roles: ALL },
    { key: "holat", to: "/holat", roles: ALL },
  ],
};

function navLabel(k: NavKey): string {
  const n = uz.nav as unknown as Record<string, string>;
  return n[k] ?? k;
}

/* ---------------------------------------------------------------- header controls */
function MaskSwitch() {
  const { mask, setMask } = useMask();
  return (
    <button
      type="button"
      role="switch"
      aria-checked={mask}
      onClick={() => setMask(!mask)}
      aria-describedby="mask-hint"
      className="inline-flex h-11 items-center gap-2 rounded-md px-2 text-sm font-semibold text-header-ink hover:bg-surface-hover"
    >
      <span
        aria-hidden
        className={`relative inline-flex h-6 w-10 shrink-0 items-center rounded-full ${mask ? "bg-accent-solid" : "bg-line-strong"}`}
      >
        <span
          className={`absolute size-5 rounded-full bg-white shadow-[0_1px_2px_var(--color-shadow)] transition-transform duration-150 ease-out ${
            mask ? "translate-x-[18px]" : "translate-x-0.5"
          }`}
        />
      </span>
      <span className="hidden sm:inline">{uz.mask.label}</span>
      <span id="mask-hint" className="sr-only">{mask ? uz.mask.hintOn : uz.mask.hintOff}</span>
    </button>
  );
}

function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const dark = theme === "dark";
  return (
    <button
      type="button"
      onClick={() => setTheme(dark ? "light" : "dark")}
      aria-label={dark ? uz.app.themeToLight : uz.app.themeToDark}
      className="inline-flex h-11 items-center gap-2 rounded-md px-2.5 text-sm font-semibold text-header-ink hover:bg-surface-hover"
    >
      {dark ? (
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <circle cx="12" cy="12" r="4.5" />
          <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </svg>
      ) : (
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
          <path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z" />
        </svg>
      )}
      <span className="hidden md:inline">{dark ? uz.app.themeLight : uz.app.themeDark}</span>
    </button>
  );
}

function LangSelect() {
  const { lang, setLang } = useSession();
  return (
    <label className="inline-flex h-11 items-center gap-1.5 rounded-md px-1.5 text-sm font-semibold text-header-ink hover:bg-surface-hover">
      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.8" className="hidden sm:block">
        <circle cx="12" cy="12" r="9" />
        <path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3Z" />
      </svg>
      <span className="sr-only">{uz.app.language}</span>
      <select
        value={lang}
        onChange={(e) => setLang(e.target.value as Lang)}
        title={uz.langs[lang]}
        className="h-11 cursor-pointer rounded-md border-0 bg-transparent pr-1 text-sm font-semibold uppercase text-header-ink"
      >
        {LANGS.map((l) => (
          <option key={l} value={l} lang={l}>
            {l.toUpperCase()}
          </option>
        ))}
      </select>
    </label>
  );
}

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter((w) => /\p{L}/u.test(w))
    .slice(0, 2)
    .map((w) => w[0])
    .join("")
    .toUpperCase();
}

function UserMenu() {
  const { role, setRole } = useSession();
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const btn = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const me = uz.roles[role];

  useEffect(() => {
    if (!open) return;
    const first = menu.current?.querySelector<HTMLButtonElement>("[role=menuitemradio]");
    first?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        btn.current?.focus();
      }
    };
    const onClick = (e: MouseEvent) => {
      if (!menu.current?.contains(e.target as Node) && !btn.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onClick);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onClick);
    };
  }, [open]);

  const choose = (r: Role) => {
    setRole(r);
    setOpen(false);
    btn.current?.focus();
    nav(ROLE_HOME[r]);
  };

  return (
    <div className="relative">
      <button
        ref={btn}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`${uz.app.user}: ${me.name}, ${me.role}. ${uz.app.switchRole}`}
        onClick={() => setOpen(!open)}
        className="inline-flex h-11 max-w-[280px] items-center gap-2.5 rounded-full border border-header-line py-1 pl-1 pr-3 hover:bg-surface-hover"
      >
        <span aria-hidden className="flex size-8 shrink-0 items-center justify-center rounded-full bg-accent-soft text-sm font-semibold text-accent">
          {initials(me.name)}
        </span>
        <span className="hidden min-w-0 text-left leading-tight lg:block">
          <span className="block truncate text-sm font-semibold text-header-ink">{me.name}</span>
          <span className="block truncate text-xs text-header-muted">{me.role}</span>
        </span>
        <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden fill="none" stroke="currentColor" strokeWidth="2.2" className="shrink-0 text-header-muted">
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>
      {open && (
        <div
          ref={menu}
          role="menu"
          aria-label={uz.app.switchRole}
          className="absolute right-0 z-50 mt-2 w-[320px] max-w-[calc(100vw-32px)] rounded-lg border border-line bg-surface p-1.5 shadow-[0_8px_24px_var(--color-shadow)]"
        >
          <p className="px-3 pb-1 pt-2 text-xs font-semibold text-muted">{uz.app.switchRole}</p>
          {(["inspector", "commission", "head"] as Role[]).map((r) => {
            const it = uz.roles[r];
            const active = r === role;
            return (
              <button
                key={r}
                type="button"
                role="menuitemradio"
                aria-checked={active}
                onClick={() => choose(r)}
                onKeyDown={(e) => {
                  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                    e.preventDefault();
                    const items = Array.from(menu.current?.querySelectorAll<HTMLButtonElement>("[role=menuitemradio]") ?? []);
                    const i = items.indexOf(e.currentTarget);
                    items[(i + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length]?.focus();
                  }
                }}
                className={`flex min-h-11 w-full items-start gap-3 rounded-md px-3 py-2 text-left ${active ? "bg-accent-soft" : "hover:bg-surface-hover"}`}
              >
                <span aria-hidden className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-full bg-surface-2 text-sm font-semibold text-ink-2">
                  {initials(it.name)}
                </span>
                <span className="min-w-0">
                  <span className={`block text-sm font-semibold ${active ? "text-accent" : "text-ink"}`}>{it.name}</span>
                  <span className="block text-xs leading-snug text-muted">{it.role}</span>
                </span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ---------------------------------------------------------------- breadcrumb */
function crumbs(pathname: string): { label: string; to?: string }[] {
  const seg = pathname.split("/").filter(Boolean);
  if (seg.length === 0) return [];
  const map: Record<string, { label: string; to: string }> = {
    nazorat: { label: uz.nav.nazorat, to: "/nazorat" },
    lots: { label: uz.nav.lots, to: "/lots" },
    tarmoq: { label: uz.nav.tarmoq, to: "/tarmoq" },
    kompaniya: { label: uz.nav.tarmoq, to: "/tarmoq" },
    companies: { label: uz.nav.company, to: "" },
    komissiya: { label: uz.nav.komissiya, to: "/komissiya" },
    haqida: { label: uz.nav.about, to: "/haqida" },
    holat: { label: uz.nav.holat, to: "/holat" },
    tahlil: { label: uz.nav.tahlil, to: "/tahlil" },
    ssenariy: { label: uz.nav.ssenariy, to: "/ssenariy" },
    xarita: { label: uz.nav.xarita, to: "/xarita" },
    guruhlar: { label: uz.nav.guruhlar, to: "/guruhlar" },
    guruh: { label: uz.nav.guruhlar, to: "/guruhlar" },
  };
  const first = map[seg[0]];
  if (!first) return [];
  const out: { label: string; to?: string }[] = [{ label: first.label, to: seg.length > 1 && first.to ? first.to : undefined }];
  if (seg.length > 1) {
    if (seg[0] === "lots") out.push({ label: uz.nav.lot });
    else if (seg[0] === "kompaniya") out.push({ label: uz.nav.profile });
    else if (seg[0] === "guruh") out.push({ label: seg[1] });
  }
  return out;
}

function Breadcrumb() {
  const { pathname } = useLocation();
  const { role } = useSession();
  const items = crumbs(pathname);
  if (items.length === 0) return null;
  return (
    <nav aria-label={uz.app.breadcrumb} className="mx-auto w-full max-w-[1280px] px-4 pt-4 sm:px-6">
      <ol className="flex flex-wrap items-center gap-1.5 text-sm text-muted">
        <li>
          <Link to={ROLE_HOME[role]} className="inline-flex min-h-8 items-center hover:text-accent hover:underline">
            {uz.app.home}
          </Link>
        </li>
        {items.map((c, i) => (
          <li key={i} className="flex items-center gap-1.5">
            <span aria-hidden className="text-faint">/</span>
            {c.to ? (
              <Link to={c.to} className="inline-flex min-h-8 items-center hover:text-accent hover:underline">{c.label}</Link>
            ) : (
              <span aria-current="page" className="text-ink-2">{c.label}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}

/* ---------------------------------------------------------------- role guard */
function allowed(role: Role, pathname: string) {
  if (role !== "commission") return true;
  return COMMISSION_ALLOWED.some((p) => pathname === p || pathname.startsWith(`${p}/`));
}

function RoleGuard() {
  return (
    <EmptyState
      title={uz.guard.title}
      hint={uz.guard.hint}
      action={<ButtonLink to="/komissiya" variant="primary">{uz.guard.action}</ButtonLink>}
    />
  );
}

/* ---------------------------------------------------------------- layout */
export default function Layout() {
  const { pathname } = useLocation();
  const { role } = useSession();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  const fullBleed = pathname.startsWith("/tarmoq");
  const ok = allowed(role, pathname);

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-30 border-b border-header-line bg-header">
        <div className="flex h-14 items-center gap-1 px-3 sm:gap-2 sm:px-6">
          <Link to={ROLE_HOME[role]} className="mr-auto flex h-11 items-center gap-2.5 rounded" aria-label={`${uz.product}, ${uz.app.home}`}>
            <img src="/favicon.svg" alt="" className="size-7 sm:size-8" />
            <span className="font-display text-xl font-bold tracking-tight text-header-ink">{uz.product}</span>
            <span className="hidden text-sm text-header-muted xl:inline">{uz.tagline}</span>
          </Link>
          <LangSelect />
          <ThemeToggle />
          <MaskSwitch />
          <UserMenu />
        </div>
        <nav aria-label={uz.app.mainNav} className="border-t border-header-line">
          <ul className="flex gap-1 overflow-x-auto px-2 sm:px-4">
            {NAV[role].map((n) => (
              <li key={n.key} className="shrink-0">
                <NavLink
                  to={n.to}
                  end={n.end}
                  className={({ isActive }) =>
                    `relative flex h-12 items-center whitespace-nowrap px-3 text-[15px] font-medium ${
                      isActive
                        ? "text-accent after:absolute after:inset-x-2 after:bottom-0 after:h-[3px] after:rounded-t after:bg-accent-solid"
                        : "text-header-muted hover:text-header-ink"
                    }`
                  }
                >
                  {navLabel(n.key)}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </header>

      {!fullBleed && <Breadcrumb />}

      <main className={`mx-auto w-full flex-1 ${fullBleed ? "" : "max-w-[1280px] px-4 pb-8 pt-4 sm:px-6 sm:pb-10"}`}>
        <ErrorBoundary resetKey={pathname}>
          {ok ? <Outlet /> : <div className="px-4 py-10"><RoleGuard /></div>}
        </ErrorBoundary>
      </main>

      <footer className="border-t border-line bg-surface">
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-4 text-sm text-muted sm:px-6">
          <span>{uz.footer.sources}</span>
          <span>{uz.footer.note}</span>
        </div>
      </footer>
    </div>
  );
}
