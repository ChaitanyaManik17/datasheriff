'use client';

import React from 'react';
import Link from 'next/link';
import { AlertCircle, AlertTriangle, ArrowUpRight, CheckCircle2, Clock3, Info } from 'lucide-react';
import { Incident } from '../lib/mock-data';

const severityConfig = {
  CRITICAL: { icon: AlertCircle, color: 'text-rose-300', bg: 'bg-rose-300/10', border: 'border-rose-300/15' },
  HIGH: { icon: AlertTriangle, color: 'text-orange-300', bg: 'bg-orange-300/10', border: 'border-orange-300/15' },
  MEDIUM: { icon: Info, color: 'text-amber-300', bg: 'bg-amber-300/10', border: 'border-amber-300/15' },
  LOW: { icon: Info, color: 'text-slate-400', bg: 'bg-slate-800', border: 'border-slate-700' },
};

const statusColors = {
  OPEN: 'text-amber-300',
  IN_PROGRESS: 'text-cyan-300',
  WAITING_APPROVAL: 'text-violet-300',
  RESOLVED: 'text-emerald-300',
};

function relativeTime(timestamp: string): string {
  const minutes = Math.max(0, Math.floor((Date.now() - new Date(timestamp).getTime()) / 60_000));
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ago`;
}

export default function IncidentCard({
  incident,
  selected = false,
  onSelect,
}: {
  incident: Incident;
  selected?: boolean;
  onSelect?: () => void;
}) {
  const config = severityConfig[incident.severity];
  const Icon = config.icon;

  return (
    <article
      onClick={onSelect}
      className={`group cursor-pointer rounded-2xl border p-4 transition duration-200 hover:-translate-y-0.5 ${
        selected
          ? 'border-cyan-300/25 bg-cyan-300/[0.055] shadow-[0_15px_45px_rgba(0,0,0,0.16)]'
          : 'border-white/[0.07] bg-[#0d1017] hover:border-white/[0.13]'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <div className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border ${config.bg} ${config.border}`}>
            <Icon className={config.color} size={17} />
          </div>
          <div className="min-w-0">
            <div className={`text-[10px] font-bold uppercase tracking-[0.16em] ${config.color}`}>{incident.severity}</div>
            <h3 className="mt-1 truncate text-sm font-semibold text-slate-100">{incident.title}</h3>
            <p className="mt-1 truncate font-mono text-[10px] text-slate-600">{incident.assetName}</p>
          </div>
        </div>
        <Link
          href={`/incidents/${incident.id}`}
          onClick={(event) => event.stopPropagation()}
          aria-label={`Open ${incident.title}`}
          className="rounded-lg p-1.5 text-slate-600 transition hover:bg-white/[0.05] hover:text-cyan-300"
        >
          <ArrowUpRight size={16} />
        </Link>
      </div>

      <p className="mt-3 line-clamp-2 text-xs leading-5 text-slate-400">{incident.description}</p>

      <div className="mt-3 flex items-center justify-between border-t border-white/[0.06] pt-3 text-[10px]">
        <div className="flex items-center gap-1.5 text-slate-600">
          <Clock3 size={12} /> {relativeTime(incident.detectedAt)}
        </div>
        <div className={`flex items-center gap-1.5 font-semibold uppercase tracking-[0.12em] ${statusColors[incident.status]}`}>
          {incident.status === 'RESOLVED' && <CheckCircle2 size={12} />}
          {incident.status.replaceAll('_', ' ')}
        </div>
      </div>
    </article>
  );
}
