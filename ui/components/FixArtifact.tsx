'use client';

import React, { useState } from 'react';
import { Highlight, themes } from 'prism-react-renderer';
import { AnimatePresence, motion } from 'framer-motion';
import { Check, CheckCircle2, Copy, ExternalLink, FileCode2, GitMerge, Loader2, ShieldCheck } from 'lucide-react';
import { FixArtifact as FixArtifactType } from '../lib/mock-data';
import { approveFix } from '../lib/api';

export default function FixArtifact({ artifacts, incidentId }: { artifacts: FixArtifactType[]; incidentId: string }) {
  const [activeTab, setActiveTab] = useState(0);
  const [copied, setCopied] = useState(false);
  const [approving, setApproving] = useState(false);
  const [approved, setApproved] = useState(false);

  if (!artifacts.length) {
    return (
      <div className="panel flex h-full min-h-80 items-center justify-center p-8 text-center text-sm text-slate-600">
        Fix artifacts appear here after schema and lineage analysis.
      </div>
    );
  }

  const activeArtifact = artifacts[Math.min(activeTab, artifacts.length - 1)];
  const prUrl = activeArtifact.prUrl ?? artifacts.find((artifact) => artifact.prUrl)?.prUrl;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(activeArtifact.content);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1_600);
  };

  const handleApprove = async () => {
    setApproving(true);
    const success = await approveFix(incidentId);
    setApproving(false);
    if (success) setApproved(true);
  };

  return (
    <div className="panel flex h-full min-h-[600px] flex-col overflow-hidden">
      <div className="border-b border-white/[0.07] bg-black/20 px-3 pt-3">
        <div className="mb-3 flex items-center justify-between gap-3 px-1">
          <div>
            <div className="text-[9px] font-bold uppercase tracking-[0.18em] text-emerald-300">Merge-ready output</div>
            <h3 className="mt-1 text-sm font-semibold text-slate-100">Schema-grounded fix</h3>
          </div>
          <div className="flex items-center gap-1.5 rounded-full border border-emerald-300/15 bg-emerald-300/[0.07] px-2.5 py-1 text-[9px] font-semibold text-emerald-200">
            <ShieldCheck size={12} /> HUMAN GATE ON
          </div>
        </div>
        <div className="flex gap-1 overflow-x-auto" role="tablist" aria-label="Generated fix artifacts">
          {artifacts.map((artifact, index) => (
            <button
              key={artifact.id}
              type="button"
              role="tab"
              aria-selected={activeTab === index}
              onClick={() => setActiveTab(index)}
              className={`flex shrink-0 items-center gap-1.5 rounded-t-lg border-x border-t px-3 py-2 text-[10px] font-medium transition ${
                activeTab === index
                  ? 'border-white/[0.08] bg-[#0b0f16] text-cyan-200'
                  : 'border-transparent text-slate-600 hover:text-slate-300'
              }`}
            >
              {artifact.type === 'pr_description' ? <GitMerge size={13} /> : <FileCode2 size={13} />}
              {artifact.title}
            </button>
          ))}
        </div>
      </div>

      <div className="relative min-h-0 flex-1 overflow-auto bg-[#090d13]">
        <button
          type="button"
          onClick={handleCopy}
          className="absolute right-3 top-3 z-10 rounded-lg border border-white/[0.08] bg-[#111722] p-2 text-slate-400 transition hover:text-white"
          title="Copy artifact"
          aria-label="Copy artifact"
        >
          {copied ? <Check size={14} className="text-emerald-300" /> : <Copy size={14} />}
        </button>

        <Highlight theme={themes.vsDark} code={activeArtifact.content} language={activeArtifact.language}>
          {({ className, style, tokens, getLineProps, getTokenProps }) => (
            <pre
              className={`${className} min-w-full p-4 pr-12 text-[11px] leading-5 sm:text-xs`}
              style={{ ...style, backgroundColor: 'transparent', margin: 0 }}
            >
              {tokens.map((line, lineIndex) => (
                <div key={lineIndex} {...getLineProps({ line })}>
                  <span className="mr-4 inline-block w-5 select-none text-right text-slate-700">{lineIndex + 1}</span>
                  {line.map((token, tokenIndex) => (
                    <span key={tokenIndex} {...getTokenProps({ token })} />
                  ))}
                </div>
              ))}
            </pre>
          )}
        </Highlight>
      </div>

      <div className="border-t border-white/[0.07] bg-black/25 p-3.5">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          {prUrl ? (
            <a href={prUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-xs text-slate-500 transition hover:text-slate-200">
              <ExternalLink size={13} /> Open repository evidence
            </a>
          ) : <span />}

          <AnimatePresence mode="wait">
            {!approved ? (
              <motion.button
                key="approve"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                type="button"
                onClick={handleApprove}
                disabled={approving}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-cyan-300 px-4 py-2.5 text-xs font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-wait disabled:opacity-70"
              >
                {approving ? <><Loader2 size={14} className="animate-spin" /> Applying checkpoint</> : <><GitMerge size={14} /> Approve fix + DataHub write-back</>}
              </motion.button>
            ) : (
              <motion.div
                key="success"
                initial={{ scale: 0.94, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                className="inline-flex items-center justify-center gap-2 rounded-xl border border-emerald-300/20 bg-emerald-300/[0.08] px-4 py-2.5 text-xs font-semibold text-emerald-200"
              >
                <CheckCircle2 size={14} /> Fix approved · memory written
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}
