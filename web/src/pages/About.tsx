import type { ReactNode } from "react";
import { getAbout } from "../content/about";
import { api } from "../api";
import { useApi } from "../useApi";
import { fmtInt } from "../format";
import { Panel } from "../components/Panel";
import IndicatorsTable from "../components/IndicatorsTable";
import { Link } from "react-router-dom";
import { uz } from "../i18n/uz";

function ExtLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="font-semibold text-accent hover:underline">
      {children}
    </a>
  );
}

export default function About() {
  const a = getAbout();
  const eda = useApi((s) => api.eda(true, s), "about-eda");
  const vol = (k: string, fb: number) => {
    const v = eda.data?.volumes?.[k];
    return typeof v === "number" ? v : fb;
  };
  return (
    <div className="space-y-8">
      <div className="max-w-3xl">
        <h1 className="page-title">{a.title}</h1>
        <p className="mt-2 text-lg text-ink-2">{a.lead}</p>
      </div>

      <Panel title={a.problem.title}>
        <p className="max-w-3xl text-[17px] leading-relaxed">{a.problem.text}</p>
        <ul className="mt-4 grid gap-3 lg:grid-cols-3">
          {a.problem.facts.map((f) => (
            <li key={f.text} className="rounded-md border border-line bg-canvas p-4">
              <p className="text-[15px] leading-relaxed">{f.text}</p>
              <p className="mt-2 text-sm text-muted">
                {a.problem.sourceLabel}:{" "}
                {f.url ? <ExtLink href={f.url}>{f.source}</ExtLink> : <>{f.source} ({a.problem.pendingLink})</>}
              </p>
            </li>
          ))}
        </ul>
      </Panel>

      <Panel title={a.steps.title}>
        <ol className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {a.steps.items.map((s, i) => (
            <li key={s.title} className="flex gap-3">
              <span aria-hidden className="flex size-8 shrink-0 items-center justify-center rounded-full bg-accent-soft font-semibold text-accent tnum">
                {i + 1}
              </span>
              <div>
                <p className="font-semibold">{s.title}</p>
                <p className="mt-0.5 text-[15px] text-ink-2">{s.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={a.data.title}>
          <div className="grid grid-cols-3 gap-px overflow-hidden rounded-md border border-line bg-line [&>*]:bg-surface">
            {a.data.volumes.map((v) => (
              <div key={v.label} className="px-3 py-3">
                <p className="figure text-2xl font-bold">{fmtInt(vol(v.key, v.fallback))}</p>
                <p className="text-sm text-muted">{v.label}</p>
              </div>
            ))}
          </div>
          <ul className="mt-4 space-y-2">
            {a.data.sources.map((s) => (
              <li key={s.name} className="text-[15px]">
                {s.url ? <ExtLink href={s.url}>{s.name}</ExtLink> : <span className="font-semibold">{s.name}</span>}
                <span className="text-ink-2">: {s.text}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-sm text-muted">{a.data.attribution}</p>
        </Panel>

        <Panel title={a.model.title}>
          <div className="space-y-3">
            {a.model.paragraphs.map((p) => (
              <p key={p} className="text-[15px] leading-relaxed">{p}</p>
            ))}
          </div>
        </Panel>
      </div>

      <IndicatorsTable />

      <Panel title={a.legal.title}>
        <p className="max-w-4xl text-[15px] leading-relaxed">{a.legal.text}</p>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={a.routing.title}>
          <ul className="space-y-4">
            {a.routing.rules.map((r, i) => (
              <li key={r.title}>
                <span className={`inline-flex rounded px-2 py-0.5 text-sm ${i === 0 ? "bg-accent-soft text-accent" : "border border-ink-2 text-ink"}`}>
                  {r.title}
                </span>
                <p className="mt-1.5 text-[15px] leading-relaxed">{r.text}</p>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel title={a.privacy.title}>
          <ul className="list-disc space-y-2 pl-5 text-[15px] leading-relaxed">
            {a.privacy.items.map((p) => <li key={p}>{p}</li>)}
          </ul>
        </Panel>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={a.team.title}>
          <ul className="divide-y divide-line">
            {a.team.members.map((m) => (
              <li key={m.name} className="flex justify-between gap-3 py-2.5 text-[15px]">
                <span className="font-semibold">{m.name}</span>
                <span className="text-muted">{m.role}</span>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel title={a.links.title}>
          <ul className="space-y-2">
            <li className="text-[15px]">
              <Link to="/holat" className="font-semibold text-accent hover:underline">{uz.holat.aboutLink}</Link>
            </li>
            <li className="text-[15px]">
              <Link to="/ssenariy" className="font-semibold text-accent hover:underline">{uz.ssenariy.open}</Link>
            </li>
            {a.links.items.map((l) => (
              <li key={l.url} className="text-[15px]">
                <ExtLink href={l.url}>{l.label}</ExtLink>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </div>
  );
}
