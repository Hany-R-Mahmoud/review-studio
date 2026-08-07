import { ArrowLeft, Copy, Download, FileText, RotateCcw, Square, Terminal } from 'lucide-react';
import Markdown from 'react-markdown';
import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { analysisSummarySchema } from '../api/schemas';
import { StatusBadge } from '../design-system/StatusBadge';
import { ChangeTopologyGraph } from './ChangeTopologyGraph';
import type { Job, JobEvent, PersistedReview, ReviewExportVariant } from '../types';

const NETWORK_ENABLE_COMMAND =
  'REVIEW_STUDIO_ENABLE_NETWORK=1 review-studio --workspace /path/to/repository';

interface JobDetailProps {
  job: Job | null;
  backLabel: string;
  onBack: () => void;
  onCancel: () => void;
  onRetry: () => void;
}

function downloadHref(mediaType: string, contents: string) {
  return `data:${mediaType};charset=utf-8,${encodeURIComponent(contents)}`;
}

function humanizeActionId(actionId: string) {
  const name = actionId.split('.').at(-1) ?? actionId;
  return name.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function NetworkPolicyRecovery() {
  return (
    <div className="error-banner__recovery">
      <strong>Enable the read-only GitHub adapter</strong>
      <code>{NETWORK_ENABLE_COMMAND}</code>
      <span>Then confirm GitHub CLI access with <code>gh auth status</code> and retry.</span>
    </div>
  );
}

export function JobDetail({ job, backLabel, onBack, onCancel, onRetry }: JobDetailProps) {
  const [events, setEvents] = useState<JobEvent[]>([]);
  const [review, setReview] = useState<PersistedReview | null>(null);
  const [artifactMessage, setArtifactMessage] = useState<string | null>(null);
  const [mutationError, setMutationError] = useState<string | null>(null);
  const [mutationBusy, setMutationBusy] = useState<string | null>(null);
  const [dismissTarget, setDismissTarget] = useState<string | null>(null);
  const [dismissReason, setDismissReason] = useState('');
  const [reportMarkdown, setReportMarkdown] = useState<string | null>(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState<string | null>(null);
  const [reportMessage, setReportMessage] = useState<string | null>(null);
  const [filters, setFilters] = useState({ severity: '', category: '', confidence: '', verification: '', file: '', status: '' });
  const parsedSummary = analysisSummarySchema.safeParse(job?.summary);
  const analysis = parsedSummary.success ? parsedSummary.data : undefined;
  const reportArtifactId = analysis?.primaryReportArtifactId
    ?? analysis?.artifacts.find((artifact) => artifact.mediaType === 'text/markdown')?.id;
  const filteredFindings = analysis?.findings.filter((finding) => {
    const status = review?.findings.find((item) => item.id === finding.id)?.status ?? finding.status;
    return (!filters.severity || finding.severity === filters.severity)
      && (!filters.category || finding.category.toLowerCase().includes(filters.category.toLowerCase()))
      && (!filters.confidence || finding.confidence === filters.confidence)
      && (!filters.verification || finding.verificationState === filters.verification)
      && (!filters.file || (finding.path ?? '').toLowerCase().includes(filters.file.toLowerCase()))
      && (!filters.status || status === filters.status);
  }) ?? [];

  useEffect(() => {
    setEvents([]);
    if (!job) return undefined;
    return api.subscribeJobEvents(job.id, (event) => {
      setEvents((current) =>
        current.some((candidate) => candidate.sequence === event.sequence)
          ? current
          : [...current, event],
      );
    });
  }, [job?.id]);

  useEffect(() => {
    if (!analysis?.reviewSessionId) { setReview(null); return; }
    void api.fetchReview(analysis.reviewSessionId).then(setReview).catch(() => setReview(null));
  }, [analysis?.reviewSessionId]);

  useEffect(() => {
    if (!reportArtifactId) {
      setReportMarkdown(null);
      setReportError(null);
      setReportLoading(false);
      return undefined;
    }
    let active = true;
    setReportLoading(true);
    setReportError(null);
    void api.fetchArtifactText(reportArtifactId)
      .then((content) => { if (active) setReportMarkdown(content); })
      .catch((error: unknown) => {
        if (active) setReportError(error instanceof Error ? error.message : 'The report could not be loaded.');
      })
      .finally(() => { if (active) setReportLoading(false); });
    return () => { active = false; };
  }, [reportArtifactId]);

  const copyPrimaryReport = async () => {
    if (!reportMarkdown) return;
    try {
      await navigator.clipboard.writeText(reportMarkdown);
      setArtifactMessage(null);
      setReportMessage('Report Markdown copied to clipboard.');
    } catch (error: unknown) {
      setReportMessage(error instanceof Error ? error.message : 'Copying the report failed.');
    }
  };

  const createReviewFile = async (action: 'copy' | 'download' | 'workspace' | 'evidence', variant: ReviewExportVariant = 'human') => {
    if (!analysis?.reviewSessionId) return;
    setMutationBusy('artifact'); setMutationError(null);
    try {
      const saveToWorkspace = action === 'workspace';
      const artifact = await api.createReviewFile(analysis.reviewSessionId, saveToWorkspace, variant);
      if (action === 'copy') {
        await navigator.clipboard.writeText(await api.fetchArtifactText(artifact.id));
        setArtifactMessage('Review Markdown copied to clipboard.');
      } else if (action === 'workspace') {
        setArtifactMessage(`Workspace copy created: ${artifact.name}`);
      } else {
        setArtifactMessage(`Review file created: ${artifact.name}`);
        window.location.assign(`/api/artifacts/${encodeURIComponent(artifact.id)}/download`);
      }
    } catch (error: unknown) {
      setMutationError(error instanceof Error ? error.message : action === 'copy' ? 'Copying the review failed.' : 'Review file creation failed.');
    } finally { setMutationBusy(null); }
  };

  const triageFinding = async (findingId: string, status: 'dismissed' | 'reopened', reason?: string) => {
    if (!review) return;
    if (status === 'dismissed' && !reason?.trim()) return;
    setMutationBusy(`finding:${findingId}`); setMutationError(null);
    try {
      const updated = await api.updateFinding(review.id, findingId, status, reason);
      setReview((current) => current ? {
        ...current,
        findings: current.findings.map((finding) => finding.id === findingId ? updated : finding),
      } : current);
    } catch (error: unknown) {
      setMutationError(error instanceof Error ? error.message : 'Finding update failed.');
    } finally { setMutationBusy(null); }
  };

  if (!job) {
    return (
      <section className="empty-state empty-state--panel">
        <h1>Job not found</h1>
        <button className="button" onClick={onBack}>Back to {backLabel}</button>
      </section>
    );
  }

  return (
    <div className="job-detail">
      <button className="text-button text-button--back" onClick={onBack}>
        <ArrowLeft aria-hidden="true" /> Back to {backLabel}
      </button>
      <header className="job-detail__header">
        <div>
          <span className="eyebrow">Human-readable result</span>
          <h1>{humanizeActionId(job.actionId)}</h1>
          <p>{job.status === 'succeeded' ? 'The action result is ready to review.' : 'Review the action outcome and next step.'}</p>
        </div>
        <StatusBadge status={job.status} />
      </header>

      <div className="repo-hero__actions">
        {(job.status === 'queued' || job.status === 'running') && <button className="button" onClick={onCancel}><Square aria-hidden="true" /> Cancel</button>}
        {['succeeded', 'failed', 'cancelled', 'blocked'].includes(job.status) && <button className="button" onClick={onRetry}><RotateCcw aria-hidden="true" /> Retry</button>}
      </div>

      <dl className="job-facts">
        <div><dt>Phase</dt><dd>{job.phase}</dd></div>
        <div><dt>Progress</dt><dd>{job.progress}%</dd></div>
        <div><dt>Branch</dt><dd className="mono">{job.repositoryState.branch}</dd></div>
        <div><dt>Revision</dt><dd className="mono">{job.repositoryState.revision.slice(0, 12)}</dd></div>
        <div><dt>Executor</dt><dd>Live local handler</dd></div>
        <div><dt>Queued</dt><dd>{new Date(job.queuedAt).toLocaleString()}</dd></div>
      </dl>

      {job.errorMessage && (
        <section className={`error-banner${job.errorCode === 'NETWORK_DISABLED' ? ' error-banner--policy' : ''}`} role="alert">
          <strong>{job.errorCode ?? 'Job blocked'}</strong>
          <div className="error-banner__content">
            <span>{job.errorMessage}</span>
            {job.errorCode === 'NETWORK_DISABLED' && <NetworkPolicyRecovery />}
          </div>
        </section>
      )}
      {mutationError && <p className="error-banner" role="alert">{mutationError}</p>}

      {analysis && (
        <section className="evidence-panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">Normalized result</span>
              <h2>Result evidence</h2>
            </div>
            <span className="mono">{analysis.completeness}</span>
          </div>
          <p className="result-overview">{analysis.overview}</p>
          <section className="report-preview" aria-labelledby="report-preview-title">
            <div className="report-preview__header">
              <div>
                <span className="eyebrow">Primary artifact</span>
                <h3 id="report-preview-title">Readable report</h3>
              </div>
              <div className="report-downloads" aria-label="Readable report actions">
                {reportArtifactId && <a className="button" href={`/api/artifacts/${encodeURIComponent(reportArtifactId)}/download`} download><Download aria-hidden="true" /> Download Markdown</a>}
                <button className="button" disabled={!reportMarkdown || reportLoading} onClick={() => void copyPrimaryReport()}><Copy aria-hidden="true" /> Copy Markdown</button>
              </div>
            </div>
            {reportLoading && <p className="empty-state">Loading the readable report…</p>}
            {reportError && <p className="error-banner" role="alert">{reportError}</p>}
            {reportMarkdown && <article className="report-markdown"><Markdown skipHtml>{reportMarkdown}</Markdown></article>}
            {!reportLoading && !reportError && !reportMarkdown && <p className="empty-state">No Markdown report is available for this job. Retry the action to generate one.</p>}
          </section>
          {analysis.visualizations.map((visualization) => (
            <ChangeTopologyGraph key={visualization.id} visualization={visualization} />
          ))}
          {review?.stale && <div className="error-banner" role="alert"><strong>Stale review</strong><span>The worktree changed after this evidence snapshot.</span></div>}
          <dl className="result-metrics">
            {Object.entries(analysis.metrics).map(([label, value]) => (
              <div key={label}><dt>{label}</dt><dd>{String(value)}</dd></div>
            ))}
          </dl>
          {analysis.findings.length > 0 && (
            <div className="result-block">
              <h3>Finding ledger</h3>
              <div className="finding-filters" aria-label="Finding filters">
                <select aria-label="Severity" value={filters.severity} onChange={(event) => setFilters({ ...filters, severity: event.target.value })}><option value="">All severities</option>{['critical', 'high', 'medium', 'low', 'info'].map((value) => <option key={value}>{value}</option>)}</select>
                <input aria-label="Category" placeholder="Category" value={filters.category} onChange={(event) => setFilters({ ...filters, category: event.target.value })} />
                <select aria-label="Confidence" value={filters.confidence} onChange={(event) => setFilters({ ...filters, confidence: event.target.value })}><option value="">All confidence</option>{['verified', 'inferred', 'unknown'].map((value) => <option key={value}>{value}</option>)}</select>
                <select aria-label="Verification" value={filters.verification} onChange={(event) => setFilters({ ...filters, verification: event.target.value })}><option value="">All verification</option>{['verified', 'unverified', 'unknown'].map((value) => <option key={value}>{value}</option>)}</select>
                <input aria-label="File" placeholder="File" value={filters.file} onChange={(event) => setFilters({ ...filters, file: event.target.value })} />
                <select aria-label="Status" value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value })}><option value="">All statuses</option>{['open', 'dismissed', 'resolved', 'reopened'].map((value) => <option key={value}>{value}</option>)}</select>
              </div>
              <ul className="result-list">
                {filteredFindings.map((finding) => (
                  <li key={finding.id}>
                    <strong>[{finding.severity.toUpperCase()}] {finding.title}</strong>
                    <span>{finding.explanation}</span>
                    {finding.path && <code>{finding.path}{finding.line ? `:${finding.line}` : ''}</code>}
                    {finding.codeSnippet && <pre>{finding.codeSnippet}</pre>}
                    <small>{finding.verificationState} · {finding.confidence} confidence · {finding.status}</small>
                    <span><b>Impact:</b> {finding.impact}</span>
                    <span><b>Recommendation:</b> {finding.recommendation}</span>
                    {review && (() => {
                      const persisted = review.findings.find((item) => item.id === finding.id);
                      return persisted?.status === 'dismissed'
                        ? <button className="text-button" disabled={mutationBusy !== null} onClick={() => void triageFinding(finding.id, 'reopened')}>Reopen finding</button>
                        : <button className="text-button" disabled={mutationBusy !== null} onClick={() => { setDismissTarget(finding.id); setDismissReason(''); }}>Dismiss locally</button>;
                    })()}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {analysis.artifacts.filter((artifact) => artifact.id !== reportArtifactId).length > 0 && (
            <div className="result-block"><h3>Supporting artifacts</h3><ul className="result-list">{analysis.artifacts.filter((artifact) => artifact.id !== reportArtifactId).map((artifact) => <li key={artifact.id}><strong>{artifact.name}</strong><span>{artifact.mediaType}</span><a className="text-button" href={`/api/artifacts/${encodeURIComponent(artifact.id)}/download`}><Download aria-hidden="true" /> Download</a></li>)}</ul></div>
          )}
          {analysis.reviewSessionId && (
            <div className="report-downloads" aria-label="Review file actions">
              <button className="button" disabled={mutationBusy !== null} onClick={() => void createReviewFile('evidence', 'evidence')}><Download aria-hidden="true" /> Download full evidence</button>
              <button className="button" disabled={mutationBusy !== null} onClick={() => void createReviewFile('workspace')}><FileText aria-hidden="true" /> Save copy to workspace</button>
            </div>
          )}
          {(artifactMessage || reportMessage) && <p className="availability-note" role="status">{artifactMessage ?? reportMessage}</p>}
          {analysis.outputs.length > 0 && !reportMarkdown && job.actionId !== 'pr.export_report' && (
            <div className="result-block">
              <h3>Outputs</h3>
              <ul className="result-list result-list--outputs">
                {analysis.outputs.map((output, index) => <li key={`${index}-${output}`}>{output}</li>)}
              </ul>
            </div>
          )}
          {job.actionId === 'pr.export_report' && analysis.outputs.length >= 2 && (
            <details className="secondary-exports">
              <summary>Other export formats</summary>
              <div className="report-downloads" aria-label="Additional report downloads">
                <a
                  className="button"
                  download={`review-studio-${job.id}.json`}
                  href={downloadHref('application/json', JSON.stringify(analysis, null, 2))}
                ><Download aria-hidden="true" /> JSON</a>
                <a
                  className="button"
                  download={`review-studio-${job.id}.html`}
                  href={downloadHref('text/html', analysis.outputs[1])}
                ><Download aria-hidden="true" /> HTML</a>
              </div>
            </details>
          )}
          <details className="result-provenance">
            <summary>Provenance</summary>
            <p className="mono">{analysis.provenance.handler}</p>
            <p className="mono">Revision {analysis.provenance.revision}</p>
            <p className="mono">Worktree {analysis.provenance.worktreeDigest ?? job.repositoryState.worktreeDigest}</p>
            {analysis.provenance.aiProvider && <p className="mono">AI {analysis.provenance.aiProvider} · {analysis.provenance.aiModel}</p>}
            <ul>{analysis.provenance.sources.map((source) => <li key={source}>{source}</li>)}</ul>
          </details>
        </section>
      )}

      {job.summary && !analysis && (
        <section className="evidence-panel">
          <div className="panel-heading"><h2>Readable result unavailable</h2></div>
          <p className="result-overview">This job was created before readable reports were enabled. Retry it to generate the new Markdown report format.</p>
        </section>
      )}

      <section className="event-panel" aria-labelledby="events-title">
        <div className="panel-heading">
          <h2 id="events-title"><Terminal aria-hidden="true" /> Event stream</h2>
          <span>{events.length}</span>
        </div>
        {events.length === 0 ? (
          <p className="empty-state">Waiting for persisted events…</p>
        ) : (
          <ol className="event-list">
            {events.map((event) => (
              <li key={event.sequence}>
                <span className="mono">{String(event.sequence).padStart(2, '0')}</span>
                <span>{event.message}</span>
                <span>{event.progress ?? '—'}%</span>
              </li>
            ))}
          </ol>
        )}
      </section>
      {dismissTarget && <div className="dialog-backdrop" role="presentation"><section className="quick-dialog" role="dialog" aria-modal="true" aria-labelledby="job-dismiss-title"><h2 id="job-dismiss-title">Dismiss finding</h2><p>A reason is required and will be stored with this local review.</p><label className="action-input"><span>Reason</span><textarea autoFocus value={dismissReason} onChange={(event) => setDismissReason(event.target.value)} /></label><div className="dialog-actions"><button className="button" onClick={() => setDismissTarget(null)}>Cancel</button><button className="button button--primary" disabled={!dismissReason.trim() || mutationBusy !== null} onClick={() => { const target = dismissTarget; setDismissTarget(null); void triageFinding(target, 'dismissed', dismissReason.trim()); }}>Dismiss finding</button></div></section></div>}
    </div>
  );
}
