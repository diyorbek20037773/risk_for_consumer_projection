import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { ButtonLink } from "./components/Buttons";
import { EmptyState, LoadingBlock } from "./components/States";
import { uz } from "./i18n/uz";
import { MaskProvider } from "./mask";
import { ROLE_HOME, SessionProvider, useSession } from "./session";
import { ThemeProvider } from "./theme";
import Overview from "./pages/Overview";
import Lots from "./pages/Lots";
import LotCard from "./pages/LotCard";
import Company from "./pages/Company";
import Nazorat from "./pages/Nazorat";
import Komissiya from "./pages/Komissiya";
import About from "./pages/About";

// The graph bundle (canvas + d3-force) is the heaviest; load it on demand.
const Tarmoq = lazy(() => import("./pages/Tarmoq"));
const Profile = lazy(() => import("./pages/Profile"));
const Tahlil = lazy(() => import("./pages/Tahlil"));
const Xarita = lazy(() => import("./pages/Xarita"));
const Guruh = lazy(() => import("./pages/Guruh"));
const Guruhlar = lazy(() => import("./pages/Guruhlar"));
const Ssenariy = lazy(() => import("./pages/Ssenariy"));
const Holat = lazy(() => import("./pages/Holat"));
const lazyFallback = <div className="p-6"><LoadingBlock rows={4} /></div>;

/** "/" is the overview for Committee roles; the commission lands on its own desk. */
function Home() {
  const { role } = useSession();
  return role === "commission" ? <Navigate to={ROLE_HOME.commission} replace /> : <Overview />;
}

function NotFound() {
  return (
    <EmptyState
      title={uz.notFound.title}
      hint={uz.notFound.hint}
      action={
        <ButtonLink to="/" variant="primary">
          {uz.notFound.home}
        </ButtonLink>
      }
    />
  );
}

export default function App() {
  return (
    <ThemeProvider>
    <MaskProvider>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <SessionProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="nazorat" element={<Nazorat />} />
            <Route path="komissiya" element={<Komissiya />} />
            <Route path="haqida" element={<About />} />
            <Route path="holat" element={<Suspense fallback={lazyFallback}><Holat /></Suspense>} />
            <Route path="lots" element={<Lots />} />
            <Route path="lots/:tradeId" element={<LotCard />} />
            <Route path="companies/:stir" element={<Company />} />
            <Route path="graph" element={<Navigate to="/tarmoq" replace />} />
            <Route path="tarmoq" element={<Suspense fallback={lazyFallback}><Tarmoq /></Suspense>} />
            <Route path="kompaniya/:id" element={<Suspense fallback={lazyFallback}><Profile /></Suspense>} />
            <Route path="guruh/:id" element={<Suspense fallback={lazyFallback}><Guruh /></Suspense>} />
            <Route path="guruhlar" element={<Suspense fallback={lazyFallback}><Guruhlar /></Suspense>} />
            <Route path="xarita" element={<Suspense fallback={lazyFallback}><Xarita /></Suspense>} />
            <Route path="tahlil" element={<Suspense fallback={lazyFallback}><Tahlil /></Suspense>} />
            <Route path="ssenariy" element={<Suspense fallback={lazyFallback}><Ssenariy /></Suspense>} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
        </SessionProvider>
      </BrowserRouter>
    </MaskProvider>
    </ThemeProvider>
  );
}
