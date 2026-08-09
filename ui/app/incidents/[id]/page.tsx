'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import {
  ArrowLeft,
  Bot,
  CheckCircle2,
  CircleDashed,
  Database,
  GitCommit,
  Network,
  Search,
  ShieldAlert,
  Sparkles,
  UserRound,
} from 'lucide-react';
import { AgentStep, BlastRadiusData, FixArtifact as FixArtifactType, Incident } from '../../../lib/mock-data';
import { fetchAgentTraces, fetchBlastRadius, fetchFixArtifacts, fetchIncident } from '../../../lib/api';
import BlastRadius from './blast-radius';
import AgentTrace from '../../../components/AgentTrace';
import FixArtifact from '../../../components/FixArtifact';

export default function IncidentDetail() {
  const params = useParams<{ id: string }>();
  const incidentId = params.id;
  const [incident, setIncident] = useState<Incident | null>(null);
  const [traces, setTraces] = useState<AgentStep[]>([]);
  const [artifacts, setArtifacts] = useState<FixArtifactType[]>([]);
  const [blastRadius, setBlastRadius] = useState<BlastRadiusData | null>(null);

  useEffect(() => {
    Promise.all([
      fetchIncident(incidentId),
      fetchAgentTraces(incidentId),
      fetchFixArtifacts(incidentId),
      fetchBlastRadius(incidentId),
    ]).then(([incidentData, traceData, artifactData, blastData]) => {
      setIncident(incidentData);
      setTraces(traceData);
      setArtifacts(artifactData);
      setBlastRadius(blastData);
    });
  }, [incidentId]);

  if (!incident) {
    return <div className="flex min-h-screen items-center justify-center gap-2 text-sm text-slate-600"><CircleDashed className="animate-spin" size={16} /> Loading incident evidence…</div>;
  }

  const isResolved = incident.status === 'RESOLVED';

  return (
    <main className="min-h-screen pb-12">
      <header className="sticky top-0 z-50 border-b border-white/[0.07] bg-[#07080c]/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1560px] items-center gap-4 px-5 py-3.5 sm:px-8">
          <Link href="/" className="rounded-lg p-2 text-slate-500 transition hover:bg-white/[0.05] hover:text-white" aria-label="Back to command center">
            <ArrowLeft size={18} />
          </Link>
          <div className="brand-mark" aria-hidden="true">DS</div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-full border px-2 py-0.5 text-[9px] font-bold uppercase tracking-[0.16em] ${
                incident.severity === 'CRITICAL' ? 'border-rose-300/20 bg-rose-300/[0.08] text-rose-300' : 'border-amber-300/20 bg-amber-300/[0.08] text-amber-300'
              }`}>{incident.severity}</span>
              <h1 className="truncate text-sm font-semibold text-slate-100 sm:text-base">{incident.title}</h1>
            </div>
            <p className="mt-1 truncate font-mono text-[9px] text-slate-600 sm:text-[10px]">{incident.urn}</p>
          </div>
          <div className={`hidden items-center gap-2 rounded-full border px-3 py-1.5 text-[10px] font-semibold uppercase tracking-[0.12em] sm:flex ${
            isResolved ? 'border-emerald-300/20 bg-emerald-300/[0.07] text-emerald-200' : 'border-violet-300/20 bg-violet-300/[0.07] text-violet-200'
          }`}>
            {isResolved ? <CheckCircle2 size={13} /> : <Bot size={13} />}
            {incident.status.replaceAll('_', ' ')}
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-[1560px] space-y-7 px-5 pt-7 sm:px-8">
        <section className="grid gap-3 lg:grid-cols-[1.4fr_0.6fr]">
          <div className="panel p-5 sm:p-6">
            <p className="eyebrow">Root-cause verdict</p>
            <h2 className="mt-2 max-w-4xl text-2xl font-semibold leading-tight tracking-[-0.025em] text-white sm:text-3xl">{incident.rootCause}</h2>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-400">{incident.description}</p>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="metric-card">
              <Network size={18} className="text-cyan-300" />
              <div className="mt-5 text-3xl font-semibold text-white">{incident.affectedAssets}</div>
              <div className="mt-1 text-[10px] leading-4 text-slate-500">downstream assets across 3 hops</div>
            </div>
            <div className="metric-card">
              <ShieldAlert size={18} className="text-amber-300" />
              <div className="mt-5 text-3xl font-semibold text-white">{incident.mlModelsAtRisk}</div>
              <div className="mt-1 text-[10px] leading-4 text-slate-500">production ML models protected</div>
            </div>
            <div className="col-span-2 flex items-center gap-3 rounded-2xl border border-white/[0.07] bg-[#0d1017] p-4">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-300/[0.08] text-violet-300"><UserRound size={17} /></div>
              <div>
                <div className="text-[9px] font-bold uppercase tracking-[0.16em] text-slate-600">Accountable owner</div>
                <div className="mt-1 text-xs font-semibold text-slate-200">{incident.owner}</div>
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-12">
          <div className="space-y-6 xl:col-span-7">
            <div>
              <div className="section-heading">
                <div><p className="eyebrow">Context graph evidence</p><h2>Impact blast radius</h2></div>
                <span>DataHub lineage · 3 hops</span>
              </div>
              <div className="panel p-3 sm:p-4"><BlastRadius data={blastRadius} /></div>
            </div>

            <div>
              <div className="section-heading">
                <div><p className="eyebrow">Metadata diff</p><h2>Breaking contract</h2></div>
                <span>catalog schema + dbt context</span>
              </div>
              <div className="panel p-5">
                {incident.schemaChanges.length ? incident.schemaChanges.map((change) => (
                  <div key={`${change.type}-${change.field}`} className="grid gap-3 sm:grid-cols-[1fr_auto_1fr] sm:items-center">
                    <div className="rounded-xl border border-rose-300/10 bg-rose-300/[0.05] p-4 font-mono text-xs text-rose-200">
                      <div className="mb-1 text-[9px] font-bold uppercase tracking-[0.16em] text-rose-300/60">Before</div>
                      − {change.before}
                    </div>
                    <div className="text-center text-slate-700">→</div>
                    <div className="rounded-xl border border-emerald-300/10 bg-emerald-300/[0.05] p-4 font-mono text-xs text-emerald-200">
                      <div className="mb-1 text-[9px] font-bold uppercase tracking-[0.16em] text-emerald-300/60">After</div>
                      + {change.after}
                    </div>
                  </div>
                )) : <div className="text-sm text-slate-500">No breaking schema changes were associated with this incident.</div>}
              </div>
            </div>

            <div>
              <div className="section-heading">
                <div><p className="eyebrow">Production artifact</p><h2>Generated fix</h2></div>
                <span>review before merge</span>
              </div>
              <div className="min-h-[620px]"><FixArtifact key={incident.id} artifacts={artifacts} incidentId={incident.id} /></div>
            </div>
          </div>

          <div className="space-y-6 xl:col-span-5">
            <div>
              <div className="section-heading">
                <div><p className="eyebrow">Agent observability</p><h2>Autonomous trace</h2></div>
                <span className="flex items-center gap-1"><Search size={11} /> explainable</span>
              </div>
              <div className="panel p-5"><AgentTrace key={incident.id} steps={traces} /></div>
            </div>

            <div>
              <div className="section-heading">
                <div><p className="eyebrow">Institutional memory</p><h2>DataHub write-back receipt</h2></div>
                <span>{isResolved ? 'committed to graph' : 'armed after approval'}</span>
              </div>
              <div className="panel overflow-hidden">
                <div className="border-b border-white/[0.07] bg-gradient-to-r from-teal-300/[0.06] to-transparent p-5">
                  <div className="flex items-start gap-3">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-300/[0.09] text-teal-300"><Database size={18} /></div>
                    <div>
                      <div className="text-sm font-semibold text-slate-100">The graph remembers the resolution</div>
                      <p className="mt-1 text-xs leading-5 text-slate-500">Future agents discover this failure mode before they repeat the investigation.</p>
                    </div>
                  </div>
                </div>
                <div className="divide-y divide-white/[0.06] px-5">
                  {incident.knowledgeWrites.map((write) => (
                    <div key={write.label} className="flex items-center justify-between gap-4 py-3.5">
                      <div>
                        <div className="text-xs font-medium text-slate-300">{write.label}</div>
                        <div className="mt-1 font-mono text-[9px] text-slate-600">{write.value}</div>
                      </div>
                      {write.status === 'written' ? <CheckCircle2 size={15} className="shrink-0 text-emerald-300" /> : <CircleDashed size={15} className="shrink-0 text-amber-300" />}
                    </div>
                  ))}
                </div>
                <div className="flex items-center gap-2 border-t border-white/[0.07] bg-black/20 px-5 py-3 text-[10px] text-slate-600">
                  <GitCommit size={12} className="text-teal-300" />
                  {incident.datahubIncidentUrn ?? 'Write-back transaction waits for human approval'}
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-cyan-300/10 bg-cyan-300/[0.035] p-5">
              <div className="flex items-center gap-2 text-xs font-semibold text-cyan-200"><Sparkles size={14} /> Why this is safe autonomy</div>
              <p className="mt-2 text-xs leading-5 text-slate-500">Agents can investigate and prepare changes autonomously. Production mutation remains behind a human checkpoint, and every step carries its DataHub evidence.</p>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
