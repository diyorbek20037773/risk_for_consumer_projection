import { useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { regionData } from "../pages/Xarita";
import { uz } from "../i18n/uz";
import { useApi } from "../useApi";
import UzMap from "./UzMap";
import { ErrorState, LoadingBlock } from "./States";

/** Overview map card: red-lot share by region; clicking a region opens /lots filtered to it. */
export default function MapCard() {
  const nav = useNavigate();
  const { data, error, reload } = useApi((s) => api.regions(s), "regions");
  const regions = useMemo(() => (data ? regionData(data, "red_share") : {}), [data]);
  if (error && !data) return <div className="p-4"><ErrorState error={error} onRetry={reload} /></div>;
  if (!data) return <div className="p-4"><LoadingBlock rows={3} /></div>;
  return (
    <div className="p-3">
      <UzMap regions={regions} selected={null} onSelect={(code) => code && nav(`/lots?level=all&region=${encodeURIComponent(code)}`)} height={320} />
      <p className="mt-2 text-sm text-muted">{uz.xarita.cardNote}. {uz.xarita.note}.</p>
    </div>
  );
}
