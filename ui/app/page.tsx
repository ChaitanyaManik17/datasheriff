'use client';

import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  Database,
  GitPullRequest,
  History,
  Network,
  Play,
  Radio,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { motion } from 'framer-motion';
import { AgentStep, FixArtifact as FixArtifactType, Incident } from '../lib/mock-data';
import { fetchAgentTraces, fetchFixArtifacts, fetchIncidents, fetchSystemStatus, SystemStatus } from '../lib/api';
import IncidentCard from '../components/IncidentCard';
import AgentTrace from '../components/AgentTrace';
import FixArtifact from '../components/FixArtifact';

const memoryLoop = [
  { label: 'Detect', detail: 'DataHub assertion', icon: Radio },
  { label: 'Investigate', detail: 'lineage + schema', icon: Network },
  { label: 'Fix', detail: 'grounded code + PR', icon: GitPullRequest },
  { label: 'Remember', detail: 'write back to graph', icon: History },
];

export default function Dashboard() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [activeIncidentId, setActiveIncidentId] = useState<string | null>(null);
  const [traces, setTraces] = useState<AgentStep[]>([]);
  const [artifacts, setArtifacts] = useState<FixArtifactType[]>([]);
  const [systemStatus, setSystemStatus] = useState<SystemStatus>({ mode: 'demo', label: 'Connecting…', lastCheck: null });
  const [replayKey, setReplayKey] = useState(0);

  useEffect(() => {
    Promise.all([fetchIncidents(), fetchSystemStatus()]).then(([incidentData, status]) => {
      setIncidents(incidentData);
      setSystemStatus(status);
      setActiveIncidentId(incidentData[0]?.id ?? null);
    });
  }, []);

  useEffect(() => {
    if (!activeIncidentId) return;
    Promise.all([fetchAgentTraces(activeIncidentId), fetchFixArtifacts(activeIncidentId)]).then(
      ([traceData, artifactData]) => {
        setTraces(traceData);
        setArtifacts(artifactData);
      },
    );
  }, [activeIncidentId]);

  const activeIncident = useMemo(
    () => incidents.find((incident) => incident.id === activeIncidentId) ?? incidents[0],
    [activeIncidentId, incidents],
  );

  const resolvedCount = incidents.filter((incident) => incident.status === 'RESOLVED').length;

  return (
    <main className="min-h-screen pb-12">
      <header className="sticky top-0 z-50 border-b border-white/[0.07] bg-[#07080c]/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1560px] items-center justify-between gap-4 px-5 py-3.5 sm:px-8">
          <div className="flex items-center gap-3">
            <div className="brand-mark" aria-hidden="true">DS</div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-semibold tracking-tight text-white">DataSheriff</span>
                <span className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-cyan-200">
                  powered by DataHub
                </span>
              </div>
              <p className="hidden text-xs text-slate-500 sm:block">Autonomous data incident command</p>
            </div>
          </div>

          <div className={`status-pill ${systemStatus.mode === 'live' ? 'status-live' : ''}`}>
            <span className="status-dot" />
            <span>{systemStatus.label}</span>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-[1560px] space-y-7 px-5 pt-8 sm:px-8">
        <section className="hero-grid overflow-hidden rounded-[28px] border border-white/[0.08]">
          <div className="relative z-10 max-w-3xl p-7 sm:p-10 lg:p-12">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-amber-300/20 bg-amber-300/[0.08] px-3 py-1.5 text-xs font-medium text-amber-200">
              <Sparkles size={14} /> Institutional memory for every data incident
            </div>
            <h1 className="max-w-3xl text-4xl font-semibold leading-[1.04] tracking-[-0.04em] text-white sm:text-5xl lg:text-6xl">
              Incident response that leaves your data graph smarter.
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-7 text-slate-300 sm:text-lg">
              DataSheriff detects a DataHub signal, traces its real blast radius, protects downstream ML, generates a reviewable fix, and writes the lesson back into the context graph.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => setReplayKey((key) => key + 1)}
                className="primary-button"
              >
                <Play size={16} fill="currentColor" /> Replay autonomous triage
              </button>
              {activeIncident && (
                <a href={`/incidents/${activeIncident.id}`} className="secondary-button">
                  Open incident evidence <ArrowRight size={16} />
                </a>
              )}
            </div>
          </div>

          <div className="relative hidden min-h-[430px] lg:block">
            <div className="context-orbit context-orbit-lg" />
            <div className="context-orbit context-orbit-sm" />
            <div className="absolute left-1/2 top-1/2 flex h-32 w-32 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border border-cyan-300/30 bg-[#091923] shadow-[0_0_80px_rgba(34,211,238,0.16)]">
              <div className="text-center">
                <Database className="mx-auto text-cyan-300" size={30} />
                <div className="mt-2 text-xs font-semibold uppercase tracking-[0.18em] text-cyan-100">DataHub</div>
                <div className="text-[10px] text-slate-500">context graph</div>
              </div>
            </div>
            <div className="orbit-chip left-[6%] top-[19%]"><Radio size={15} /> Assertion</div>
            <div className="orbit-chip right-[8%] top-[22%]"><Network size={15} /> 47 assets</div>
            <div className="orbit-chip bottom-[20%] left-[4%]"><Bot size={15} /> 6 agents</div>
            <div className="orbit-chip bottom-[18%] right-[7%]"><History size={15} /> memory written</div>
          </div>
        </section>

        <section className="memory-loop" aria-label="DataSheriff institutional memory loop">
          <div className="mb-4 flex items-end justify-between gap-4 px-1">
            <div>
              <p className="eyebrow">The differentiator</p>
              <h2 className="mt-1 text-xl font-semibold text-white">DataHub closes the loop</h2>
            </div>
            <p className="hidden max-w-md text-right text-sm leading-6 text-slate-500 md:block">
              The next engineer or agent inherits the incident history, failure mode, owner, impact, and fix.
            </p>
          </div>
          <div className="grid gap-2 md:grid-cols-4">
            {memoryLoop.map((stage, index) => (
              <div key={stage.label} className="loop-stage">
                <div className="flex items-center gap-3">
                  <div className="loop-icon"><stage.icon size={18} /></div>
                  <div>
                    <div className="text-sm font-semibold text-slate-100"><span className="mr-2 text-slate-600">0{index + 1}</span>{stage.label}</div>
                    <div className="mt-0.5 text-xs text-slate-500">{stage.detail}</div>
                  </div>
                </div>
                {index < memoryLoop.length - 1 && <ArrowRight className="loop-arrow" size={16} />}
              </div>
            ))}
          </div>
        </section>

        <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {[
            { label: 'Assets in current blast radius', value: activeIncident?.affectedAssets ?? '—', icon: Network, tone: 'text-cyan-300' },
            { label: 'Production ML models protected', value: activeIncident?.mlModelsAtRisk ?? '—', icon: ShieldCheck, tone: 'text-amber-300' },
            { label: 'Incidents resolved today', value: resolvedCount, icon: CheckCircle2, tone: 'text-emerald-300' },
            { label: 'Median detect → fix', value: '4m 12s', icon: Activity, tone: 'text-violet-300' },
          ].map((stat, index) => (
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.06 }}
              key={stat.label}
              className="metric-card"
            >
              <stat.icon size={18} className={stat.tone} />
              <div className="mt-6 text-3xl font-semibold tracking-tight text-white">{stat.value}</div>
              <div className="mt-1 text-xs leading-5 text-slate-500">{stat.label}</div>
            </motion.div>
          ))}
        </section>

        <section className="grid gap-6 xl:grid-cols-12">
          <div className="xl:col-span-4">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Signal queue</p>
                <h2>Live incidents</h2>
              </div>
              <span>{incidents.length} tracked</span>
            </div>
            <div className="space-y-3">
              {incidents.map((incident) => (
                <IncidentCard
                  key={incident.id}
                  incident={incident}
                  selected={incident.id === activeIncidentId}
                  onSelect={() => setActiveIncidentId(incident.id)}
                />
              ))}
            </div>
          </div>

          <div className="xl:col-span-8">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Explainable autonomy</p>
                <h2>Investigation trace</h2>
              </div>
              <span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-cyan-300" /> grounded in DataHub</span>
            </div>
            <div className="grid gap-5 2xl:grid-cols-[minmax(0,1fr)_minmax(360px,0.86fr)]">
              <div className="panel min-h-[600px] p-5 sm:p-6">
                <AgentTrace key={`${activeIncidentId}-${replayKey}`} steps={traces} />
              </div>
              <div className="min-h-[600px]">
                <FixArtifact key={activeIncidentId} artifacts={artifacts} incidentId={activeIncidentId ?? ''} />
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
