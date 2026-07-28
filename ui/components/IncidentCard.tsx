'use client';

import React from 'react';
import Link from 'next/link';
import { Incident } from '../lib/mock-data';
import { AlertCircle, AlertTriangle, Info, Clock, CheckCircle, ArrowRight } from 'lucide-react';
import { motion } from 'framer-motion';

const severityConfig = {
  CRITICAL: { icon: AlertCircle, color: 'text-danger', bg: 'bg-danger/10', border: 'border-danger/20', animate: true },
  HIGH: { icon: AlertTriangle, color: 'text-danger', bg: 'bg-danger/10', border: 'border-danger/20', animate: false },
  MEDIUM: { icon: Info, color: 'text-warning', bg: 'bg-warning/10', border: 'border-warning/20', animate: false },
  LOW: { icon: Info, color: 'text-gray-400', bg: 'bg-gray-800', border: 'border-gray-700', animate: false },
};

const statusColors = {
  OPEN: 'text-warning',
  IN_PROGRESS: 'text-accent',
  WAITING_APPROVAL: 'text-purple-400',
  RESOLVED: 'text-success',
};

export default function IncidentCard({ incident }: { incident: Incident }) {
  const config = severityConfig[incident.severity];
  const Icon = config.icon;
  
  const timeAgo = Math.floor((Date.now() - new Date(incident.detectedAt).getTime()) / (1000 * 60));

  return (
    <motion.div 
      whileHover={{ scale: 1.01, y: -2 }}
      className={`glass-card p-5 mb-4 flex flex-col gap-3 transition-all duration-300 hover:border-accent/40`}
    >
      <div className="flex justify-between items-start">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-full ${config.bg} ${config.animate ? 'animate-pulse' : ''}`}>
            <Icon className={`${config.color}`} size={20} />
          </div>
          <div>
            <h3 className="font-semibold text-lg">{incident.title}</h3>
            <p className="text-sm text-gray-400 flex items-center gap-2">
              <span className="font-mono bg-gray-800 px-2 py-0.5 rounded text-xs">{incident.assetName}</span>
            </p>
          </div>
        </div>
        <div className="text-right">
          <div className={`text-xs font-bold px-2 py-1 rounded-full uppercase tracking-wider ${config.bg} ${config.color}`}>
            {incident.severity}
          </div>
        </div>
      </div>
      
      <p className="text-sm text-gray-300 line-clamp-2">{incident.description}</p>
      
      <div className="flex items-center justify-between mt-2 pt-3 border-t border-border">
        <div className="flex items-center gap-4 text-xs text-gray-400">
          <div className="flex items-center gap-1">
            <Clock size={14} />
            <span>{timeAgo}m ago</span>
          </div>
          <div className={`font-semibold flex items-center gap-1 ${statusColors[incident.status]}`}>
            {incident.status === 'RESOLVED' && <CheckCircle size={14} />}
            {incident.status.replace('_', ' ')}
          </div>
        </div>
        
        <Link href={`/incidents/${incident.id}`}>
          <button className="flex items-center gap-1 text-sm text-accent hover:text-blue-400 font-medium transition-colors">
            View Details <ArrowRight size={16} />
          </button>
        </Link>
      </div>
    </motion.div>
  );
}
