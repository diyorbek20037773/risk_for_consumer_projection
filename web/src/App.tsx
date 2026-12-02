import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { ButtonLink } from "./components/Buttons";
import { EmptyState, LoadingBlock } from "./components/States";
import { uz } from "./i18n/uz";
import { MaskProvider } from "./mask";
import Overview from "./pages/Overview";
import Lots from "./pages/Lots";
import LotCard from "./pages/LotCard";
import Company from "./pages/Company";
import Nazorat from "./pages/Nazorat";
import Komissiya from "./pages/Komissiya";
import About from "./pages/About";

// The graph bundle (canvas + d3-force) is the heaviest; load it on demand.
const Graph = lazy(() => import("./pages/Graph"));
const Tarmoq = lazy(() => import("./pages/Tarmoq"));
const Profile = lazy(() => import("./pages/Profile"));
const lazyFallback = <div className="p-6"><LoadingBlock rows={4} /></div>;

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
    <MaskProvider>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Overview />} />
            <Route path="nazorat" element={<Nazorat />} />
            <Route path="komissiya" element={<Komissiya />} />
            <Route path="haqida" element={<About />} />
            <Route path="lots" element={<Lots />} />
            <Route path="lots/:tradeId" element={<LotCard />} />
            <Route path="companies/:stir" element={<Company />} />
            <Route
              path="graph"
              element={
                <Suspense fallback={<div className="p-6"><LoadingBlock rows={4} /></div>}>
                  <Graph />
                </Suspense>
              }
            />
            <Route path="tarmoq" element={<Suspense fallback={lazyFallback}><Tarmoq /></Suspense>} />
            <Route path="kompaniya/:id" element={<Suspense fallback={lazyFallback}><Profile /></Suspense>} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </MaskProvider>
  );
}
