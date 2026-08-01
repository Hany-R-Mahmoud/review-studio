import React, { useState } from 'react';
import { ActionDefinition, Job, Finding } from '../types';
import { LaneBand } from '../design-system/LaneBand';
import { CapabilityBadge, StatusBadge } from '../design-system/StatusBadge';
import { EvidenceRibbon, EvidenceRibbonStep } from '../design-system/EvidenceRibbon';
import { Play, FileText, CheckCircle2, AlertTriangle, ShieldCheck } from 'lucide-react';

interface PackViewProps {
  packName: string;
  laneNumber: number;
  laneName: string;
  laneKey: 'change_intelligence' | 'quality_evidence' | 'maintainability' | 'protection_ops' | 'readiness';
  question: string;
  actions: ActionDefinition[];
  jobs: Job[];
  findings: Finding[];
  onRunAction: (actionId: string, options?: Record<string, unknown>) => void;
  onSelectJob: (jobId: string) => void;
}

export const PackView: React.FC<PackViewProps> = ({
  packName,
  laneNumber,
  laneName,
  laneKey,
  question,
  actions,
  jobs,
  findings,
  onRunAction,
  onSelectJob,
}) => {
  const [selectedAction, setSelectedAction] = useState<ActionDefinition | null>(actions[0] || null);

  const packJobs = jobs.filter((j) => actions.some((a) => a.id === j.actionId));

  const ribbonSteps: EvidenceRibbonStep[] = [
    { label: 'Source', detail: `${packName} Module`, type: 'source' },
    { label: 'Observation', detail: `${actions.length} Action Handlers`, type: 'observation' },
    { label: 'Findings', detail: `${findings.length} Discovered Items`, type: 'finding' },
    { label: 'Verification', detail: 'Rules Engine Validated', type: 'verification' },
    { label: 'Artifact', detail: 'Exportable JSON/MD', type: 'decision' },
  ];

  return (
    <div className="space-y-8">
      {/* Lane Band Header */}
      <LaneBand
        laneNumber={laneNumber}
        laneName={laneName}
        laneKey={laneKey}
        question={question}
      />

      {/* Signature Evidence Ribbon */}
      <div className="bg-white dark:bg-neutral-900 p-4 rounded-lg border border-neutral-200 dark:border-neutral-800">
        <div className="text-xs font-semibold text-neutral-500 uppercase tracking-wider mb-2">
          Evidence Ribbon Traceability
        </div>
        <EvidenceRibbon steps={ribbonSteps} />
      </div>

      {/* Action Ledger & Run Sheet */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Actions Ledger */}
        <div className="lg:col-span-1 space-y-3">
          <h3 className="font-semibold text-sm text-neutral-900 dark:text-neutral-100 flex items-center justify-between">
            <span>Pack Action Ledger</span>
            <span className="font-mono text-xs text-neutral-500">{actions.length} actions</span>
          </h3>

          <div className="space-y-2">
            {actions.map((act) => {
              const isSelected = selectedAction?.id === act.id;
              return (
                <div
                  key={act.id}
                  onClick={() => setSelectedAction(act)}
                  className={`p-3 rounded-lg border cursor-pointer transition-all ${
                    isSelected
                      ? 'border-neutral-950 dark:border-white bg-neutral-900 text-white dark:bg-white dark:text-neutral-950 shadow-sm'
                      : 'border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-900 hover:border-neutral-400'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-xs truncate">{act.title}</span>
                    <CapabilityBadge status={act.handlerStatus} />
                  </div>
                  <div
                    className={`text-[11px] line-clamp-2 ${
                      isSelected ? 'opacity-90' : 'text-neutral-500 dark:text-neutral-400'
                    }`}
                  >
                    {act.purpose}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Action Detail & Run Sheet */}
        <div className="lg:col-span-2 space-y-6">
          {selectedAction ? (
            <div className="p-6 rounded-lg border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-900 space-y-6">
              <div className="flex items-start justify-between border-b border-neutral-200 dark:border-neutral-800 pb-4">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-mono text-xs text-purple-600 dark:text-purple-400 font-bold">
                      {selectedAction.id}
                    </span>
                    <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400 uppercase">
                      {selectedAction.readWriteClass}
                    </span>
                  </div>
                  <h2 className="text-xl font-bold text-neutral-900 dark:text-neutral-100">
                    {selectedAction.title}
                  </h2>
                </div>

                <button
                  onClick={() => onRunAction(selectedAction.id)}
                  className="px-5 py-2.5 rounded-md bg-neutral-950 text-white dark:bg-white dark:text-neutral-950 font-bold text-xs hover:bg-neutral-800 transition-colors flex items-center gap-2 shadow-sm"
                >
                  <Play className="w-4 h-4 fill-current" />
                  <span>Execute Action</span>
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div>
                  <span className="font-semibold text-neutral-500 uppercase tracking-wider block mb-1">
                    Purpose & Scope
                  </span>
                  <p className="text-neutral-800 dark:text-neutral-200 leading-relaxed">
                    {selectedAction.purpose}
                  </p>
                  <p className="text-neutral-500 mt-1 font-mono text-[11px]">
                    Scope: {selectedAction.scope}
                  </p>
                </div>

                <div>
                  <span className="font-semibold text-neutral-500 uppercase tracking-wider block mb-1">
                    Prerequisites & Outputs
                  </span>
                  <ul className="list-disc list-inside text-neutral-700 dark:text-neutral-300 space-y-1">
                    {selectedAction.prerequisites.map((p, i) => (
                      <li key={i}>Prereq: {p}</li>
                    ))}
                    {selectedAction.expectedOutputs.map((o, i) => (
                      <li key={i}>Output: {o}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Action Default Options JSON */}
              <div className="space-y-2">
                <span className="font-semibold text-xs text-neutral-500 uppercase tracking-wider">
                  Validated Action Options
                </span>
                <pre className="p-3 rounded bg-neutral-950 text-neutral-200 font-mono text-xs overflow-x-auto border border-neutral-800">
                  {JSON.stringify(selectedAction.defaultOptions, null, 2)}
                </pre>
              </div>
            </div>
          ) : (
            <div className="p-8 text-center text-neutral-400 border border-dashed rounded-lg">
              Select an action from the ledger to view details and execute.
            </div>
          )}

          {/* Structured Findings Stage for this pack */}
          <div className="p-6 rounded-lg border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-900 space-y-4">
            <h3 className="font-semibold text-sm text-neutral-900 dark:text-neutral-100 flex items-center justify-between">
              <span>Discovered Evidence Ledger</span>
              <span className="font-mono text-xs text-neutral-500">{findings.length} findings</span>
            </h3>

            {findings.length === 0 ? (
              <p className="text-xs text-neutral-400 italic">No findings recorded yet. Run an action above.</p>
            ) : (
              <div className="space-y-3">
                {findings.map((f) => (
                  <div
                    key={f.id}
                    className="p-4 rounded-lg border border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-950 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase ${
                            f.severity === 'high' || f.severity === 'critical'
                              ? 'bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300'
                              : f.severity === 'medium'
                              ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                              : 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300'
                          }`}
                        >
                          {f.severity}
                        </span>
                        <span className="font-bold text-xs text-neutral-900 dark:text-neutral-100">
                          {f.title}
                        </span>
                      </div>
                      <span className="font-mono text-[11px] text-neutral-500">{f.key}</span>
                    </div>

                    <p className="text-xs text-neutral-700 dark:text-neutral-300">{f.explanation}</p>

                    {f.evidence.file && (
                      <div className="font-mono text-[11px] bg-neutral-900 text-neutral-200 p-2 rounded overflow-x-auto">
                        File: {f.evidence.file} {f.evidence.line && `(Line ${f.evidence.line})`}
                        {f.evidence.codeSnippet && (
                          <div className="mt-1 text-emerald-400">{f.evidence.codeSnippet}</div>
                        )}
                      </div>
                    )}

                    <div className="text-[11px] text-neutral-500 pt-1 flex items-center justify-between">
                      <span>Recommendation: {f.recommendation}</span>
                      <span className="font-mono font-semibold text-neutral-700 dark:text-neutral-300">
                        {f.confidence.toUpperCase()} CONFIDENCE
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* History Strip */}
      <div className="p-6 rounded-lg border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-900 space-y-4">
        <h3 className="font-semibold text-sm text-neutral-900 dark:text-neutral-100">
          Pack Execution History
        </h3>

        {packJobs.length === 0 ? (
          <p className="text-xs text-neutral-400 italic">No previous executions recorded for this pack.</p>
        ) : (
          <div className="divide-y divide-neutral-100 dark:divide-neutral-800">
            {packJobs.map((j) => (
              <div
                key={j.id}
                onClick={() => onSelectJob(j.id)}
                className="py-3 flex items-center justify-between hover:bg-neutral-50 dark:hover:bg-neutral-800/50 px-2 rounded cursor-pointer"
              >
                <div className="flex items-center gap-3">
                  <StatusBadge status={j.status} size="sm" />
                  <div>
                    <span className="font-mono font-bold text-xs text-neutral-900 dark:text-neutral-100 block">
                      {j.actionId}
                    </span>
                    <span className="text-[11px] text-neutral-500 font-mono">
                      ID: {j.id} • {new Date(j.queuedAt).toLocaleTimeString()}
                    </span>
                  </div>
                </div>

                <button className="text-xs font-medium text-blue-600 dark:text-blue-400 hover:underline">
                  View Detail & Logs →
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
