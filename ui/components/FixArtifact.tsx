'use client';

import React, { useState } from 'react';
import { FixArtifact as FixArtifactType } from '../lib/mock-data';
import { Highlight, themes } from 'prism-react-renderer';
import { Check, Copy, ExternalLink, GitMerge, FileCode2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { approveFix } from '../lib/api';

export default function FixArtifact({ artifacts, incidentId }: { artifacts: FixArtifactType[], incidentId: string }) {
  const [activeTab, setActiveTab] = useState(0);
  const [copied, setCopied] = useState(false);
  const [approving, setApproving] = useState(false);
  const [approved, setApproved] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(artifacts[activeTab].content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleApprove = async () => {
    setApproving(true);
    const success = await approveFix(incidentId);
    setApproving(false);
    if (success) setApproved(true);
  };

  if (!artifacts.length) return null;

  const activeArtifact = artifacts[activeTab];

  return (
    <div className="glass-card overflow-hidden flex flex-col h-full border-border">
      {/* Header Tabs */}
      <div className="flex items-center border-b border-border bg-black/40 px-2 pt-2">
        {artifacts.map((art, idx) => (
          <button
            key={art.id}
            onClick={() => setActiveTab(idx)}
            className={`px-4 py-2 text-sm font-medium flex items-center gap-2 rounded-t-lg transition-colors ${
              activeTab === idx 
                ? 'bg-card text-accent border-t border-x border-border shadow-[0_4px_0_0_#12121a]' 
                : 'text-gray-400 hover:text-gray-200 hover:bg-white/5 border-transparent'
            }`}
          >
            {art.type === 'pr_description' ? <GitMerge size={16} /> : <FileCode2 size={16} />}
            {art.title}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 relative bg-[#0d1117] overflow-auto">
        <div className="absolute top-2 right-2 flex gap-2">
          <button 
            onClick={handleCopy}
            className="p-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-md transition-colors"
            title="Copy to clipboard"
          >
            {copied ? <Check size={16} className="text-success" /> : <Copy size={16} />}
          </button>
        </div>

        <Highlight
          theme={themes.vsDark}
          code={activeArtifact.content}
          language={activeArtifact.language}
        >
          {({ className, style, tokens, getLineProps, getTokenProps }) => (
            <pre className={`${className} p-4 text-sm font-mono leading-relaxed overflow-x-auto`} style={{ ...style, backgroundColor: 'transparent' }}>
              {tokens.map((line, i) => {
                const lineProps = getLineProps({ line, key: i });
                // Simple diff highlighting
                if (line[0]?.content?.startsWith('+')) {
                  lineProps.className = `${lineProps.className} bg-green-900/30 w-full block border-l-2 border-green-500`;
                } else if (line[0]?.content?.startsWith('-')) {
                  lineProps.className = `${lineProps.className} bg-red-900/30 w-full block border-l-2 border-red-500`;
                }
                
                return (
                  <div key={i} {...lineProps}>
                    <span className="inline-block w-8 text-gray-600 select-none text-right pr-4">{i + 1}</span>
                    {line.map((token, key) => (
                      <span key={key} {...getTokenProps({ token, key })} />
                    ))}
                  </div>
                );
              })}
            </pre>
          )}
        </Highlight>
      </div>

      {/* Action Bar */}
      <div className="p-4 border-t border-border bg-black/40 flex justify-between items-center">
        <button className="text-sm text-gray-400 hover:text-gray-200 flex items-center gap-1">
          <ExternalLink size={14} /> Open in GitHub
        </button>
        
        <AnimatePresence mode="wait">
          {!approved ? (
            <motion.button
              key="approve"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={handleApprove}
              disabled={approving}
              className="bg-accent hover:bg-blue-600 text-white px-6 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 shadow-lg shadow-accent/20"
            >
              {approving ? (
                <>Processing...</>
              ) : (
                <>
                  <GitMerge size={18} />
                  Approve & Merge Fix
                </>
              )}
            </motion.button>
          ) : (
            <motion.div
              key="success"
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="bg-success/20 text-success border border-success/30 px-6 py-2 rounded-lg font-medium flex items-center gap-2"
            >
              <Check size={18} /> Fix Deployed
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
