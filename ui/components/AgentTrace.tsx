'use client';

import React, { useState, useEffect } from 'react';
import { AgentStep } from '../lib/mock-data';
import { motion } from 'framer-motion';
import { Database, GitCommit, Search, Sparkles, Activity, CheckCircle, Loader2 } from 'lucide-react';

const agentConfig = {
  'Lineage Detective': { icon: Search, color: 'text-blue-400', bg: 'bg-blue-400/10' },
  'Schema Inspector': { icon: Database, color: 'text-purple-400', bg: 'bg-purple-400/10' },
  'ML Impact Assessor': { icon: Activity, color: 'text-amber-400', bg: 'bg-amber-400/10' },
  'Fix Synthesizer': { icon: Sparkles, color: 'text-green-400', bg: 'bg-green-400/10' },
  'Knowledge Crystallizer': { icon: GitCommit, color: 'text-teal-400', bg: 'bg-teal-400/10' }
};

export default function AgentTrace({ steps }: { steps: AgentStep[] }) {
  const [visibleSteps, setVisibleSteps] = useState<AgentStep[]>([]);
  
  // Simulate streaming by showing steps one by one
  useEffect(() => {
    let index = 0;
    const interval = setInterval(() => {
      if (index < steps.length) {
        setVisibleSteps(prev => [...prev, steps[index]]);
        index++;
      } else {
        clearInterval(interval);
      }
    }, 800);
    return () => clearInterval(interval);
  }, [steps]);

  return (
    <div className="space-y-4">
      {visibleSteps.map((step, idx) => {
        const config = agentConfig[step.agentType] || agentConfig['Lineage Detective'];
        const Icon = config.icon;
        
        return (
          <motion.div 
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            key={step.id}
            className="flex gap-4 relative"
          >
            {/* Timeline line */}
            {idx < steps.length - 1 && (
              <div className="absolute left-6 top-10 bottom-[-20px] w-0.5 bg-border z-0"></div>
            )}
            
            <div className={`relative z-10 w-12 h-12 rounded-xl flex items-center justify-center shrink-0 border border-border/50 ${config.bg}`}>
              <Icon className={config.color} size={24} />
            </div>
            
            <div className="glass-card flex-1 p-4">
              <div className="flex justify-between items-start mb-2">
                <div>
                  <div className={`text-xs font-semibold uppercase tracking-wider ${config.color}`}>
                    {step.agentType}
                  </div>
                  <h4 className="font-medium text-gray-100">{step.action}</h4>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-500">{step.durationMs}ms</span>
                  {step.status === 'COMPLETED' ? (
                    <CheckCircle size={16} className="text-success" />
                  ) : step.status === 'RUNNING' ? (
                    <Loader2 size={16} className="text-accent animate-spin" />
                  ) : null}
                </div>
              </div>
              
              <div className="text-sm text-gray-300 bg-black/30 p-3 rounded-lg font-mono leading-relaxed border border-white/5">
                {step.reasoning}
              </div>
            </div>
          </motion.div>
        );
      })}
      
      {visibleSteps.length < steps.length && (
        <div className="flex justify-center p-4">
          <Loader2 size={24} className="text-gray-500 animate-spin" />
        </div>
      )}
    </div>
  );
}
