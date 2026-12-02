import { Link } from "react-router-dom";
import { api } from "../api";
import { Panel } from "../components/Panel";
import { EmptyState, ErrorState, LoadingBlock } from "../components/States";
import { fmtInt, fmtMoney } from "../format";
import { uz } from "../i18n/uz";
import { useMask } from "../mask";
import { useApi } from "../useApi";

const t = uz.guruh;

export default function Guruhlar() {
  const { mask } = useMask();
  const { data, error, reload } = useApi((s) => api.groups(mask, s), `groups-${mask}`);
  return (
    <div className="space-y-6">
      <div className="max-w-3xl">
        <h1 className="page-title">{t.listTitle}</h1>
        {data && <p className="mt-1 text-muted">{t.listLead(fmtInt(data.total), fmtInt(data.lots))}</p>}
      </div>
      {error && !data ? (
        <ErrorState error={error} onRetry={reload} />
      ) : !data ? (
        <LoadingBlock rows={8} />
      ) : data.groups.length === 0 ? (
        <EmptyState title={t.empty} hint={t.emptyHint} />
      ) : (
        <Panel title={t.listTitle} note={`${t.value}: ${fmtMoney(data.value)}`} bodyClassName="">
          <div className="hidden overflow-x-auto md:block">
            <table className="w-full border-collapse text-left text-[15px]">
              <thead>
                <tr className="border-b border-line text-sm text-muted">
                  <th scope="col" className="py-2.5 pl-5 pr-3 font-semibold">{t.group}</th>
                  <th scope="col" className="px-3 py-2.5 font-semibold">{t.top}</th>
                  <th scope="col" className="px-3 py-2.5 text-right font-semibold">{t.firms}</th>
                  <th scope="col" className="px-3 py-2.5 text-right font-semibold">{t.lots}</th>
                  <th scope="col" className="px-3 py-2.5 text-right font-semibold">{t.loops}</th>
                  <th scope="col" className="px-3 py-2.5 text-right font-semibold">{t.reciprocal}</th>
                  <th scope="col" className="px-3 py-2.5 pr-5 text-right font-semibold">{t.value}</th>
                </tr>
              </thead>
              <tbody>
                {data.groups.map((g) => (
                  <tr key={g.id} className="border-b border-line align-top last:border-b-0 hover:bg-surface-hover">
                    <td className="py-2.5 pl-5 pr-3"><Link to={`/guruh/${g.id}`} className="font-semibold text-accent hover:underline">{g.id}</Link></td>
                    <td className="max-w-[420px] px-3 py-2.5 text-sm"><p className="line-clamp-2">{g.top.join(", ")}</p></td>
                    <td className="px-3 py-2.5 text-right tnum">{fmtInt(g.members)}</td>
                    <td className="px-3 py-2.5 text-right tnum">{fmtInt(g.lots)}</td>
                    <td className="px-3 py-2.5 text-right tnum">{fmtInt(g.loops)}</td>
                    <td className="px-3 py-2.5 text-right tnum">{fmtInt(g.reciprocal)}</td>
                    <td className="whitespace-nowrap px-3 py-2.5 pr-5 text-right tnum">{fmtMoney(g.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="divide-y divide-line md:hidden">
            {data.groups.map((g) => (
              <li key={g.id}>
                <Link to={`/guruh/${g.id}`} className="block px-4 py-3">
                  <span className="font-semibold text-accent">{g.id}</span>
                  <span className="ml-2 text-sm text-muted">{t.members(g.members)}, {t.edge(g.lots)}</span>
                  <p className="mt-0.5 line-clamp-2 text-sm">{g.top.join(", ")}</p>
                </Link>
              </li>
            ))}
          </ul>
        </Panel>
      )}
      <p className="text-sm text-muted">{t.note}</p>
    </div>
  );
}
