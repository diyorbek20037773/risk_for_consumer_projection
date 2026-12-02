import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useEffect } from "react";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";

function MaskSwitch() {
  const { mask, setMask } = useMask();
  return (
    <button
      type="button"
      role="switch"
      aria-checked={mask}
      onClick={() => setMask(!mask)}
      aria-describedby="mask-hint"
      className="inline-flex h-11 items-center gap-2.5 rounded-md px-2 text-[15px] font-semibold text-ink-2 hover:bg-canvas"
    >
      <span
        aria-hidden
        className={`relative inline-flex h-6 w-10 shrink-0 items-center rounded-full ${
          mask ? "bg-accent" : "bg-line-strong"
        }`}
      >
        <span
          className={`absolute size-5 rounded-full bg-white shadow-[0_1px_2px_rgba(22,26,33,0.06)] transition-transform duration-150 ease-out ${
            mask ? "translate-x-[18px]" : "translate-x-0.5"
          }`}
        />
      </span>
      {uz.mask.label}
    </button>
  );
}

const NAV = [
  { to: "/", label: uz.nav.overview, end: true },
  { to: "/nazorat", label: uz.nav.nazorat, end: false },
  { to: "/lots", label: uz.nav.lots, end: false },
  { to: "/tarmoq", label: uz.nav.tarmoq, end: false },
  { to: "/komissiya", label: uz.nav.komissiya, end: false },
  { to: "/haqida", label: uz.nav.about, end: false },
];

export default function Layout() {
  const { pathname } = useLocation();
  const { mask } = useMask();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  const isGraph = pathname.startsWith("/graph") || pathname.startsWith("/tarmoq");

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-30 border-b border-line bg-surface">
        <div className="flex flex-wrap items-center gap-x-3 px-4 sm:px-6 lg:flex-nowrap">
          <NavLink to="/" className="flex h-14 items-center gap-2.5 rounded" aria-label={uz.product}>
            <img src="/favicon.svg" alt="" className="size-7" />
            <span className="text-xl font-semibold tracking-tight text-ink">{uz.product}</span>
          </NavLink>
          <nav
            aria-label="Asosiy bo'limlar"
            className="order-3 -mx-1 flex w-full gap-0.5 overflow-x-auto pb-2 lg:order-none lg:w-auto lg:pb-0"
          >
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.end}
                className={({ isActive }) =>
                  `flex h-11 items-center whitespace-nowrap rounded-md px-2.5 text-[14px] font-semibold xl:px-3 xl:text-[15px] ${
                    isActive ? "bg-accent-soft text-accent" : "text-ink-2 hover:bg-canvas"
                  }`
                }
              >
                {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <span id="mask-hint" className="sr-only text-sm text-muted 2xl:not-sr-only">{mask ? uz.mask.hintOn : uz.mask.hintOff}</span>
            <MaskSwitch />
          </div>
        </div>
      </header>

      <main className={`mx-auto w-full flex-1 ${isGraph ? "" : "max-w-[1280px] px-4 py-6 sm:px-6 sm:py-8"}`}>
        <Outlet />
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
