import { Eye, Play, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import { api } from '../api/client';
import { CapabilityBadge, StatusBadge } from '../design-system/StatusBadge';
import type { ActionDefinition, ActionPreview, AIContextPreview, Job } from '../types';

const AI_ACTIONS = new Set([
  'pr.analyze_local',
  'pr.generate_summary',
  'complexity.create_refactor_plan',
  'test.generate_focused',
  'test.diagnose_failure',
  'security.review',
  'security.create_remediation_plan',
  'runtime.explain_cluster',
  'docs.scan_missing',
  'dependency.plan_upgrade',
  'type.scan',
  'review.run_full',
]);

interface PackViewProps {
  packName: string;
  laneNumber: number;
  laneName: string;
  question: string;
  actions: ActionDefinition[];
  initialActionId?: string | null;
  defaultBaseBranch?: string;
  jobs: Job[];
  onRunAction: (actionId: string, input?: Record<string, unknown>) => void;
  onSelectJob: (jobId: string) => void;
}

export function PackView({
  packName,
  laneNumber,
  laneName,
  question,
  actions,
  initialActionId,
  defaultBaseBranch,
  jobs,
  onRunAction,
  onSelectJob,
}: PackViewProps) {
  const [selectedId, setSelectedId] = useState<string | null>(initialActionId);
  const [localBaseBranch, setLocalBaseBranch] = useState(defaultBaseBranch ?? 'main');
  const [githubPrNumber, setGithubPrNumber] = useState('');
  const [executionConfirmed, setExecutionConfirmed] = useState(false);
  const [aiEnabled, setAiEnabled] = useState(false);
  const [aiPreview, setAiPreview] = useState<AIContextPreview | null>(null);
  const [commandPreview, setCommandPreview] = useState<ActionPreview | null>(null);
  const [previewBusy, setPreviewBusy] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const selectedAction =
    actions.find((action) => action.id === selectedId) ?? actions.at(0) ?? null;
  const requiresLocalBase = selectedAction?.id === 'pr.analyze_local' || selectedAction?.id === 'review.run_full';
  const requiresGithubInput = selectedAction?.id === 'pr.analyze_github';
  const requiresExecutionConfirmation = selectedAction?.confirmation?.required ?? false;
  const supportsAi = selectedAction !== null && (selectedAction.aiSupported ?? AI_ACTIONS.has(selectedAction.id));
  const parsedGithubPrNumber = Number(githubPrNumber);
  const githubInputValid = Number.isInteger(parsedGithubPrNumber) && parsedGithubPrNumber > 0;
  const packJobs = jobs.filter((job) =>
    actions.some((action) => action.id === job.actionId),
  );
  const actionInput = (): Record<string, unknown> => {
    const input: Record<string, unknown> = {};
    if (requiresGithubInput) input.prNumber = parsedGithubPrNumber;
    if (requiresLocalBase && localBaseBranch.trim()) input.baseBranch = localBaseBranch.trim();
    if (requiresExecutionConfirmation) {
      input.confirmed = executionConfirmed;
      input.confirmationDigest = commandPreview?.confirmationDigest;
    }
    return input;
  };

  const previewContext = async () => {
    if (!selectedAction) return;
    setPreviewBusy(true);
    setPreviewError(null);
    try {
      setAiPreview(await api.previewAIContext(selectedAction.id, actionInput()));
    } catch (error: unknown) {
      setAiPreview(null);
      setPreviewError(error instanceof Error ? error.message : 'AI context preview failed.');
    } finally {
      setPreviewBusy(false);
    }
  };

  const previewCommand = async () => {
    if (!selectedAction?.confirmation) return;
    setPreviewBusy(true);
    setPreviewError(null);
    try {
      setCommandPreview(await api.previewAction(selectedAction.id, actionInput()));
    } catch (error: unknown) {
      setCommandPreview(null);
      setPreviewError(error instanceof Error ? error.message : 'Command preview failed.');
    } finally {
      setPreviewBusy(false);
    }
  };

  return (
    <div className="pack-view">
      <header className="pack-header">
        <span className="eyebrow">Lane {laneNumber} · {laneName}</span>
        <h1>{packName}</h1>
        <p>{question}</p>
      </header>

      <div className="pack-workspace">
        <aside className="action-ledger" aria-label={`${packName} actions`}>
          <div className="panel-heading">
            <h2>Action ledger</h2>
            <span>{actions.length}</span>
          </div>
          {actions.map((action) => (
            <button
              className="action-row"
              data-selected={selectedAction?.id === action.id}
              key={action.id}
              onClick={() => { setSelectedId(action.id); setAiPreview(null); setCommandPreview(null); setExecutionConfirmed(false); setPreviewError(null); }}
            >
              <span>
                <strong>{action.title}</strong>
                <small className="mono">{action.id}</small>
              </span>
              <CapabilityBadge status={action.handlerStatus} />
            </button>
          ))}
        </aside>

        <section className="action-detail" aria-live="polite">
          {selectedAction ? (
            <>
              <div className="action-detail__heading">
                <div>
                  <span className="eyebrow mono">{selectedAction.id}</span>
                  <h2>{selectedAction.title}</h2>
                </div>
                <button
                  className="button button--primary"
                  disabled={!selectedAction.handlerAvailable
                    || (requiresGithubInput && !githubInputValid)
                    || (requiresExecutionConfirmation && !executionConfirmed)
                    || (requiresExecutionConfirmation && commandPreview?.confirmationDigest === undefined)
                    || (supportsAi && aiEnabled && aiPreview?.actionId !== selectedAction.id)}
                  onClick={() => {
                    const input = actionInput();
                    if (supportsAi) {
                      input.aiEnabled = aiEnabled;
                      if (aiEnabled && aiPreview) input.aiContextDigest = aiPreview.contextDigest;
                    }
                    onRunAction(selectedAction.id, input);
                  }}
                >
                  <Play aria-hidden="true" />
                  {!selectedAction.handlerAvailable
                    ? 'Unavailable'
                    : requiresGithubInput && !githubInputValid
                      ? 'Enter PR number'
                      : requiresExecutionConfirmation && !executionConfirmed
                        ? 'Confirm execution'
                        : requiresExecutionConfirmation && commandPreview?.confirmationDigest === undefined
                          ? 'Preview command'
                        : supportsAi && aiEnabled && aiPreview?.actionId !== selectedAction.id
                          ? 'Preview AI context'
                      : 'Run action'}
                </button>
              </div>
              <p>{selectedAction.purpose}</p>
              {requiresLocalBase && (
                <label className="action-input">
                  <span>Base branch</span>
                  <input
                    autoCapitalize="none"
                    autoCorrect="off"
                    onChange={(event) => { setLocalBaseBranch(event.target.value); setAiPreview(null); setCommandPreview(null); setExecutionConfirmed(false); }}
                    placeholder="main"
                    spellCheck="false"
                    type="text"
                    value={localBaseBranch}
                  />
                  <small>Merge-base comparison includes committed branch work plus staged, unstaged, and untracked files.</small>
                </label>
              )}
              {requiresGithubInput && (
                <label className="action-input">
                  <span>Pull request number</span>
                  <input
                    inputMode="numeric"
                    min="1"
                    onChange={(event) => { setGithubPrNumber(event.target.value); setAiPreview(null); setCommandPreview(null); setExecutionConfirmed(false); }}
                    placeholder="42"
                    step="1"
                    type="number"
                    value={githubPrNumber}
                  />
                  <small>Sent only to the fixed, read-only GitHub CLI adapter.</small>
                </label>
              )}
              {requiresExecutionConfirmation && (
                <section className="action-input action-input--check">
                  <span>Execution confirmation</span>
                  <button className="button" disabled={previewBusy} onClick={() => void previewCommand()}>
                    {previewBusy ? 'Building preview…' : commandPreview ? 'Refresh command preview' : 'Preview command'}
                  </button>
                  {commandPreview && <>
                    <ul className="command-preview">{commandPreview.commands.map((command) => <li className="mono" key={command.join('\u0000')}>{command.join(' ')}</li>)}</ul>
                    <small>{commandPreview.sources.join(', ')} · {commandPreview.timeoutSeconds}s timeout · {commandPreview.sideEffects.join(' ')}</small>
                    <label><input type="checkbox" checked={executionConfirmed} onChange={(event) => { setExecutionConfirmed(event.target.checked); }} /> I confirm these exact commands.</label>
                  </>}
                </section>
              )}
              {supportsAi && (
                <label className="action-input action-input--check">
                  <span>Optional AI enhancement</span>
                  <input
                    type="checkbox"
                    checked={aiEnabled}
                    onChange={(event) => { setAiEnabled(event.target.checked); setAiPreview(null); setPreviewError(null); }}
                  />
                  <small>
                    Uses the configured provider for one bounded, redacted request. Deterministic
                    evidence remains authoritative if the provider is unavailable or rate-limited.
                  </small>
                </label>
              )}
              {supportsAi && aiEnabled && (
                <section className="ai-context-preview" aria-live="polite">
                  <div className="panel-heading"><div><span className="eyebrow">Required privacy preview</span><h3>Remote context manifest</h3></div><ShieldCheck aria-hidden="true" /></div>
                  <button className="button" disabled={previewBusy} onClick={() => void previewContext()}><Eye aria-hidden="true" />{previewBusy ? 'Building preview…' : aiPreview ? 'Refresh preview' : 'Preview remote context'}</button>
                  {previewError && <p className="availability-note" role="alert">{previewError}</p>}
                  {aiPreview && <>
                    <dl className="action-facts ai-context-facts">
                      <div><dt>Provider</dt><dd>{aiPreview.providerKind ?? 'Not configured'}{aiPreview.model ? ` · ${aiPreview.model}` : ''}</dd></div>
                      <div><dt>Destination</dt><dd className="mono">{aiPreview.endpointHost ?? 'No remote endpoint'}</dd></div>
                      <div><dt>Context</dt><dd>{aiPreview.files.length} files · {aiPreview.byteCount.toLocaleString()} bytes · ~{aiPreview.estimatedInputTokens.toLocaleString()} tokens</dd></div>
                      <div><dt>Redaction</dt><dd>{aiPreview.redactionCount} replacements · {aiPreview.truncated ? 'bounded/truncated' : 'complete within limits'}</dd></div>
                      <div><dt>Evidence classes</dt><dd>{aiPreview.categories.join(', ')}</dd></div>
                      <div><dt>Digest</dt><dd className="mono">{aiPreview.contextDigest.slice(0, 16)}</dd></div>
                    </dl>
                    <details><summary>Files eligible for remote context</summary><ul>{aiPreview.files.map((file) => <li className="mono" key={file}>{file}</li>)}</ul></details>
                    <p className="availability-note">{aiPreview.privacyBoundary}</p>
                  </>}
                </section>
              )}
              <dl className="action-facts">
                <div><dt>Capability</dt><dd><CapabilityBadge status={selectedAction.handlerStatus} /></dd></div>
                <div><dt>Scope</dt><dd>{selectedAction.scope}</dd></div>
                <div><dt>Access</dt><dd className="mono">{selectedAction.readWriteClass}</dd></div>
                <div>
                  <dt>Required before running</dt>
                  <dd>
                    <ul>
                      {selectedAction.prerequisites.map((prerequisite) => (
                        <li key={prerequisite}>{prerequisite}</li>
                      ))}
                    </ul>
                  </dd>
                </div>
                <div>
                  <dt>Expected outcome</dt>
                  <dd>
                    <ul>
                      {selectedAction.expectedOutputs.map((output) => (
                        <li key={output}>{output}</li>
                      ))}
                    </ul>
                  </dd>
                </div>
              </dl>
              {!selectedAction.handlerAvailable && (
                <p className="availability-note">
                  {selectedAction.availabilityReason ?? 'This action is not available for the selected workspace.'}
                </p>
              )}
            </>
          ) : (
            <p className="empty-state">No actions are registered for this pack.</p>
          )}
        </section>
      </div>

      <section className="recent-panel" aria-labelledby="pack-history-title">
        <div className="panel-heading">
          <h2 id="pack-history-title">Pack history</h2>
          <span>{packJobs.length}</span>
        </div>
        {packJobs.length === 0 ? (
          <p className="empty-state">No persisted jobs for this pack.</p>
        ) : (
          <div className="job-list">
            {packJobs.map((job) => (
              <button className="job-row" key={job.id} onClick={() => onSelectJob(job.id)}>
                <span className="mono">{job.actionId}</span>
                <StatusBadge status={job.status} size="sm" />
                <span>{new Date(job.queuedAt).toLocaleString()}</span>
              </button>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
