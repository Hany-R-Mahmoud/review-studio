import React, { useState } from 'react';
import { ReviewSession, Finding, VisualizationData, CommentDraft, ReviewSubmissionPreview } from '../types';
import { EvidenceRibbon } from '../design-system/EvidenceRibbon';
import { api } from '../api/client';
import {
  GitPullRequest,
  FileText,
  Layers,
  Activity,
  ShieldAlert,
  Clock,
  Send,
  CheckSquare,
  Square,
  MessageSquare,
  AlertTriangle,
  Flame,
  GitMerge,
  Eye,
  CheckCircle2,
  X,
  Code2,
} from 'lucide-react';

interface PRWorkspaceProps {
  session: ReviewSession | null;
  findings: Finding[];
  visualizations: VisualizationData[];
  diffFiles: Array<{
    path: string;
    status: string;
    additions: number;
    deletions: number;
    hunks: Array<{ oldStart: number; oldLines: number; newStart: number; newLines: number; header: string; lines: string[] }>;
  }>;
  onRunAction: (actionId: string, options?: Record<string, unknown>) => void;
  onUpdateSession: (changes: { summaryDraft?: string; checklist?: ReviewSession['checklist'] }) => void;
  onAddComment: (comment: { targetPath: string; line: number; body: string }) => void;
  onUpdateComment: (id: string, changes: { body?: string; selected?: boolean }) => void;
  onDeleteComment: (id: string) => void;
}

export const PRWorkspace: React.FC<PRWorkspaceProps> = ({
  session,
  findings,
  visualizations,
  diffFiles,
  onRunAction,
  onUpdateSession,
  onAddComment,
  onUpdateComment,
  onDeleteComment,
}) => {
  const [selectedFileIndex, setSelectedFileIndex] = useState(0);
  const [activeLens, setActiveLens] = useState<'diff_unified' | 'diff_split' | 'heatmap' | 'dependency' | 'related' | 'coverage' | 'treemap' | 'timeline'>('diff_unified');
  const [activeRightTab, setActiveRightTab] = useState<'findings' | 'summary' | 'checklist' | 'composer'>('summary');
  const [isDiffSplit, setIsDiffSplit] = useState(false);
  const [newCommentText, setNewCommentText] = useState('');

  // GitHub Composer State
  const [reviewEvent, setReviewEvent] = useState<'COMMENT' | 'REQUEST_CHANGES' | 'APPROVE'>('COMMENT');
  const [showConfirmationModal, setShowConfirmationModal] = useState(false);
  const [submissionPreview, setSubmissionPreview] = useState<ReviewSubmissionPreview | null>(null);
  const [submissionError, setSubmissionError] = useState<string | null>(null);
  const [submissionSuccess, setSubmissionSuccess] = useState<string | null>(null);

  if (!session) {
    return (
      <div className="p-8 text-center text-neutral-400">
        Loading PR Review Session...
      </div>
    );
  }

  const currentFile = diffFiles[selectedFileIndex] || diffFiles[0];

  const handleOpenSubmissionConfirmation = async () => {
    try {
      setSubmissionError(null);
      const prev = await api.getSubmissionPreview(session.id, reviewEvent);
      setSubmissionPreview(prev);
      setShowConfirmationModal(true);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setSubmissionError(msg);
    }
  };

  const handleSubmitReview = async () => {
    try {
      setSubmissionError(null);
      const res = await api.submitReview(session.id, reviewEvent);
      setSubmissionSuccess(res.message);
      setShowConfirmationModal(false);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setSubmissionError(msg);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header bar */}
      <div className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl p-6 space-y-4 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300">
                PR #184
              </span>
              <span className="text-xs text-neutral-500 font-mono">
                {session.baseBranch} ← {session.headBranch}
              </span>
            </div>
            <h1 className="text-xl font-bold text-neutral-900 dark:text-neutral-100">
              {session.sourceReference}
            </h1>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => onRunAction('pr.analyze_local')}
              className="px-3 py-2 rounded bg-neutral-900 text-white dark:bg-white dark:text-neutral-900 font-semibold text-xs hover:bg-neutral-800 transition-colors"
            >
              Analyze Local Diff
            </button>
            <button
              onClick={() => onRunAction('pr.export_report')}
              className="px-3 py-2 rounded bg-neutral-100 dark:bg-neutral-800 text-neutral-800 dark:text-neutral-200 font-semibold text-xs border border-neutral-200 dark:border-neutral-700 hover:bg-neutral-200 transition-colors"
            >
              Export Report
            </button>
          </div>
        </div>

        {/* Risk factors list */}
        <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-neutral-100 dark:border-neutral-800">
          <span className="text-xs font-semibold text-neutral-500 mr-2">Identified Risk Factors:</span>
          {session.riskFactors.map((rf, idx) => (
            <span
              key={idx}
              className={`px-2.5 py-1 rounded text-xs font-medium flex items-center gap-1 ${
                rf.level === 'high'
                  ? 'bg-red-50 text-red-700 dark:bg-red-950/60 dark:text-red-300 border border-red-200 dark:border-red-800'
                  : 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 dark:border-amber-800'
              }`}
            >
              <AlertTriangle className="w-3.5 h-3.5" />
              <span>{rf.name}</span>
            </span>
          ))}
        </div>
      </div>

      {/* 3-Pane Responsive Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 min-h-[680px]">
        {/* Left Pane: Changed Files Navigation (Col 3) */}
        <div className="lg:col-span-3 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl p-4 space-y-3 flex flex-col">
          <div className="flex items-center justify-between pb-2 border-b border-neutral-200 dark:border-neutral-800">
            <h3 className="font-semibold text-xs uppercase tracking-wider text-neutral-500">
              Changed Files ({diffFiles.length})
            </h3>
            <span className="text-[11px] font-mono text-emerald-600 dark:text-emerald-400">
              +315 / -117
            </span>
          </div>

          <div className="flex-1 overflow-y-auto space-y-1">
            {diffFiles.map((file, idx) => {
              const isSelected = selectedFileIndex === idx;
              return (
                <div
                  key={file.path}
                  onClick={() => setSelectedFileIndex(idx)}
                  className={`p-2.5 rounded-md cursor-pointer text-xs transition-colors flex items-center justify-between ${
                    isSelected
                      ? 'bg-neutral-900 text-white dark:bg-neutral-100 dark:text-neutral-900 font-semibold shadow-xs'
                      : 'hover:bg-neutral-100 dark:hover:bg-neutral-800 text-neutral-700 dark:text-neutral-300'
                  }`}
                >
                  <span className="truncate font-mono">{file.path}</span>
                  <div className="flex items-center gap-1 font-mono text-[10px] shrink-0">
                    <span className="text-emerald-600 dark:text-emerald-400">+{file.additions}</span>
                    <span className="text-red-500">-{file.deletions}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Center Pane: Visual Lens Stage (Col 6) */}
        <div className="lg:col-span-6 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl p-4 flex flex-col space-y-4">
          {/* Lens Bar */}
          <div className="flex items-center gap-1 overflow-x-auto pb-2 border-b border-neutral-200 dark:border-neutral-800">
            {[
              { key: 'diff_unified', label: 'Diff (Unified)', icon: Code2 },
              { key: 'diff_split', label: 'Diff (Side-by-Side)', icon: Code2 },
              { key: 'heatmap', label: 'Risk Heatmap', icon: Flame },
              { key: 'dependency', label: 'Dependency Graph', icon: Layers },
              { key: 'related', label: 'Related Code', icon: GitMerge },
              { key: 'coverage', label: 'Coverage Overlay', icon: Activity },
              { key: 'treemap', label: 'Complexity Treemap', icon: Eye },
              { key: 'timeline', label: 'Commit Timeline', icon: Clock },
            ].map((lens) => {
              const Icon = lens.icon;
              const isActive = activeLens === lens.key;
              return (
                <button
                  key={lens.key}
                  onClick={() => setActiveLens(lens.key as any)}
                  className={`px-3 py-1.5 rounded text-xs font-medium whitespace-nowrap transition-colors flex items-center gap-1.5 ${
                    isActive
                      ? 'bg-purple-600 text-white font-semibold'
                      : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400 hover:text-neutral-900'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{lens.label}</span>
                </button>
              );
            })}
          </div>

          {/* Lens Visual Content */}
          <div className="flex-1 overflow-y-auto">
            {activeLens === 'diff_unified' || activeLens === 'diff_split' ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between font-mono text-xs bg-neutral-100 dark:bg-neutral-800 p-2 rounded">
                  <span>File: {currentFile?.path}</span>
                  <span>+{currentFile?.additions} / -{currentFile?.deletions}</span>
                </div>

                {currentFile?.hunks.map((hunk, hIdx) => (
                  <div key={hIdx} className="border border-neutral-200 dark:border-neutral-800 rounded overflow-hidden">
                    <div className="bg-neutral-100 dark:bg-neutral-800 px-3 py-1 font-mono text-xs text-neutral-500 border-b border-neutral-200 dark:border-neutral-800">
                      {hunk.header}
                    </div>
                    <pre className="p-3 bg-neutral-950 text-neutral-200 font-mono text-xs overflow-x-auto leading-relaxed">
                      {hunk.lines.map((line, lIdx) => {
                        const isAdd = line.startsWith('+');
                        const isDel = line.startsWith('-');
                        return (
                          <div
                            key={lIdx}
                            className={`${
                              isAdd
                                ? 'bg-emerald-950/60 text-emerald-300'
                                : isDel
                                ? 'bg-red-950/60 text-red-300'
                                : ''
                            } hover:bg-neutral-800/80 px-1 py-0.5 rounded flex items-center justify-between group`}
                          >
                            <span>{line}</span>
                            <button
                              onClick={() => {
                                setActiveRightTab('composer');
                                onAddComment({
                                  targetPath: currentFile.path,
                                  line: hunk.newStart + lIdx,
                                  body: 'Comment on line: ',
                                });
                              }}
                              className="opacity-0 group-hover:opacity-100 px-1.5 py-0.5 text-[10px] bg-neutral-800 text-white rounded font-sans"
                            >
                              + Comment
                            </button>
                          </div>
                        );
                      })}
                    </pre>
                  </div>
                ))}
              </div>
            ) : activeLens === 'heatmap' ? (
              <div className="space-y-4">
                <h3 className="font-semibold text-sm">PR Change Risk Heatmap</h3>
                <div className="space-y-2">
                  {diffFiles.map((file) => (
                    <div key={file.path} className="p-3 rounded border border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-950 space-y-1">
                      <div className="flex justify-between text-xs font-mono font-medium">
                        <span>{file.path}</span>
                        <span className="text-red-500 font-bold">Risk Score: {file.additions > 100 ? '88 (High)' : '45 (Med)'}</span>
                      </div>
                      <div className="w-full bg-neutral-200 dark:bg-neutral-800 h-2 rounded-full overflow-hidden">
                        <div
                          className={`h-full ${file.additions > 100 ? 'bg-red-600' : 'bg-amber-500'}`}
                          style={{ width: `${Math.min(100, file.additions)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : activeLens === 'dependency' ? (
              <div className="space-y-4">
                <h3 className="font-semibold text-sm">Module Dependency Graph</h3>
                <div className="p-4 bg-neutral-950 text-neutral-200 rounded border border-neutral-800 space-y-3 font-mono text-xs">
                  <div className="text-purple-400">[src/payment/gateway.ts]</div>
                  <div className="pl-4">├── calls → [src/payment/types.ts]</div>
                  <div className="pl-4">├── calls → [src/payment/batchProcessor.ts]</div>
                  <div className="pl-4">└── persists → [src/db/transactions.ts]</div>

                  <div className="text-purple-400 mt-4">[src/payment/webhook.ts]</div>
                  <div className="pl-4">└── updates → [src/db/transactions.ts]</div>
                </div>
              </div>
            ) : activeLens === 'coverage' ? (
              <div className="space-y-4">
                <h3 className="font-semibold text-sm">Diff Coverage Overlay</h3>
                <div className="p-4 rounded border border-neutral-200 dark:border-neutral-800 space-y-3">
                  <div className="flex items-center justify-between text-xs">
                    <span>Overall Diff Coverage:</span>
                    <span className="font-bold text-amber-600">78.5% (Threshold: 85%)</span>
                  </div>
                  <div className="p-3 bg-red-50 dark:bg-red-950/40 text-red-800 dark:text-red-300 rounded text-xs space-y-1">
                    <span className="font-bold">Untested Diff Lines:</span>
                    <div>src/payment/webhook.ts (Lines 88-102 error signature fallback)</div>
                  </div>
                </div>
              </div>
            ) : activeLens === 'treemap' ? (
              <div className="space-y-4">
                <h3 className="font-semibold text-sm">Complexity Treemap</h3>
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-4 bg-red-100 text-red-900 dark:bg-red-950 dark:text-red-200 rounded font-mono text-xs space-y-1">
                    <span className="font-bold block">processPaymentBatch</span>
                    <span>Cognitive Complexity: 24 (High)</span>
                  </div>
                  <div className="p-4 bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 rounded font-mono text-xs space-y-1">
                    <span className="font-bold block">PaymentGatewayV2.charge</span>
                    <span>Cognitive Complexity: 18 (Med)</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <h3 className="font-semibold text-sm">Commit Sequence Timeline</h3>
                <div className="space-y-3">
                  {session.riskFactors.map((rf, i) => (
                    <div key={i} className="flex items-start gap-3 p-3 rounded bg-neutral-50 dark:bg-neutral-950 text-xs border border-neutral-200 dark:border-neutral-800">
                      <Clock className="w-4 h-4 text-purple-600 shrink-0 mt-0.5" />
                      <div>
                        <div className="font-bold text-neutral-900 dark:text-neutral-100">Commit #{i + 1}: {rf.name}</div>
                        <div className="text-neutral-500">{rf.description}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Pane: Evidence Inspector & GitHub Composer (Col 3) */}
        <div className="lg:col-span-3 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl p-4 flex flex-col space-y-4">
          {/* Tabs */}
          <div className="flex items-center gap-1 border-b border-neutral-200 dark:border-neutral-800 pb-2">
            {[
              { key: 'summary', label: 'Summary' },
              { key: 'findings', label: `Findings (${findings.length})` },
              { key: 'checklist', label: 'Checklist' },
              { key: 'composer', label: `Composer (${session.comments.length})` },
            ].map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveRightTab(tab.key as any)}
                className={`px-2.5 py-1 rounded text-xs font-medium transition-colors ${
                  activeRightTab === tab.key
                    ? 'bg-neutral-900 text-white dark:bg-white dark:text-neutral-900 font-semibold'
                    : 'text-neutral-500 hover:text-neutral-900'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Tab Content */}
          <div className="flex-1 overflow-y-auto space-y-4">
            {activeRightTab === 'summary' ? (
              <div className="space-y-3">
                <h4 className="font-semibold text-xs uppercase tracking-wider text-neutral-500">
                  Editable PR Summary
                </h4>
                <textarea
                  value={session.summaryDraft}
                  onChange={(e) => onUpdateSession({ summaryDraft: e.target.value })}
                  rows={14}
                  className="w-full p-3 bg-neutral-50 dark:bg-neutral-950 border border-neutral-200 dark:border-neutral-800 rounded text-xs font-mono text-neutral-900 dark:text-neutral-100 focus:outline-none"
                />
              </div>
            ) : activeRightTab === 'findings' ? (
              <div className="space-y-3">
                {findings.map((f) => (
                  <div key={f.id} className="p-3 rounded border border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-950 text-xs space-y-1">
                    <div className="font-bold text-neutral-900 dark:text-neutral-100">{f.title}</div>
                    <div className="text-neutral-500 text-[11px]">{f.explanation}</div>
                    <button
                      onClick={() => {
                        setActiveRightTab('composer');
                        onAddComment({
                          targetPath: f.evidence.file || 'src/payment/gateway.ts',
                          line: f.evidence.line || 1,
                          body: `Finding target: ${f.title}\nRecommendation: ${f.recommendation}`,
                        });
                      }}
                      className="text-[11px] font-medium text-purple-600 dark:text-purple-400 hover:underline pt-1 block"
                    >
                      + Draft GitHub Comment from Finding
                    </button>
                  </div>
                ))}
              </div>
            ) : activeRightTab === 'checklist' ? (
              <div className="space-y-3">
                {session.checklist.map((item) => (
                  <div
                    key={item.id}
                    onClick={() => {
                      const updated = session.checklist.map((c) => (c.id === item.id ? { ...c, completed: !c.completed } : c));
                      onUpdateSession({ checklist: updated });
                    }}
                    className="flex items-start gap-2 text-xs p-2 rounded hover:bg-neutral-50 dark:hover:bg-neutral-800 cursor-pointer"
                  >
                    {item.completed ? (
                      <CheckSquare className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                    ) : (
                      <Square className="w-4 h-4 text-neutral-400 shrink-0 mt-0.5" />
                    )}
                    <span className={item.completed ? 'line-through text-neutral-400' : 'text-neutral-800 dark:text-neutral-200'}>
                      {item.label}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              /* GitHub Composer Tab */
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="font-semibold text-xs uppercase tracking-wider text-neutral-500">
                    Draft Comments ({session.comments.length})
                  </h4>
                </div>

                <div className="space-y-3">
                  {session.comments.map((comment) => (
                    <div
                      key={comment.id}
                      className="p-3 rounded border border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-950 text-xs space-y-2"
                    >
                      <div className="flex items-center justify-between font-mono text-[11px] text-neutral-500">
                        <span>{comment.targetPath}:{comment.line}</span>
                        <input
                          type="checkbox"
                          checked={comment.selected}
                          onChange={(e) => onUpdateComment(comment.id, { selected: e.target.checked })}
                        />
                      </div>
                      <p className="text-neutral-800 dark:text-neutral-200 font-mono text-[11px]">
                        {comment.body}
                      </p>
                      <div className="flex items-center justify-end gap-2 text-[10px]">
                        <button
                          onClick={() => onDeleteComment(comment.id)}
                          className="text-red-500 hover:underline font-medium"
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Review Event Selector */}
                <div className="pt-3 border-t border-neutral-200 dark:border-neutral-800 space-y-3">
                  <span className="font-semibold text-xs text-neutral-500 block">
                    Select Review Event:
                  </span>
                  <div className="grid grid-cols-3 gap-2">
                    {(['COMMENT', 'REQUEST_CHANGES', 'APPROVE'] as const).map((evt) => (
                      <button
                        key={evt}
                        onClick={() => setReviewEvent(evt)}
                        className={`py-1.5 text-[11px] font-bold rounded border transition-colors ${
                          reviewEvent === evt
                            ? 'bg-purple-600 text-white border-purple-600'
                            : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-700 dark:text-neutral-300 border-neutral-200 dark:border-neutral-700'
                        }`}
                      >
                        {evt}
                      </button>
                    ))}
                  </div>

                  <button
                    onClick={handleOpenSubmissionConfirmation}
                    className="w-full py-2.5 rounded bg-neutral-950 text-white dark:bg-white dark:text-neutral-950 font-bold text-xs hover:bg-neutral-800 transition-colors flex items-center justify-center gap-2 shadow-sm"
                  >
                    <Send className="w-3.5 h-3.5" />
                    <span>Preview & Submit Review</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Confirmation Dialog Contract Modal */}
      {showConfirmationModal && submissionPreview && (
        <div className="fixed inset-0 bg-neutral-950/60 backdrop-blur-xs z-50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 w-full max-w-xl rounded-xl p-6 shadow-2xl space-y-5">
            <div className="flex items-center justify-between border-b border-neutral-200 dark:border-neutral-800 pb-3">
              <div className="flex items-center gap-2">
                <Send className="w-5 h-5 text-purple-600" />
                <h3 className="font-bold text-base text-neutral-900 dark:text-neutral-100">
                  Explicit External-Write Preview Confirmation
                </h3>
              </div>
              <button
                onClick={() => setShowConfirmationModal(false)}
                className="text-neutral-400 hover:text-neutral-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2 p-3 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800 font-mono">
                <div>Target Repo: <span className="font-bold">{submissionPreview.repositoryOwner}/{submissionPreview.repositoryName}</span></div>
                <div>PR Number: <span className="font-bold">#{submissionPreview.prNumber}</span></div>
                <div>Review Event: <span className="font-bold text-purple-600">{submissionPreview.event}</span></div>
                <div>Comments Count: <span className="font-bold">{submissionPreview.selectedCommentsCount}</span></div>
                <div className="col-span-2">Credential Source: <span className="font-bold text-amber-600">{submissionPreview.credentialSource}</span></div>
              </div>

              {!submissionPreview.adapterConfigured && (
                <div className="p-3 bg-amber-50 dark:bg-amber-950/50 text-amber-800 dark:text-amber-300 rounded border border-amber-200 dark:border-amber-800">
                  <span className="font-bold">Live Adapter Unconfigured:</span> Real external submission is safely blocked because no live gh CLI or GitHub token is configured. Demo confirmation flow is ready.
                </div>
              )}

              {submissionError && (
                <div className="p-3 bg-red-50 text-red-800 rounded border border-red-200 font-medium">
                  {submissionError}
                </div>
              )}
            </div>

            <div className="flex items-center justify-end gap-3 border-t border-neutral-200 dark:border-neutral-800 pt-4">
              <button
                onClick={() => setShowConfirmationModal(false)}
                className="px-4 py-2 rounded text-xs font-semibold bg-neutral-100 dark:bg-neutral-800 text-neutral-700 dark:text-neutral-300"
              >
                Cancel
              </button>
              <button
                onClick={handleSubmitReview}
                className="px-5 py-2 rounded text-xs font-bold bg-purple-600 text-white hover:bg-purple-700 shadow-sm"
              >
                Confirm & Submit Review
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
