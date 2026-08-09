'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Activity, Bot, CheckCircle2, Clock3, Database, GitCommit, Loader2, Search, Sparkles } from 'lucide-react';
import { AgentStep } from '../lib/mock-data';

const agentConfig = {
  Watchdog: { icon: Bot, color: 'text-rose-300', bg: 'bg-rose-300/[0.08]' },
  'Lineage Detective': { icon: Search, color: 'text-cyan-300', bg: 'bg-cyan-300/[0.08]' },
  'Schema Inspector': { icon: Database, color: 'text-violet-300', bg: 'bg-violet-300/[0.08]' },
  'ML Impact Assessor': { icon: Activity, color: 'text-amber-300', bg: 'bg-amber-300/[0.08]' },
  'Fix Synthesizer': { icon: Sparkles, color: 'text-emerald-300', bg: 'bg-emerald-300/[0.08]' },
  'Knowledge Crystallizer': { icon: GitCommit, color: 'text-teal-300', bg: 'bg-teal-300/[0.08]' },
};

export default function AgentTrace({ steps }: { steps: AgentStep[] }) {
  const [visibleSteps, setVisibleSteps] = useState<AgentStep[]>([]);

  useEffect(() => {
    if (!steps.length) return;
    let index = 0;
    const interval = window.setInterval(() => {
      setVisibleSteps((current) => [...current, steps[index]]);
      index += 1;
      if (index >= steps.length) window.clearInterval(interval);
    }, 360);
    return () => window.clearInterval(interval);
  }, [steps]);

  if (!steps.length) {
    return <div className="flex min-h-80 items-center justify-center text-sm text-slate-600">Select an incident to inspect the agent trace.</div>;
  }

  return (
    <div className="space-y-1">
      {visibleSteps.filter(Boolean).map((step, index) => {
        const config = agentConfig[step.agentType as keyof typeof agentConfig] ?? agentConfig['Lineage Detective'];
        const Icon = config.icon;
        return (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            key={step.id}
            className="relative flex gap-3 pb-4"
          >
            {index < steps.length - 1 && <div className="absolute bottom-0 left-[18px] top-9 w-px bg-white/[0.07]" />}
            <div className={`relative z-10 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-white/[0.07] ${config.bg}`}>
              <Icon className={config.color} size={17} />
            </div>
            <div className="min-w-0 flex-1 rounded-xl border border-white/[0.06] bg-white/[0.02] p-3.5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className={`text-[9px] font-bold uppercase tracking-[0.16em] ${config.color}`}>{step.agentType}</div>
                  <h3 className="mt-1 text-sm font-semibold text-slate-100">{step.action}</h3>
                </div>
                <div className="flex shrink-0 items-center gap-1.5 text-[10px] text-slate-600">
                  {step.durationMs > 0 && <span>{step.durationMs.toLocaleString()}ms</span>}
                  {step.status === 'COMPLETED' && <CheckCircle2 size={14} className="text-emerald-300" />}
                  {step.status === 'RUNNING' && <Loader2 size={14} className="animate-spin text-cyan-300" />}
                  {step.status === 'QUEUED' && <Clock3 size={14} className="text-amber-300" />}
                </div>
              </div>
              <p className="mt-2 text-xs leading-5 text-slate-400">{step.reasoning}</p>
              {step.source && (
                <div className="mt-2.5 inline-flex rounded-md border border-white/[0.06] bg-black/20 px-2 py-1 font-mono text-[9px] text-slate-600">
                  source · {step.source}
                </div>
              )}
            </div>
          </motion.div>
        );
      })}

      {visibleSteps.length < steps.length && (
        <div className="flex items-center justify-center gap-2 py-3 text-xs text-slate-600">
          <Loader2 size={14} className="animate-spin" /> coordinating next agent
        </div>
      )}
    </div>
  );
}
