'use client';

import React from 'react';
import { motion } from 'framer-motion';

interface BlastRadiusProps {
  data: {
    epicenter: string;
    downstream: string[];
    ml_models: { id: string; name: string; riskScore: number; impact: string }[];
  } | null;
}

export default function BlastRadius({ data }: BlastRadiusProps) {
  if (!data) return <div className="h-64 flex items-center justify-center text-gray-500">Loading visualization...</div>;

  return (
    <div className="relative w-full h-[400px] bg-[#050508] rounded-xl border border-border overflow-hidden flex items-center justify-center">
      {/* Background Grid */}
      <div className="absolute inset-0 opacity-[0.03]" style={{ backgroundImage: 'radial-gradient(#fff 1px, transparent 1px)', backgroundSize: '24px 24px' }}></div>
      
      <svg width="100%" height="100%" className="absolute inset-0 pointer-events-none">
        <defs>
          <linearGradient id="line-grad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#ef4444" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#3b82f6" stopOpacity="0.4" />
          </linearGradient>
          <linearGradient id="line-grad-amber" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#ef4444" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#f59e0b" stopOpacity="0.4" />
          </linearGradient>
        </defs>

        {/* Lines connecting epicenter to downstream */}
        {data.downstream.map((_, i) => (
          <motion.line
            key={`line-ds-${i}`}
            x1="50%" y1="50%" x2="80%" y2={`${20 + i * 20}%`}
            stroke="url(#line-grad)" strokeWidth="2"
            initial={{ pathLength: 0, opacity: 0 }}
            animate={{ pathLength: 1, opacity: 1 }}
            transition={{ duration: 1, delay: i * 0.2 }}
          />
        ))}

        {/* Lines to ML models */}
        {data.ml_models.map((_, i) => (
          <motion.line
            key={`line-ml-${i}`}
            x1="50%" y1="50%" x2="20%" y2={`${30 + i * 40}%`}
            stroke="url(#line-grad-amber)" strokeWidth="2" strokeDasharray="4 4"
            initial={{ pathLength: 0, opacity: 0 }}
            animate={{ pathLength: 1, opacity: 1 }}
            transition={{ duration: 1, delay: 0.5 + i * 0.2 }}
          />
        ))}
      </svg>

      {/* Epicenter Node */}
      <motion.div 
        className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-10 flex flex-col items-center"
        initial={{ scale: 0 }} animate={{ scale: 1 }}
      >
        <div className="relative">
          <div className="w-16 h-16 bg-danger/20 rounded-full animate-ping absolute inset-0"></div>
          <div className="w-16 h-16 bg-danger rounded-full flex items-center justify-center border-4 border-[#050508] shadow-[0_0_30px_rgba(239,68,68,0.5)] z-10 relative">
            <span className="text-white font-bold text-xs text-center leading-tight px-1">BROKEN</span>
          </div>
        </div>
        <div className="mt-2 bg-black/80 border border-danger/50 px-3 py-1 rounded text-xs font-mono text-gray-200 backdrop-blur-sm whitespace-nowrap">
          {data.epicenter}
        </div>
      </motion.div>

      {/* Downstream Nodes */}
      {data.downstream.map((node, i) => (
        <motion.div 
          key={node}
          className="absolute right-[20%] z-10 flex flex-col items-center group cursor-help"
          style={{ top: `${20 + i * 20}%`, transform: 'translate(50%, -50%)' }}
          initial={{ scale: 0, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ delay: 0.5 + i * 0.2 }}
        >
          <div className="w-10 h-10 bg-accent/20 border-2 border-accent rounded-full shadow-[0_0_15px_rgba(59,130,246,0.3)] transition-transform group-hover:scale-110"></div>
          <div className="mt-2 bg-black/60 px-2 py-1 rounded text-[10px] font-mono text-gray-300 backdrop-blur-sm whitespace-nowrap">
            {node}
          </div>
        </motion.div>
      ))}

      {/* ML Model Nodes */}
      {data.ml_models.map((model, i) => (
        <motion.div 
          key={model.id}
          className="absolute left-[20%] z-10 flex flex-col items-center group cursor-help"
          style={{ top: `${30 + i * 40}%`, transform: 'translate(-50%, -50%)' }}
          initial={{ scale: 0, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ delay: 1 + i * 0.2 }}
        >
          <div className="relative">
            <div className="w-12 h-12 bg-warning/20 border-2 border-warning rounded-lg rotate-45 shadow-[0_0_20px_rgba(245,158,11,0.3)] transition-transform group-hover:scale-110"></div>
            <div className="absolute inset-0 flex items-center justify-center font-bold text-warning text-xs z-10">
              {model.riskScore}
            </div>
          </div>
          <div className="mt-4 bg-warning/10 border border-warning/30 px-3 py-1.5 rounded text-xs text-warning backdrop-blur-sm whitespace-nowrap flex flex-col items-center">
            <span className="font-bold">{model.name}</span>
            <span className="text-[10px] opacity-80">{model.impact}</span>
          </div>
        </motion.div>
      ))}
    </div>
  );
}
