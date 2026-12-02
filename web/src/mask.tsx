import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

interface MaskCtx {
  mask: boolean;
  setMask: (v: boolean) => void;
}

const Ctx = createContext<MaskCtx>({ mask: true, setMask: () => {} });
const KEY = "risk.mask";

function readStored(): boolean {
  try {
    const v = window.localStorage.getItem(KEY);
    return v === null ? true : v === "1";
  } catch {
    return true;
  }
}

export function MaskProvider({ children }: { children: ReactNode }) {
  const [mask, setMask] = useState<boolean>(readStored);
  useEffect(() => {
    try {
      window.localStorage.setItem(KEY, mask ? "1" : "0");
    } catch {
      /* storage unavailable: keep in memory */
    }
  }, [mask]);
  return <Ctx.Provider value={{ mask, setMask }}>{children}</Ctx.Provider>;
}

export const useMask = () => useContext(Ctx);
