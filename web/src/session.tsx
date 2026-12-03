import { createContext, useContext, useState, type ReactNode } from "react";
import { getLang, setLangGlobal, type Lang } from "./i18n/uz";

export type Role = "inspector" | "commission" | "head";

export const ROLE_HOME: Record<Role, string> = { inspector: "/nazorat", commission: "/komissiya", head: "/" };

/** Pages the customer's commission may open. Everything else is Committee-only. */
export const COMMISSION_ALLOWED = ["/komissiya", "/haqida", "/holat"];

/** Audit-log actor name for each role (must match api/review.py valid actors). */
export const ROLE_ACTOR: Record<Role, string> = { inspector: "Inspektor 3", commission: "Buyurtmachi komissiyasi", head: "Rahbar" };

const ROLE_KEY = "risk.role";

function initialRole(): Role {
  try {
    const v = window.localStorage.getItem(ROLE_KEY);
    if (v === "inspector" || v === "commission" || v === "head") return v;
  } catch {
    /* storage unavailable */
  }
  return "head";
}

interface Ctx {
  role: Role;
  setRole: (r: Role) => void;
  lang: Lang;
  setLang: (l: Lang) => void;
}

const SessionCtx = createContext<Ctx | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [role, setRoleState] = useState<Role>(initialRole);
  const [lang, setLangState] = useState<Lang>(getLang);
  const setRole = (r: Role) => {
    setRoleState(r);
    try {
      window.localStorage.setItem(ROLE_KEY, r);
    } catch {
      /* storage unavailable */
    }
  };
  const setLang = (l: Lang) => {
    setLangGlobal(l);
    setLangState(l);
  };
  return (
    <SessionCtx.Provider value={{ role, setRole, lang, setLang }}>
      {/* Remount on language change so every string and API call is refreshed in the new language. */}
      <div key={lang} className="contents">
        {children}
      </div>
    </SessionCtx.Provider>
  );
}

export function useSession(): Ctx {
  const c = useContext(SessionCtx);
  if (c) return c;
  return { role: initialRole(), setRole: () => {}, lang: getLang(), setLang: () => {} };
}
