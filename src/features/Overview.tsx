import { ArrowRight, Eye, GitBranch, Play, RefreshCw } from 'lucide-react';
import { PACKS, actionsForPack, type LaneKey } from '../app/packCatalog';
import { api } from '../api/client';
import { StatusBadge } from '../design-system/StatusBadge';
import type { ActionDefinition, AIContextPreview, Job, Workspace } from '../types';
import { useState } from 'react';

interface OverviewProps {
  workspace: Workspace | null;
  actions: ActionDefinition[];
  jobs: Job[];
  onNavigate: (route: string) => void;
  onRunAction: (actionId: string, input?: Record<string, unknown>) => void;
  onSelectJob: (jobId: string) => void;
}

const LANES: Array<{ key: LaneKey; number: number; name: string; question: string }> = [
  {
    key: 'change_intelligence',
    number: 1,
    name: 'Change Intelligence',
    question: 'What changed, and where is the review risk?',
  },
  {
    key: 'quality_evidence',
    number: 2,
    name: 'Quality Evidence',
    question: 'What does the available verification evidence say?',
  },
  {
    key: 'maintainability',
    number: 3,
    name: 'Maintainability',
    question: 'What will make this repository harder to change?',
  },
  {
    key: 'protection_ops',
    number: 4,
    name: 'Protection & Operations',
    question: 'What could fail or expose the system?',
  },
  {
    key: 'readiness',
    number: 5,
    name: 'Readiness',
    question: 'What can be proven before release?',
  },
];

export function Overview({
  workspace,
  actions,
  jobs,
  onNavigate,
  onRunAction,
  onSelectJob,
}: OverviewProps) {
  const [aiEnabled, setAiEnabled] = useState(false);
  const [aiPreview, setAiPreview] = useState<AIContextPreview | null>(null);
  const [previewBusy, setPreviewBusy] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const readyActions = actions.filter((action) => action.handlerAvailable);
  const gatedActions = actions.length - readyActions.length;
  const recentJobs = jobs.slice(0, 5);
  const nextAction = !workspace
    ? null
    : jobs.length === 0
      ? actions.find((action) => action.id === 'workspace.inspect' && action.handlerAvailable)
      : actions.find((action) => action.id === 'review.run_full' && action.handlerAvailable)
        ?? actions.find((action) => action.id === 'verification.run_checks' && action.handlerAvailable);
  const previewFullReview = async () => {
    setPreviewBusy(true);
    setPreviewError(null);
    try {
      setAiPreview(await api.previewAIContext('review.run_full', { baseBranch: workspace?.defaultBaseBranch ?? 'main' }));
    } catch (error: unknown) {
      setAiPreview(null);
      setPreviewError(error instanceof Error ? error.message : 'AI context preview failed.');
    } finally {
      setPreviewBusy(false);
    }
  };

  return (
    <div className="overview-stack">
      <section className="repo-hero" aria-labelledby="repo-title">
        <div className="repo-hero__copy">
          <span className="eyebrow">Local evidence workspace</span>
          <h1 id="repo-title">{workspace?.repositoryName ?? 'Review Studio'}</h1>
          <p>
            Inspect the selected repository, run available local handlers, and keep every gated
            capability visible without presenting it as live.
          </p>
        </div>
        <div className="repo-hero__actions">
          <button
            className="button button--primary"
            disabled={aiEnabled && !aiPreview}
            onClick={() => onRunAction('review.run_full', {
              baseBranch: workspace?.defaultBaseBranch ?? 'main',
              aiEnabled,
              ...(aiEnabled && aiPreview ? { aiContextDigest: aiPreview.contextDigest } : {}),
            })}
          >
            <Play aria-hidden="true" /> {aiEnabled && !aiPreview ? 'Preview AI context first' : 'Run full review'}
          </button>
          <label className="action-input action-input--check overview-ai-toggle">
            <span>Optional AI enhancement</span>
            <input type="checkbox" checked={aiEnabled} onChange={(event) => { setAiEnabled(event.target.checked); setAiPreview(null); setPreviewError(null); }} />
          </label>
          {aiEnabled && <button className="button" disabled={previewBusy} onClick={() => void previewFullReview()}><Eye aria-hidden="true" />{previewBusy ? 'Building preview…' : aiPreview ? 'Refresh AI preview' : 'Preview AI context'}</button>}
          <button className="button button--primary" onClick={() => onRunAction('workspace.inspect')}>
            <Play aria-hidden="true" /> Inspect workspace
          </button>
          <button className="button" onClick={() => onRunAction('workspace.git_status')}>
            <RefreshCw aria-hidden="true" /> Check Git status
          </button>
        </div>
        {previewError && <p className="availability-note" role="alert">{previewError}</p>}
        {aiEnabled && aiPreview && <div className="overview-ai-preview"><strong>Remote context ready</strong><span>{aiPreview.files.length} files · {aiPreview.byteCount.toLocaleString()} bytes · ~{aiPreview.estimatedInputTokens.toLocaleString()} tokens</span><span className="mono">{aiPreview.providerKind ?? 'No provider'} · {aiPreview.model ?? 'No model'} · {aiPreview.contextDigest.slice(0, 12)}</span></div>}
        <dl className="repo-facts">
          <div>
            <dt>Branch</dt>
            <dd><GitBranch aria-hidden="true" /> {workspace?.branch || 'Not detected'}</dd>
          </div>
          <div>
            <dt>Revision</dt>
            <dd className="mono">{workspace?.shortRevision || '—'}</dd>
          </div>
          <div>
            <dt>Worktree</dt>
            <dd>{workspace ? (workspace.dirty ? 'Modified' : 'Clean') : 'Loading'}</dd>
          </div>
          <div>
            <dt>Capabilities</dt>
            <dd>{readyActions.length} ready · {gatedActions} gated</dd>
          </div>
          <div>
            <dt>Change scope</dt>
            <dd>{workspace?.changedFileCount ?? 0} changed files · base {workspace?.defaultBaseBranch ?? 'unresolved'}</dd>
          </div>
        </dl>
      </section>

      <section className="evidence-panel next-action-panel" aria-labelledby="next-action-title">
        <div className="panel-heading"><div><span className="eyebrow">Decision support</span><h2 id="next-action-title">Suggested next action</h2></div></div>
        {nextAction ? <><p><strong>{nextAction.title}</strong> is the next evidence step for this workspace.</p><small>{nextAction.purpose}</small><button className="button button--primary" onClick={() => onRunAction(nextAction.id, nextAction.id === 'review.run_full' ? { baseBranch: workspace?.defaultBaseBranch ?? 'main' } : {})}>Open {nextAction.title}</button></> : <p className="empty-state">No supported next action can be recommended yet. Inspect the workspace and resolve the displayed capability gaps.</p>}
      </section>

      <section aria-labelledby="runway-title">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Evidence model</span>
            <h2 id="runway-title">Five-lane review runway</h2>
          </div>
          <span className="quiet-label">9 packs · {actions.length} stable actions</span>
        </div>

        <div className="lane-list">
          {LANES.map((lane) => (
            <section className="lane" data-lane={lane.key} key={lane.key}>
              <header className="lane__header">
                <span className="lane__number">0{lane.number}</span>
                <div>
                  <h3>{lane.name}</h3>
                  <p>{lane.question}</p>
                </div>
              </header>
              <div className="pack-grid">
                {PACKS.filter((pack) => pack.lane === lane.key).map((pack) => {
                  const packActions = actionsForPack(actions, pack);
                  const readyCount = packActions.filter((action) => action.handlerAvailable).length;
                  return (
                    <button
                      className="pack-card"
                      key={pack.route}
                      onClick={() => onNavigate(pack.route)}
                    >
                      <span className="pack-card__index">Pack {pack.number}</span>
                      <strong>{pack.name}</strong>
                      <span>{pack.question}</span>
                      <span className="pack-card__meta">
                        {readyCount} ready · {packActions.length - readyCount} gated
                        <ArrowRight aria-hidden="true" />
                      </span>
                    </button>
                  );
                })}
              </div>
            </section>
          ))}
        </div>
      </section>

      <section className="recent-panel" aria-labelledby="recent-title">
        <div className="section-heading section-heading--compact">
          <div>
            <span className="eyebrow">SQLite history</span>
            <h2 id="recent-title">Recent jobs</h2>
          </div>
          <button className="text-button" onClick={() => onNavigate('/history')}>View all</button>
        </div>
        {recentJobs.length === 0 ? (
          <p className="empty-state">No jobs yet. Run workspace inspection to create evidence.</p>
        ) : (
          <div className="job-list">
            {recentJobs.map((job) => (
              <button key={job.id} className="job-row" onClick={() => onSelectJob(job.id)}>
                <span className="mono">{job.actionId}</span>
                <StatusBadge status={job.status} size="sm" />
                <span>{new Date(job.queuedAt).toLocaleString()}</span>
                <ArrowRight aria-hidden="true" />
              </button>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
