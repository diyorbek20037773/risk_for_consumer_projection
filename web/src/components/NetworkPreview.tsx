import { Link } from "react-router-dom";
import { api } from "../api";
import { useMask } from "../mask";
import { useApi } from "../useApi";
import NetCanvas from "./NetCanvas";
import { ErrorState } from "./States";
import { uz } from "../i18n/uz";

/** Small, non-interactive network snapshot for the overview page; the whole card links to /tarmoq. */
export default function NetworkPreview() {
  const { mask } = useMask();
  const { data, error, reload } = useApi((s) => api.network({ limit_nodes: 90 }, mask, s), `np-${mask}`);
  if (error && !data) return <div className="p-4"><ErrorState error={error} onRetry={reload} /></div>;
  if (!data) return <div role="status" className="loader-delay p-4 text-muted">{uz.common.loading}</div>;
  return (
    <Link to="/tarmoq" aria-label={uz.overview.openNetwork} className="block h-full w-full rounded-b-lg">
      <NetCanvas data={data} interactive={false} />
    </Link>
  );
}
