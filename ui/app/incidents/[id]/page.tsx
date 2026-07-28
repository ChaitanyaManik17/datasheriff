'use client';

import React, { useEffect, useState } from 'react';
import { fetchIncident, fetchAgentTraces, fetchFixArtifacts, fetchBlastRadius, Incident } from '../../../lib/api';
import Link from 'next/link';
import { ArrowLeft, Activity, ShieldAlert, GitCommit, Search, Database } from 'lucide-react';
import BlastRadius from './blast-radius';
import AgentTrace from '../../../components/AgentTrace';
import FixArtifact from '../../../components/FixArtifact';

export default function IncidentDetail({ params }: { params: { id: string } }) {
  const [incident, setIncident] = useState<Incident | null>(null);
  const [traces, setTraces] = useState<any[]>([]);
  const [artifacts, setArtifacts] = useState<any[]>([]);
  const [blastRadius, setBlastRadius] = useState<any>(null);

  useEffect(() => {
    fetchIncident(params.id).then(setIncident);
    fetchAgentTraces(params.id).then(setTraces);
    fetchFixArtifacts(params.id).then(setArtifacts);
    fetchBlastRadius(params.id).then(setBlastRadius);
  }, [params.id]);

  if (!incident) return <div className="p-10 text-center text-gray-500">Loading incident...</div>;

  return (
    <div className="min-h-screen bg-background">
      {/* Top Nav */}
      <div className="border-b border-border bg-black/20 sticky top-0 z-50 backdrop-blur-md">
        <div className="max-w-[1600px] mx-auto px-6 py-4 flex items-center gap-4">
          <Link href="/" className="text-gray-400 hover:text-white transition-colors">
            <ArrowLeft size={24} />
          </Link>
          <div className="flex-1">
            <div className="flex items-center gap-3">
              <span className={`px-2 py-1 rounded text-xs font-bold ${
                incident.severity === 'CRITICAL' ? 'bg-danger/20 text-danger border border-danger/30' : 'bg-warning/20 text-warning'
              }`}>
                {incident.severity}
              </span>
              <h1 className="text-xl font-bold">{incident.title}</h1>
            </div>
            <div className="text-sm text-gray-400 font-mono mt-1">{incident.urn}</div>
          </div>
          <div className="text-right">
            <div className="text-sm font-medium text-purple-400 bg-purple-400/10 px-3 py-1.5 rounded-full border border-purple-400/20 flex items-center gap-2">
              <Activity size={16} className="animate-pulse" />
              {incident.status.replace('_', ' ')}
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-[1600px] mx-auto p-6 grid grid-cols-1 xl:grid-cols-2 gap-8">
        
        {/* Left Column */}
        <div className="space-y-8">
          
          {/* Blast Radius Section */}
          <section>
            <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
              <ShieldAlert size={20} className="text-danger" />
              Impact Blast Radius
            </h2>
            <div className="glass-card p-4">
              <BlastRadius data={blastRadius} />
              
              {/* Context Panel */}
              <div className="mt-4 grid grid-cols-2 gap-4">
                <div className="bg-gray-900/50 p-4 rounded-lg border border-border">
                  <h3 className="text-sm font-medium text-gray-400 mb-2">Schema Changes</h3>
                  <div className="font-mono text-sm">
                    <div className="text-danger line-through">- user_id varchar</div>
                    <div className="text-success mt-1">+ account_id varchar</div>
                  </div>
                </div>
                <div className="bg-warning/5 p-4 rounded-lg border border-warning/20">
                  <h3 className="text-sm font-medium text-warning mb-2">ML Risk Alert</h3>
                  <p className="text-sm text-gray-300">Churn Prediction v2 is at risk of failing due to missing primary join key.</p>
                </div>
              </div>
            </div>
          </section>

          {/* Fix Artifacts Section */}
          <section>
            <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
              <GitCommit size={20} className="text-success" />
              Synthesized Fix Artifacts
            </h2>
            <div className="h-[500px]">
              <FixArtifact artifacts={artifacts} incidentId={incident.id} />
            </div>
          </section>

        </div>

        {/* Right Column */}
        <div className="space-y-8">
          
          {/* Agent Traces Section */}
          <section className="h-[calc(100vh-140px)] flex flex-col">
            <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
              <Search size={20} className="text-accent" />
              Autonomous Investigation Log
            </h2>
            <div className="glass-card p-6 flex-1 overflow-y-auto relative">
              
              <div className="absolute top-4 right-4 flex items-center gap-2 text-xs text-accent bg-accent/10 px-2 py-1 rounded border border-accent/20">
                <Database size={12} /> Live Sync
              </div>
              
              <AgentTrace steps={traces} />
            </div>
          </section>

        </div>

      </div>
    </div>
  );
}
