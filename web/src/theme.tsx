import { createContext, useContext, useLayoutEffect, useState, type ReactNode } from "react";

export type Theme = "light" | "dark";

export interface ThemeColors {
  canvas: string;
  surface: string;
  line: string;
  lineStrong: string;
  ink: string;
  ink2: string;
  muted: string;
  faint: string;
  accent: string;
  accentSolid: string;
  riskRed: string;
  riskGreen: string;
  graphBg: string;
  graphLabelBg: string;
  graphEdge: string;
  clusters: string[];
}

// Cluster palettes avoid the reserved risk red/green in both themes.
const CLUSTERS: Record<Theme, string[]> = {
  light: ["#1F5FD1", "#7A5AF8", "#088AB2", "#8C6D1F", "#0B4F6C", "#4E5BA6", "#667085", "#9E77ED", "#3E4784", "#5D6B98"],
  dark: ["#60A5FA", "#A78BFA", "#22D3EE", "#D4A23C", "#38BDF8", "#818CF8", "#94A3B8", "#C4B5FD", "#7DD3FC", "#A5B4FC"],
};

const KEY = "risk.theme";

function initialTheme(): Theme {
  const attr = document.documentElement.getAttribute("data-theme");
  if (attr === "light" || attr === "dark") return attr;
  try {
    const v = window.localStorage.getItem(KEY);
    if (v === "light" || v === "dark") return v;
  } catch {
    /* storage unavailable */
  }
  return window.matchMedia?.("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

function readColors(theme: Theme): ThemeColors {
  const cs = getComputedStyle(document.documentElement);
  const v = (name: string) => cs.getPropertyValue(name).trim();
  return {
    canvas: v("--color-canvas"),
    surface: v("--color-surface"),
    line: v("--color-line"),
    lineStrong: v("--color-line-strong"),
    ink: v("--color-ink"),
    ink2: v("--color-ink-2"),
    muted: v("--color-muted"),
    faint: v("--color-faint"),
    accent: v("--color-accent"),
    accentSolid: v("--color-accent-solid"),
    riskRed: v("--color-risk-red"),
    riskGreen: v("--color-risk-green"),
    graphBg: v("--color-graph-bg"),
    graphLabelBg: v("--color-graph-label-bg"),
    graphEdge: v("--color-graph-edge"),
    clusters: CLUSTERS[theme],
  };
}

interface Ctx {
  theme: Theme;
  setTheme: (t: Theme) => void;
  colors: ThemeColors;
}

const ThemeCtx = createContext<Ctx | null>(null);

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setThemeState] = useState<Theme>(initialTheme);
  const [colors, setColors] = useState<ThemeColors>(() => {
    document.documentElement.setAttribute("data-theme", initialTheme());
    return readColors(initialTheme());
  });
  useLayoutEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    setColors(readColors(theme));
    try {
      window.localStorage.setItem(KEY, theme);
    } catch {
      /* storage unavailable: keep in memory */
    }
  }, [theme]);
  return <ThemeCtx.Provider value={{ theme, setTheme: setThemeState, colors }}>{children}</ThemeCtx.Provider>;
}

export function useTheme(): Ctx {
  const c = useContext(ThemeCtx);
  if (c) return c;
  // Never crash a page over theming: fall back to the colours currently applied to <html>.
  const t = (document.documentElement.getAttribute("data-theme") as Theme) || "light";
  return { theme: t, setTheme: () => {}, colors: readColors(t) };
}
