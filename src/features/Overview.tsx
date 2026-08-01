import React from 'react';
import { Workspace, ActionDefinition, Job } from '../types';
import { LaneBand } from '../design-system/LaneBand';
import { StatusBadge, CapabilityBadge } from '../design-system/StatusBadge';
import {
  Play,
  CheckCircle2,
  FileCode,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  Activity,
  Layers,
} from 'lucide-react';

interface OverviewProps {
  workspace: Workspace | null;
  actions: ActionDefinition[];
  jobs: Job[];
  onNavigate: (route: string) => void;
  onRunAction: (actionId: string, options?: Record<string, unknown>) => void;
  onSelectJob: (jobId: string) => void;
}

export const Overview: React.FC<OverviewProps> = ({
  workspace,
  actions,
  jobs,
  onNavigate,
  onRunAction,
  onSelectJob,
}) => {
  const getActionsForPack = (packName: string) => actions.filter((a) => a.packName.includes(packName));

  const activeJob = jobs.find((j) => j.status === 'running');
  const recentJobs = jobs.slice(0, 5);

  return (
    <div className="space-y-6">
      {/* High Density Metric Header Bar */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-neutral-300 dark:border-[#30363D] bg-neutral-100 dark:bg-[#0D1117] rounded-lg overflow-hidden">
        <div className="border-r border-b lg:border-b-0 border-neutral-300 dark:border-[#30363D] p-3.5 flex flex-col justify-between">
          <div className="text-[10px] font-mono font-bold text-neutral-500 dark:text-gray-400 uppercase tracking-widest flex items-center justify-between">
            <span>ACTIVE THREADS</span>
            <span className="w-2 h-2 rounded-full bg-blue-500" />
          </div>
          <div className="mt-2 text-2xl font-mono font-bold text-neutral-900 dark:text-white">
            12 <span className="text-xs font-normal text-neutral-500 dark:text-gray-400">/ 16</span>
          </div>
          <div className="mt-1 flex items-center gap-1 text-[10px] font-mono text-emerald-600 dark:text-emerald-400">
            <span>↑ 4 RUNNING SLICES</span>
          </div>
        </div>

        <div className="border-b lg:border-b-0 border-neutral-300 dark:border-[#30363D] lg:border-r p-3.5 flex flex-col justify-between">
          <div className="text-[10px] font-mono font-bold text-neutral-500 dark:text-gray-400 uppercase tracking-widest flex items-center justify-between">
            <span>MEMORY OFFSET</span>
            <span className="w-2 h-2 rounded-full bg-purple-500" />
          </div>
          <div className="mt-2 text-2xl font-mono font-bold text-neutral-900 dark:text-white">
            0x4F2
          </div>
          <div className="mt-1 flex items-center gap-1 text-[10px] font-mono text-neutral-500 dark:text-gray-400">
            <span>BUFFER STABLE (512MB)</span>
          </div>
        </div>

        <div className="border-r border-neutral-300 dark:border-[#30363D] p-3.5 flex flex-col justify-between">
          <div className="text-[10px] font-mono font-bold text-neutral-500 dark:text-gray-400 uppercase tracking-widest flex items-center justify-between">
            <span>IO LATENCY</span>
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-mono font-bold text-neutral-900 dark:text-white">
            0.82ms
          </div>
          <div className="mt-1 flex items-center gap-1 text-[10px] font-mono text-emerald-600 dark:text-emerald-400">
            <span>OPTIMAL LOCAL DISK</span>
          </div>
        </div>

        <div className="p-3.5 flex flex-col justify-between">
          <div className="text-[10px] font-mono font-bold text-neutral-500 dark:text-gray-400 uppercase tracking-widest flex items-center justify-between">
            <span>ERRORS / MIN</span>
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-mono font-bold text-neutral-900 dark:text-white">
            0 <span className="text-xs font-normal text-neutral-500 dark:text-gray-400">FAILURES</span>
          </div>
          <div className="mt-1 flex items-center gap-1 text-[10px] font-mono text-neutral-500 dark:text-gray-400">
            <span>LAST RUN: CLEAN GATE</span>
          </div>
        </div>
      </div>

      {/* Editorial Header & Repository Orientation */}
      <div className="bg-neutral-900 text-white rounded-lg p-5 border border-neutral-800 dark:border-[#30363D] shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1.5 max-w-2xl">
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-purple-500/20 text-purple-300 border border-purple-500/30">
                EVIDENCE CONTROL CENTER
              </span>
              <span className="text-xs text-neutral-400 font-mono">
                {workspace?.repositoryName || 'northstar-payments'}
              </span>
            </div>
            <h1 className="text-xl font-bold tracking-tight text-white font-mono">
              Local Repository Review Control Center
            </h1>
            <p className="text-neutral-300 text-xs leading-relaxed font-sans">
              Consolidated local review workspace with 9 specialized analysis packs, structured findings, live execution logs, interactive change visuals, and GitHub review composition.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-2 shrink-0">
            <button
              onClick={() => onRunAction('workspace.inspect')}
              className="px-3 py-2 rounded bg-white text-neutral-950 font-mono font-bold text-xs hover:bg-neutral-100 transition-colors flex items-center justify-center gap-1.5 shadow-xs"
            >
              <FileCode className="w-3.5 h-3.5 text-purple-600" />
              <span>Inspect Workspace</span>
            </button>
            <button
              onClick={() => onRunAction('workspace.git_status')}
              className="px-3 py-2 rounded bg-[#21262D] text-white border border-[#30363D] font-mono font-bold text-xs hover:bg-[#30363D] transition-colors flex items-center justify-center gap-1.5"
            >
              <Play className="w-3.5 h-3.5 text-emerald-400" />
              <span>Run Git Status</span>
            </button>
          </div>
        </div>

        {/* Onboarding Checklist */}
        <div className="mt-4 pt-4 border-t border-neutral-800 grid grid-cols-1 md:grid-cols-3 gap-3 text-xs font-mono">
          <div className="flex items-center gap-2 text-neutral-300">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            <span>1. Execute inspect or git_status slice</span>
          </div>
          <div className="flex items-center gap-2 text-neutral-300">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            <span>2. Launch PR workspace & inspect visual lenses</span>
          </div>
          <div className="flex items-center gap-2 text-neutral-300">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            <span>3. Compose review & download report</span>
          </div>
        </div>
      </div>

      {/* Active Running Banner if any */}
      {activeJob && (
        <div className="p-4 rounded-lg bg-blue-50 dark:bg-blue-950/60 border border-blue-200 dark:border-blue-800 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="w-3 h-3 rounded-full bg-blue-600 animate-ping" />
            <div>
              <div className="font-semibold text-xs text-blue-900 dark:text-blue-200">
                Action Executing: {activeJob.actionId}
              </div>
              <div className="text-[11px] text-blue-700 dark:text-blue-300">
                Phase: {activeJob.phase} ({activeJob.progress}%)
              </div>
            </div>
          </div>
          <button
            onClick={() => onSelectJob(activeJob.id)}
            className="px-3 py-1.5 rounded bg-blue-600 text-white font-medium text-xs hover:bg-blue-700"
          >
            View Live Stream
          </button>
        </div>
      )}

      {/* The 5-Lane Review Runway */}
      <div className="space-y-6">
        <div className="flex items-center justify-between border-b border-neutral-200 dark:border-neutral-800 pb-3">
          <div>
            <h2 className="text-xl font-bold text-neutral-900 dark:text-neutral-100">
              The 5-Lane Review Runway
            </h2>
            <p className="text-xs text-neutral-500">
              Structured editorial index for all 9 review packs. Click any pack to open its workspace.
            </p>
          </div>
          <span className="font-mono text-xs px-2.5 py-1 rounded bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400 font-medium">
            9 Consolidated Packs
          </span>
        </div>

        {/* Lane 1: Change Intelligence */}
        <LaneBand
          laneNumber={1}
          laneName="Change Intelligence"
          laneKey="change_intelligence"
          question="What changed in this revision, what is the risk, and how do files connect?"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div
              onClick={() => onNavigate('/packs/pr')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-purple-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 1: PR Review, Visuals & Collaboration
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Unified & side-by-side diffs, heatmap, dependency graph, related-code graph, coverage overlay, complexity treemap, timeline, and GitHub review composer.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-purple-600 dark:text-purple-400">
                <span>13 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>

            <div
              onClick={() => onNavigate('/packs/complexity')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-purple-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 4: Complexity & Safe Refactoring
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Identify cognitive complexity hotspots, ranked functions treemap, safe refactor guidelines, and guardrail test proposals.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-purple-600 dark:text-purple-400">
                <span>5 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>
          </div>
        </LaneBand>

        {/* Lane 2: Quality Evidence */}
        <LaneBand
          laneNumber={2}
          laneName="Quality Evidence"
          laneKey="quality_evidence"
          question="Did changed code break unit tests, drop coverage, or fail static lint rules?"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div
              onClick={() => onNavigate('/packs/tests')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-blue-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 2: Test Impact, Coverage & Repair
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Selective test execution by dependency path, diff coverage overlay, test proposal generator, and test failure lab.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-blue-600 dark:text-blue-400">
                <span>6 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>

            <div
              onClick={() => onNavigate('/packs/lint')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-blue-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 3: Lint Quality & Change Gate
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Static linting, comparison against base branch, rule distribution ledger, and configurable quality threshold gates.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-blue-600 dark:text-blue-400">
                <span>5 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>
          </div>
        </LaneBand>

        {/* Lane 3: Maintainability */}
        <LaneBand
          laneNumber={3}
          laneName="Maintainability"
          laneKey="maintainability"
          question="Are there dead exports, vulnerable dependencies, or missing documentation?"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div
              onClick={() => onNavigate('/packs/dependencies')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-pink-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 5: Dead Code & Dependency Health
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Unused exports scanner, declared vs used package usage audit, CVE vulnerability finder, and upgrade plan synthesizer.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-pink-600 dark:text-pink-400">
                <span>5 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>

            <div
              onClick={() => onNavigate('/packs/types-docs')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-pink-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 7: Type Safety & Documentation
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Type strictness score, explicit `any` escape identification, missing docstring scanner, and type definition proposals.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-pink-600 dark:text-pink-400">
                <span>5 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>
          </div>
        </LaneBand>

        {/* Lane 4: Protection & Operations */}
        <LaneBand
          laneNumber={4}
          laneName="Protection & Operations"
          laneKey="protection_ops"
          question="Are secrets leaked or runtime errors popping up in staging container logs?"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div
              onClick={() => onNavigate('/packs/security')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-orange-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 6: Security & Secret Review
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Redacted secret detection, OWASP Top 10 vulnerability scanner, exploit chain explanations, and pre-commit rule generators.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-orange-600 dark:text-orange-400">
                <span>6 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>

            <div
              onClick={() => onNavigate('/packs/runtime')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-orange-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 8: Runtime Failure Intelligence
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Import container logs, cluster stack traces by error signature, correlate failure spikes with git commits.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-orange-600 dark:text-orange-400">
                <span>5 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>
          </div>
        </LaneBand>

        {/* Lane 5: Readiness */}
        <LaneBand
          laneNumber={5}
          laneName="Readiness"
          laneKey="readiness"
          question="Is the code verifiably ready for production release deployment?"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div
              onClick={() => onNavigate('/packs/verification')}
              className="p-3.5 rounded-lg bg-white dark:bg-[#161B22] border border-neutral-300 dark:border-[#30363D] hover:border-emerald-500 cursor-pointer transition-all space-y-2.5"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-xs text-neutral-900 dark:text-gray-100">
                  Pack 9: Verification & Release Readiness
                </span>
                <CapabilityBadge status="ready" />
              </div>
              <p className="text-xs text-neutral-600 dark:text-gray-400 line-clamp-2 leading-relaxed">
                Discover approved checks, execute pipeline receipt generation, evaluate release gates, and output final Decision.
              </p>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200 dark:border-[#30363D] text-[11px] font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                <span>6 Actions Available</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </div>

            {/* Quick real slice card */}
            <div className="p-3.5 rounded-lg bg-neutral-900 text-white dark:bg-[#161B22] border border-neutral-800 dark:border-[#30363D] space-y-3 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <span className="font-mono font-bold text-xs text-white">Real Control Slice</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-500 text-neutral-950 font-bold">
                    LIVE EXECUTION
                  </span>
                </div>
                <p className="text-xs text-neutral-300 dark:text-gray-400 leading-relaxed font-sans">
                  Run safe loopback operations to inspect local working tree, git status, and manifests.
                </p>
              </div>

              <div className="flex items-center gap-2 pt-2 border-t border-neutral-800 dark:border-[#30363D]">
                <button
                  onClick={() => onRunAction('workspace.git_status')}
                  className="px-2.5 py-1.5 rounded bg-emerald-500 text-neutral-950 font-mono font-bold text-xs hover:bg-emerald-400"
                >
                  Run Git Status
                </button>
                <button
                  onClick={() => onRunAction('workspace.inspect')}
                  className="px-2.5 py-1.5 rounded bg-neutral-800 text-white dark:bg-[#21262D] font-mono font-semibold text-xs hover:bg-neutral-700 dark:hover:bg-[#30363D] border border-neutral-700 dark:border-[#30363D]"
                >
                  Inspect Directory
                </button>
              </div>
            </div>
          </div>
        </LaneBand>
      </div>

      {/* Recent Evidence & Job Executions */}
      <div className="border border-neutral-300 dark:border-[#30363D] rounded-lg p-4 bg-white dark:bg-[#161B22] space-y-3">
        <h3 className="text-sm font-mono font-bold text-neutral-900 dark:text-neutral-100 uppercase tracking-wider">
          Recent Execution Evidence
        </h3>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-neutral-300 dark:border-[#30363D] text-neutral-500 dark:text-gray-400 text-[10px] tracking-wider uppercase">
                <th className="pb-2 px-2">ACTION ID</th>
                <th className="pb-2 px-2">STATUS</th>
                <th className="pb-2 px-2">QUEUED AT</th>
                <th className="pb-2 px-2">MODE</th>
                <th className="pb-2 px-2 text-right">ACTION</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-200 dark:divide-[#30363D]">
              {recentJobs.map((job) => (
                <tr key={job.id} className="hover:bg-neutral-50 dark:hover:bg-[#21262D]/60 transition-colors">
                  <td className="py-2.5 px-2 font-mono font-bold text-neutral-900 dark:text-neutral-100 text-xs">
                    {job.actionId}
                  </td>
                  <td className="py-2.5 px-2">
                    <StatusBadge status={job.status} size="sm" />
                  </td>
                  <td className="py-2.5 px-2 text-neutral-600 dark:text-gray-400 text-xs">
                    {new Date(job.queuedAt).toLocaleTimeString()}
                  </td>
                  <td className="py-2.5 px-2 font-mono text-xs">
                    {job.demo ? (
                      <span className="text-purple-600 dark:text-purple-400 font-bold">Demo</span>
                    ) : (
                      <span className="text-emerald-600 dark:text-emerald-400 font-bold">Live</span>
                    )}
                  </td>
                  <td className="py-2.5 px-2 text-right">
                    <button
                      onClick={() => onSelectJob(job.id)}
                      className="px-2 py-1 rounded border border-neutral-300 dark:border-[#30363D] hover:bg-neutral-100 dark:hover:bg-[#21262D] text-xs font-mono font-semibold"
                    >
                      View Detail
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
