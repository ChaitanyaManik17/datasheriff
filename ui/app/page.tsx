'use client';

import React, { useEffect, useState } from 'react';
import { Incident, fetchIncidents, fetchAgentTraces, fetchFixArtifacts } from '../lib/api';
import IncidentCard from '../components/IncidentCard';
import AgentTrace from '../components/AgentTrace';
import FixArtifact from '../components/FixArtifact';
import { Shield, Activity, CheckCircle, Clock } from 'lucide-react';
import { motion } from 'framer-motion';

export default function Dashboard() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [activeIncidentId, setActiveIncidentId] = useState<string | null>(null);
  const [traces, setTraces] = useState<any[]>([]);
  const [artifacts, setArtifacts] = useState<any[]>([]);

  useEffect(() => {
    fetchIncidents().then(data => {
      setIncidents(data);
      if (data.length > 0) {
        setActiveIncidentId(data[0].id);
      }
    });
  }, []);

  useEffect(() => {
    if (activeIncidentId) {
      fetchAgentTraces(activeIncidentId).then(setTraces);
      fetchFixArtifacts(activeIncidentId).then(setArtifacts);
    }
  }, [activeIncidentId]);

  const activeIncidentsCount = incidents.filter(i => i.status !== 'RESOLVED').length;
  const resolvedToday = incidents.filter(i => i.status === 'RESOLVED').length;

  return (
    <div className="p-6 max-w-[1600px] mx-auto space-y-6">
      {/* Header */}
      <header className="flex justify-between items-center pb-4 border-b border-border">
        <div className="flex items-center gap-3">
          <div className="bg-accent/20 p-2 rounded-lg text-accent">
            <Shield size={32} />
          </div>
          <div>
            <h1 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-teal-400">
              DataSheriff
            </h1>
            <p className="text-sm text-gray-400 font-mono tracking-widest uppercase">Autonomous Command Center</p>
          </div>
        </div>
        
        <div className="flex items-center gap-2 bg-gray-900/50 border border-border px-4 py-2 rounded-full">
          <div className="w-2.5 h-2.5 rounded-full bg-success animate-pulse"></div>
          <span className="text-sm font-medium text-gray-200">SYSTEM ACTIVE</span>
        </div>
      </header>

      {/* Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: 'Active Incidents', value: activeIncidentsCount, icon: Activity, color: 'text-danger' },
          { label: 'Assets Protected', value: '14,239', icon: Shield, color: 'text-accent' },
          { label: 'Resolved Today', value: resolvedToday, icon: CheckCircle, color: 'text-success' },
          { label: 'Avg Resolution Time', value: '4m 12s', icon: Clock, color: 'text-warning' },
        ].map((stat, i) => (
          <motion.div 
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.1 }}
            key={stat.label} 
            className="glass-card p-4 flex items-center justify-between"
          >
            <div>
              <p className="text-sm text-gray-400 font-medium">{stat.label}</p>
              <h2 className="text-3xl font-bold mt-1">{stat.value}</h2>
            </div>
            <div className={`p-3 rounded-full bg-gray-800 ${stat.color}`}>
              <stat.icon size={24} />
            </div>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-[calc(100vh-240px)]">
        {/* Left Column: Incidents List */}
        <div className="lg:col-span-5 flex flex-col gap-4 overflow-hidden">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Activity size={18} className="text-accent" />
            Live Incident Feed
          </h2>
          <div className="overflow-y-auto pr-2 pb-10 space-y-4">
            {incidents.map((incident) => (
              <div key={incident.id} onClick={() => setActiveIncidentId(incident.id)} className="cursor-pointer">
                <IncidentCard incident={incident} />
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Agent Traces & Artifacts */}
        <div className="lg:col-span-7 flex flex-col gap-6 overflow-hidden">
          {/* Top Half: Agent Trace Feed */}
          <div className="flex-1 overflow-hidden flex flex-col">
            <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
              <Shield size={18} className="text-accent" />
              Agent Activity
            </h2>
            <div className="glass-card p-6 flex-1 overflow-y-auto">
              {traces.length > 0 ? (
                <AgentTrace steps={traces} />
              ) : (
                <div className="h-full flex items-center justify-center text-gray-500">
                  Select an incident to view agent activity
                </div>
              )}
            </div>
          </div>

          {/* Bottom Half: Fix Artifacts Preview */}
          {artifacts.length > 0 && (
            <div className="flex-1 overflow-hidden flex flex-col max-h-[400px]">
              <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
                <CheckCircle size={18} className="text-success" />
                Proposed Fix
              </h2>
              <div className="flex-1">
                 <FixArtifact artifacts={artifacts} incidentId={activeIncidentId!} />
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
