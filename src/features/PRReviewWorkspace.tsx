import { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, Check, ChevronRight, Copy, Download, FileCode2, GitBranch, RefreshCw, Save, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';
import type {
  ActionDefinition,
  ChangedReviewFile,
  Job,
  PersistedFinding,
  PersistedReview,
  ReviewChecklistItem,
  ReviewCommentDraft,
  ReviewComparison,
  ReviewExportVariant,
} from '../types';

interface PRReviewWorkspaceProps {
  workspace: {
    branch: string;
    shortRevision: string;
    dirty: boolean;
    worktreeDigest: string;
    defaultBaseBranch?: string;
  } | null;
  actions: ActionDefinition[];
  initialActionId?: string | null;
  jobs: Job[];
  onRunAction: (actionId: string, input?: Record<string, unknown>) => void;
  onSelectJob: (jobId: string) => void;
}

type EvidenceTab = 'findings' | 'summary' | 'checklist' | 'provenance';
const MAX_RENDERED_DIFF_LINES = 12_000;

function readViewParameter(name: string): string | null {
  return new URLSearchParams(window.location.search).get(name);
}

const DEFAULT_CHECKLIST: ReviewChecklistItem[] = [
  { id: 'scope', label: 'Change scope is understood', checked: false, sourceFindingIds: [] },
  { id: 'tests', label: 'Relevant tests or validation are covered', checked: false, sourceFindingIds: [] },
  { id: 'security', label: 'Security-sensitive paths were reviewed', checked: false, sourceFindingIds: [] },
];

function isReviewAction(actionId: string): boolean {
  return actionId === 'pr.analyze_local' || actionId === 'review.run_full' || actionId === 'pr.analyze_github';
}

function isReviewJob(job: Job): boolean {
  return isReviewAction(job.actionId);
}

function reviewRank(review: PersistedReview, currentDigest: string | undefined): [number, number] {
  return [review.worktreeDigest === currentDigest ? 1 : 0, Date.parse(review.createdAt) || 0];
}

export function selectLatestReview(reviews: PersistedReview[], currentDigest?: string): PersistedReview | null {
  return reviews.filter((review) => isReviewAction(review.actionId)).sort((left, right) => {
    const [leftCurrent, leftCreated] = reviewRank(left, currentDigest);
    const [rightCurrent, rightCreated] = reviewRank(right, currentDigest);
    return rightCurrent - leftCurrent || rightCreated - leftCreated;
  })[0] ?? null;
}

export function findingsForSelectedPath(findings: PersistedReview['findings'], selectedPath: string | null): PersistedReview['findings'] {
  return findings.filter((finding) => {
    const path = findingPayload(finding).path;
    return !selectedPath || typeof path !== 'string' || path === selectedPath;
  });
}

function findingPayload(finding: PersistedReview['findings'][number]): Record<string, unknown> {
  return finding.payload;
}

export function PRReviewWorkspace({ workspace, actions, initialActionId, jobs, onRunAction, onSelectJob }: PRReviewWorkspaceProps) {
  const [review, setReview] = useState<PersistedReview | null>(null);
  const [comparison, setComparison] = useState<ReviewComparison | null>(null);
  const [selectedPath, setSelectedPath] = useState<string | null>(() => readViewParameter('file'));
  const [lens, setLens] = useState(() => readViewParameter('lens') ?? 'diff');
  const [evidenceTab, setEvidenceTab] = useState<EvidenceTab>(() => {
    const value = readViewParameter('tab');
    return value === 'summary' || value === 'checklist' || value === 'provenance' ? value : 'findings';
  });
  const [fileFilter, setFileFilter] = useState('');
  const [summaryMarkdown, setSummaryMarkdown] = useState('');
  const [checklist, setChecklist] = useState<ReviewChecklistItem[]>(DEFAULT_CHECKLIST);
  const [comments, setComments] = useState<ReviewCommentDraft[]>([]);
  const [selectedLine, setSelectedLine] = useState<number | null>(null);
  const [draftVersion, setDraftVersion] = useState(0);
  const [saveState, setSaveState] = useState<'idle' | 'saving' | 'saved' | 'conflict' | 'error'>('idle');
  const [findingAction, setFindingAction] = useState<string | null>(null);
  const [findingError, setFindingError] = useState<string | null>(null);
  const [baseBranch, setBaseBranch] = useState(() => readViewParameter('base') ?? workspace?.defaultBaseBranch ?? 'main');
  const [selectedActionId, setSelectedActionId] = useState(() => initialActionId ?? actions.find((action) => action.id === 'review.run_full')?.id ?? actions[0]?.id ?? '');
  const [githubPrNumber, setGithubPrNumber] = useState('');
  const [comparisonMode, setComparisonMode] = useState<'base_branch' | 'staged' | 'unstaged' | 'commit_range'>('base_branch');
  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'empty' | 'error'>('loading');
  const [exportBusy, setExportBusy] = useState<'copy' | 'download' | null>(null);
  const [exportMessage, setExportMessage] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (selectedPath) params.set('file', selectedPath); else params.delete('file');
    if (lens !== 'diff') params.set('lens', lens); else params.delete('lens');
    if (evidenceTab !== 'findings') params.set('tab', evidenceTab); else params.delete('tab');
    if (baseBranch) params.set('base', baseBranch); else params.delete('base');
    const query = params.toString();
    window.history.replaceState(null, '', `${window.location.pathname}${query ? `?${query}` : ''}`);
  }, [baseBranch, evidenceTab, lens, selectedPath]);

  useEffect(() => {
    const syncFromHistory = () => {
      setSelectedPath(readViewParameter('file'));
      setLens(readViewParameter('lens') ?? 'diff');
      setBaseBranch(readViewParameter('base') ?? '');
      const value = readViewParameter('tab');
      setEvidenceTab(value === 'summary' || value === 'checklist' || value === 'provenance' ? value : 'findings');
    };
    window.addEventListener('popstate', syncFromHistory);
    return () => window.removeEventListener('popstate', syncFromHistory);
  }, []);

  const loadLatest = async () => {
    setLoadState('loading');
    try {
      const next = selectLatestReview(await api.fetchReviews(), workspace?.worktreeDigest);
      if (!next) {
        setReview(null);
        setComparison(null);
        setLoadState('empty');
        return;
      }
      setReview(next);
      if (next.context?.comparisonMode && next.context.comparisonMode !== 'github_pr') {
        setComparisonMode(next.context.comparisonMode);
      }
      if (next.context?.baseRef) setBaseBranch(next.context.baseRef);
      void api.fetchReviewComparison(next.id).then(setComparison).catch(() => setComparison(null));
      const draft = next.draft;
      setSummaryMarkdown(draft?.summaryMarkdown ?? String(next.summary.overview ?? ''));
      setChecklist(draft?.checklist.length ? draft.checklist : DEFAULT_CHECKLIST);
      setComments(draft?.comments ?? []);
      setDraftVersion(draft?.version ?? 0);
      setSelectedPath((current) => current ?? next.files[0]?.path ?? null);
      setLoadState('ready');
    } catch {
      setReview(null);
      setComparison(null);
      setLoadState('error');
    }
  };

  useEffect(() => {
    void loadLatest();
  }, [jobs.filter(isReviewJob).map((job) => `${job.id}:${job.status}`).join('|')]);

  const files = useMemo(() => {
    const normalized = fileFilter.trim().toLowerCase();
    return (review?.files ?? []).filter((file) => file.path.toLowerCase().includes(normalized));
  }, [fileFilter, review?.files]);
  const selectedFile = review?.files.find((file) => file.path === selectedPath) ?? files[0] ?? null;
  const selectedFindings = findingsForSelectedPath(review?.findings ?? [], selectedPath);
  const reviewAction = actions.find((action) => action.id === 'review.run_full') ?? actions.find((action) => action.id === 'pr.analyze_local');
  const selectedAction = actions.find((action) => action.id === selectedActionId) ?? reviewAction ?? null;
  const reviewInput = {
    comparisonMode,
    ...(comparisonMode === 'base_branch' && baseBranch.trim() ? { baseBranch: baseBranch.trim() } : {}),
  };
  const canRunReview = Boolean(reviewAction?.handlerAvailable)
    && (comparisonMode !== 'base_branch' || baseBranch.trim().length > 0);
  const requiresBaseBranch = selectedAction?.id === 'pr.analyze_local' || selectedAction?.id === 'review.run_full';
  const requiresGithubPr = selectedAction?.id === 'pr.analyze_github';
  const parsedGithubPrNumber = Number(githubPrNumber);
  const canRunSelectedAction = Boolean(selectedAction?.handlerAvailable)
    && (!requiresBaseBranch || comparisonMode !== 'base_branch' || baseBranch.trim().length > 0)
    && (!requiresGithubPr || (Number.isInteger(parsedGithubPrNumber) && parsedGithubPrNumber > 0));
  const selectedActionInput = requiresGithubPr
    ? { prNumber: parsedGithubPrNumber }
    : requiresBaseBranch ? reviewInput : {};
  const reviewTotals = useMemo(() => {
    const filesTotal = review?.files.length ?? 0;
    const additions = review?.files.reduce((total, file) => total + file.additions, 0) ?? 0;
    const deletions = review?.files.reduce((total, file) => total + file.deletions, 0) ?? 0;
    const context = review?.context;
    return {
      changedFileCount: context?.changedFileCount || filesTotal,
      additions: context?.additions || additions,
      deletions: context?.deletions || deletions,
    };
  }, [review]);
  const evidenceTruncated = Boolean(
    review?.context?.truncated
      || review?.files.some((file) => file.truncated)
      || review?.lenses.some((lens) => lens.truncated),
  );

  useEffect(() => {
    if (selectedFile && selectedFile.path !== selectedPath) setSelectedPath(selectedFile.path);
  }, [selectedFile, selectedPath]);

  useEffect(() => {
    setSelectedLine(null);
  }, [selectedPath]);

  const updateFinding = async (findingId: string, status: PersistedFinding['status'], reason?: string) => {
    if (!review || status === 'open') return;
    setFindingAction(findingId);
    setFindingError(null);
    try {
      const updated = await api.updateFinding(review.id, findingId, status, reason);
      setReview((current) => current
        ? { ...current, findings: current.findings.map((finding) => finding.id === findingId ? updated : finding) }
        : current);
    } catch (error) {
      setFindingError(error instanceof Error ? error.message : 'Finding update failed.');
    } finally {
      setFindingAction(null);
    }
  };

  useEffect(() => {
    if (!review || loadState !== 'ready') return undefined;
    const unchanged = review.draft?.summaryMarkdown === summaryMarkdown
      && JSON.stringify(review.draft?.checklist ?? DEFAULT_CHECKLIST) === JSON.stringify(checklist)
      && JSON.stringify(review.draft?.comments ?? []) === JSON.stringify(comments);
    if (unchanged) return undefined;
    setSaveState('saving');
    const timer = window.setTimeout(() => {
      void api.saveReviewDraft(review.id, {
        version: draftVersion,
        summaryMarkdown,
        checklist,
        comments,
      }).then((draft) => {
        setDraftVersion(draft.version);
        setSaveState('saved');
        setReview((current) => current ? { ...current, draft } : current);
      }).catch((error: unknown) => {
        setSaveState(error instanceof Error && error.message.includes('conflict') ? 'conflict' : 'error');
      });
    }, 650);
    return () => window.clearTimeout(timer);
  }, [checklist, comments, draftVersion, loadState, review, summaryMarkdown]);

  const updateChecklist = (id: string) => {
    setChecklist((current) => current.map((item) => item.id === id ? { ...item, checked: !item.checked } : item));
  };

  const addComment = () => {
    setComments((current) => [...current, {
      id: `comment-${Date.now()}`,
      body: '',
      path: selectedFile?.path ?? null,
      line: selectedLine ?? selectedFile?.hunks[0]?.newStart ?? null,
      hunkId: selectedFile?.hunks[0]?.id ?? null,
      stale: false,
    }]);
    setEvidenceTab('summary');
  };

  const exportReview = async (action: 'copy' | 'download', variant: ReviewExportVariant = 'human') => {
    if (!review) return;
    setExportBusy(action);
    setExportMessage(null);
    setExportError(null);
    try {
      const artifact = await api.createReviewFile(review.id, false, variant);
      if (action === 'copy') {
        if (!navigator.clipboard) throw new Error('Clipboard access is unavailable in this browser.');
        await navigator.clipboard.writeText(await api.fetchArtifactText(artifact.id));
        setExportMessage('Review Markdown copied to clipboard.');
      } else {
        setExportMessage(`Review file created: ${artifact.name}`);
        window.location.assign(`/api/artifacts/${encodeURIComponent(artifact.id)}/download`);
      }
    } catch (error: unknown) {
      setExportError(error instanceof Error ? error.message : 'Review export failed.');
    } finally {
      setExportBusy(null);
    }
  };

  return (
    <div className="pr-workspace">
      <header className="pr-workspace__orientation">
        <div>
          <span className="eyebrow">Lane 1 · Change Intelligence</span>
          <h1>PR Review &amp; Visuals</h1>
          <p>Inspect the revision, trace evidence to changed lines, and prepare a local review record.</p>
        </div>
        <div className="pr-workspace__actions">
          <span className={`state-chip ${!review ? 'state-chip--neutral' : review.stale ? 'state-chip--warning' : 'state-chip--success'}`}>
            {!review ? <FileCode2 aria-hidden="true" /> : review.stale ? <AlertTriangle aria-hidden="true" /> : <ShieldCheck aria-hidden="true" />}
            {review ? (review.stale ? 'Review is stale' : 'Evidence is current') : 'No review yet'}
          </span>
          <button className="button button--primary" disabled={!canRunReview} onClick={() => onRunAction(reviewAction?.id ?? 'review.run_full', reviewInput)}>
            <RefreshCw aria-hidden="true" /> Run full review
          </button>
          <div className="pr-export-actions" aria-label="Review export actions">
            <button className="button button--small" disabled={!review || exportBusy !== null} onClick={() => void exportReview('copy')}><Copy aria-hidden="true" /> Copy review</button>
            <button className="button button--small" disabled={!review || exportBusy !== null} onClick={() => void exportReview('download')}><Download aria-hidden="true" /> Download review</button>
            <button className="button button--small" disabled={!review || exportBusy !== null} onClick={() => void exportReview('download', 'evidence')}><Download aria-hidden="true" /> Full evidence</button>
          </div>
          {exportMessage && <small className="review-export-status" role="status">{exportMessage}</small>}
          {exportError && <small className="review-export-status review-export-status--error" role="alert">{exportError}</small>}
        </div>
      </header>

      <section className="pr-context-bar" aria-label="Review orientation">
        <div><GitBranch aria-hidden="true" /><span className="mono">{(review?.context?.baseRef ?? baseBranch) || 'base unresolved'} → {review?.context?.headRef ?? workspace?.branch ?? 'current worktree'}</span></div>
        <div><strong>{reviewTotals.changedFileCount}</strong> files</div>
        <div className="diff-add">+{reviewTotals.additions}</div>
        <div className="diff-remove">−{reviewTotals.deletions}</div>
        <div className="mono">{review?.headRevision.slice(0, 8) ?? workspace?.shortRevision ?? '—'}</div>
        <label className="pr-comparison-select"><span>Compare</span><select aria-label="Comparison mode" onChange={(event) => setComparisonMode(event.target.value as typeof comparisonMode)} value={comparisonMode}><option value="base_branch">Base branch</option><option value="staged">Staged</option><option value="unstaged">Unstaged</option><option value="commit_range">Commit range</option></select></label>
        {comparisonMode === 'base_branch' && <label className="pr-comparison-select"><span>Base</span><input aria-label="Base branch" onChange={(event) => setBaseBranch(event.target.value)} placeholder="branch name" value={baseBranch} /></label>}
        {comparison?.previousReviewId && <div className="pr-comparison-summary"><span>Since last review:</span><span className="diff-add">+{comparison.newFindingIds.length} new</span><span className="diff-remove">−{comparison.fixedFindingIds.length} fixed</span><span>{comparison.persistentFindingIds.length} persistent</span></div>}
        {workspace?.dirty && <span className="state-chip state-chip--warning">Uncommitted worktree</span>}
        {evidenceTruncated && <span className="state-chip state-chip--warning"><AlertTriangle aria-hidden="true" />Evidence truncated</span>}
      </section>

      {actions.length > 0 && <section className="pr-action-bar" aria-label="Review actions">
        <label><span>Action</span><select aria-label="Review action" onChange={(event) => setSelectedActionId(event.target.value)} value={selectedAction?.id ?? ''}>{actions.map((action) => <option key={action.id} value={action.id}>{action.title}</option>)}</select></label>
        {requiresGithubPr && <label><span>PR number</span><input aria-label="Pull request number" inputMode="numeric" min="1" onChange={(event) => setGithubPrNumber(event.target.value)} placeholder="42" type="number" value={githubPrNumber} /></label>}
        <button className="button button--secondary" disabled={!canRunSelectedAction} onClick={() => selectedAction && onRunAction(selectedAction.id, selectedActionInput)}><RefreshCw aria-hidden="true" /> Run selected action</button>
        {selectedAction && <small>{selectedAction.purpose}</small>}
      </section>}

      {loadState === 'loading' && <div className="empty-state pr-empty" role="status">Loading the latest local review evidence…</div>}
      {loadState === 'empty' && (
        <section className="empty-state pr-empty">
          <FileCode2 aria-hidden="true" />
          <h2>Start with one evidence-bound review</h2>
          <p>The workspace will show changed files, findings, visual lenses, and local authoring after the first run.</p>
          <button className="button button--primary" disabled={!canRunReview} onClick={() => onRunAction(reviewAction?.id ?? 'review.run_full', reviewInput)}>Run review</button>
        </section>
      )}
      {loadState === 'ready' && review && (
        <div className="pr-workspace__grid">
          <aside className="pr-file-pane" aria-label="Changed files">
            <div className="panel-heading"><div><span className="eyebrow">Revision scope</span><h2>Changed files</h2></div><span>{review.files.length}</span></div>
            <input aria-label="Filter changed files" className="pr-file-filter" onChange={(event) => setFileFilter(event.target.value)} placeholder="Filter files" value={fileFilter} />
            <div className="pr-file-tree">
              {files.map((file) => <div key={file.path}><FileTreeRow file={file} selected={file.path === selectedFile?.path} onSelect={() => { setSelectedPath(file.path); setSelectedLine(null); setLens('diff'); }} /></div>)}
              {files.length === 0 && <p className="empty-state">No files match this filter.</p>}
            </div>
          </aside>

          <section className="pr-diff-pane" aria-label="Review evidence">
            <div className="pr-lens-tabs" role="tablist" aria-label="Evidence lenses">
              {['diff', ...review.lenses.map((item) => item.id)].map((item) => {
                const title = item === 'diff' ? 'Diff' : review.lenses.find((candidate) => candidate.id === item)?.title ?? item;
                return <button aria-controls="pr-lens-panel" className="pr-tab" data-selected={lens === item} key={item} onClick={() => setLens(item)} role="tab" aria-selected={lens === item}>{title}</button>;
              })}
            </div>
            <div id="pr-lens-panel" role="tabpanel">{lens === 'diff' ? <DiffViewer file={selectedFile} selectedLine={selectedLine} onSelectLine={setSelectedLine} /> : <LensViewer lens={review.lenses.find((item) => item.id === lens)} />}</div>
          </section>

          <aside className="pr-evidence-pane" aria-label="Review record">
            <div className="pr-evidence-tabs" role="tablist" aria-label="Review record sections">
              {(['findings', 'summary', 'checklist', 'provenance'] as EvidenceTab[]).map((item) => <button aria-controls="pr-record-panel" className="pr-tab" data-selected={evidenceTab === item} key={item} onClick={() => setEvidenceTab(item)} role="tab" aria-selected={evidenceTab === item}>{item}</button>)}
            </div>
            <div id="pr-record-panel" role="tabpanel">{evidenceTab === 'findings' && <FindingsPanel findings={selectedFindings} pendingFindingId={findingAction} error={findingError} onUpdateFinding={updateFinding} onSelectEvidence={(path, line) => { if (path) setSelectedPath(path); if (line) setSelectedLine(line); setLens('diff'); }} />}
              {evidenceTab === 'summary' && <SummaryPanel summaryMarkdown={summaryMarkdown} comments={comments} saveState={saveState} onChange={setSummaryMarkdown} onAddComment={addComment} onCommentChange={(id, body) => setComments((current) => current.map((comment) => comment.id === id ? { ...comment, body } : comment))} />}
              {evidenceTab === 'checklist' && <ChecklistPanel checklist={checklist} onToggle={updateChecklist} />}
              {evidenceTab === 'provenance' && <ProvenancePanel review={review} comparison={comparison} />}</div>
          </aside>
        </div>
      )}
      {loadState === 'error' && <div className="error-banner" role="alert"><span>The latest review could not be loaded. Check local service state, then retry.</span><button className="button button--small" onClick={() => void loadLatest()}>Retry</button></div>}
      {review && <button className="pr-history-link" onClick={() => onSelectJob(review.jobId)}>Open latest review job evidence <ChevronRight aria-hidden="true" /></button>}
    </div>
  );
}

function FileTreeRow({ file, selected, onSelect }: { file: ChangedReviewFile; selected: boolean; onSelect: () => void }) {
  return <button className="pr-file-row" data-selected={selected} onClick={onSelect}>
    <FileCode2 aria-hidden="true" /><span className="mono">{file.path}</span><span className={`file-status file-status--${file.status}`}>{file.status[0].toUpperCase()}</span><small className="diff-add">+{file.additions}</small><small className="diff-remove">−{file.deletions}</small>
  </button>;
}

function DiffViewer({ file, selectedLine, onSelectLine }: { file: ChangedReviewFile | null; selectedLine: number | null; onSelectLine: (line: number) => void }) {
  if (!file) return <div className="empty-state pr-empty">Select a changed file to inspect its diff.</div>;
  if (file.binary) return <div className="availability-note">Binary diff is available as file metadata only.</div>;
  const visibleHunks = visibleDiffHunks(file);
  const totalLines = file.hunks.reduce((total, hunk) => total + hunk.lines.length, 0);
  return <div className="diff-viewer"><div className="diff-viewer__heading"><div><span className="eyebrow">{file.status}</span><h2 className="mono">{file.path}</h2></div><span>+{file.additions} / −{file.deletions}</span></div>
    {file.hunks.length === 0 && <p className="availability-note">No line-level patch was available for this file.</p>}
    {visibleHunks.map((hunk) => <section className="diff-hunk" key={hunk.id}><div className="diff-hunk__header mono">{hunk.header}</div>{hunk.lines.map((line, index) => { const anchorLine = line.newLine ?? line.oldLine; return <button type="button" className={`diff-line diff-line--${line.kind}`} data-selected={anchorLine === selectedLine} key={`${hunk.id}:${index}`} onClick={() => anchorLine && onSelectLine(anchorLine)}><span className="diff-line__number">{line.oldLine ?? ''}</span><span className="diff-line__number">{line.newLine ?? ''}</span><code>{line.kind === 'added' ? '+' : line.kind === 'removed' ? '−' : ' '} {line.content}</code></button>; })}</section>)}
    {(file.truncated || totalLines > MAX_RENDERED_DIFF_LINES) && <p className="availability-note">Large diff safeguard: showing the first {MAX_RENDERED_DIFF_LINES.toLocaleString()} lines of bounded evidence.</p>}
  </div>;
}

function visibleDiffHunks(file: ChangedReviewFile): ChangedReviewFile['hunks'] {
  let remaining = MAX_RENDERED_DIFF_LINES;
  return file.hunks.flatMap((hunk) => {
    if (remaining <= 0) return [];
    const lines = hunk.lines.slice(0, remaining);
    remaining -= lines.length;
    return lines.length ? [{ ...hunk, lines }] : [];
  });
}

function LensViewer({ lens }: { lens: PersistedReview['lenses'][number] | undefined }) {
  if (!lens) return <div className="empty-state pr-empty">This lens has no stored evidence.</div>;
  const unavailable = lens.state === 'unavailable' || lens.state === 'blocked';
  return <section className="lens-viewer"><div className="panel-heading"><div><span className="eyebrow">{lens.state}</span><h2>{lens.title}</h2></div><span className="mono">{lens.kind}</span></div><p>{lens.description}</p>{unavailable ? <p className="availability-note">Unavailable until: {lens.reason ?? 'required evidence is available'}.</p> : <LensData lens={lens} />}{lens.state === 'partial' && <p className="availability-note">This lens is partial; bounded evidence may be incomplete.</p>}<small className="availability-note">Sources: {lens.provenanceSources.length ? lens.provenanceSources.join(', ') : 'No source evidence was produced.'}</small></section>;
}

function LensData({ lens }: { lens: PersistedReview['lenses'][number] }) {
  if (lens.kind === 'dependency_graph') return <DependencyLens data={lens.data} />;
  if (lens.kind === 'coverage_overlay') return <CoverageLens data={lens.data} />;
  if (lens.kind === 'heatmap') return <RiskHeatmapLens data={lens.data} />;
  if (lens.kind === 'table') return <FindingLandscapeLens data={lens.data} />;
  if (lens.kind === 'change_topology') return <TopologyLens data={lens.data} />;
  return <details className="lens-raw"><summary>Raw evidence payload</summary><pre>{JSON.stringify(lens.data, null, 2)}</pre></details>;
}

function DependencyLens({ data }: { data: Record<string, unknown> }) {
  const nodes = Array.isArray(data.nodes) ? data.nodes : [];
  const edges = Array.isArray(data.edges) ? data.edges : [];
  const unresolved = Array.isArray(data.unresolvedSpecifiers) ? data.unresolvedSpecifiers : [];
  return <div className="lens-data"><div className="lens-metrics"><span><strong>{nodes.length}</strong> source nodes</span><span><strong>{edges.length}</strong> internal edges</span><span><strong>{unresolved.length}</strong> unresolved</span></div><div className="dependency-edge-list">{edges.slice(0, 200).map((edge, index) => { const item = edge as Record<string, unknown>; return <div className="dependency-edge" key={`${String(item.source)}:${String(item.target)}:${index}`}><span className="mono">{String(item.source).replace('file:', '')}</span><span aria-hidden="true">→</span><span className="mono">{String(item.target).replace('file:', '')}</span><small>{String(item.specifier)}</small></div>; })}</div>{edges.length > 200 && <p className="availability-note">Showing the first 200 dependency edges.</p>}</div>;
}

function CoverageLens({ data }: { data: Record<string, unknown> }) {
  const lines = Array.isArray(data.lines) ? data.lines : [];
  const changedLines = lines.filter((line) => (line as Record<string, unknown>).changed === true);
  return <div className="lens-data"><div className="lens-metrics"><span><strong>{String(data.coveredLines ?? 0)}/{String(data.executableLines ?? 0)}</strong> executable covered</span><span><strong>{String(data.changedLinesCovered ?? 0)}/{String(data.changedLines ?? 0)}</strong> changed covered</span></div><div className="coverage-line-list">{changedLines.slice(0, 200).map((line, index) => { const item = line as Record<string, unknown>; return <div className={`coverage-line ${Number(item.hits ?? 0) > 0 ? 'coverage-line--hit' : 'coverage-line--miss'}`} key={`${String(item.path)}:${String(item.line)}:${index}`}><span className="mono">{String(item.path)}:{String(item.line)}</span><span>{Number(item.hits ?? 0) > 0 ? `${String(item.hits)} hits` : 'not covered'}</span></div>; })}</div>{changedLines.length > 200 && <p className="availability-note">Showing the first 200 changed coverage lines.</p>}</div>;
}

function RiskHeatmapLens({ data }: { data: Record<string, unknown> }) {
  const files = Array.isArray(data.files) ? data.files as Record<string, unknown>[] : [];
  return <div className="lens-data"><div className="lens-metrics"><span><strong>{files.length}</strong> changed files</span><span><strong>{files.filter((file) => Number(file.findingCount ?? 0) > 0).length}</strong> with findings</span></div><div className="lens-table-wrap"><table className="lens-table"><thead><tr><th scope="col">File</th><th scope="col">Risk</th><th scope="col">Findings</th><th scope="col">Change</th></tr></thead><tbody>{files.map((file) => <tr key={String(file.path)}><th scope="row" className="mono">{String(file.path)}</th><td>{String(file.riskScore ?? 0)}</td><td>{String(file.findingCount ?? 0)}</td><td>+{String(file.additions ?? 0)} / −{String(file.deletions ?? 0)}</td></tr>)}</tbody></table></div></div>;
}

function FindingLandscapeLens({ data }: { data: Record<string, unknown> }) {
  const bySeverity = data.bySeverity && typeof data.bySeverity === 'object' ? data.bySeverity as Record<string, unknown> : {};
  const byCategory = data.byCategory && typeof data.byCategory === 'object' ? data.byCategory as Record<string, unknown> : {};
  const rows = (values: Record<string, unknown>) => Object.entries(values).filter(([, value]) => Number(value) > 0);
  return <div className="lens-data"><div className="lens-metrics"><span><strong>{String(data.total ?? 0)}</strong> total findings</span>{rows(bySeverity).map(([severity, count]) => <span key={severity}><strong>{String(count)}</strong> {severity}</span>)}</div><div className="lens-table-wrap"><table className="lens-table"><thead><tr><th scope="col">Category</th><th scope="col">Findings</th></tr></thead><tbody>{rows(byCategory).map(([category, count]) => <tr key={category}><th scope="row">{category}</th><td>{String(count)}</td></tr>)}</tbody></table></div></div>;
}

function TopologyLens({ data }: { data: Record<string, unknown> }) {
  const nodes = Array.isArray(data.nodes) ? data.nodes as Record<string, unknown>[] : [];
  const edges = Array.isArray(data.edges) ? data.edges as Record<string, unknown>[] : [];
  return <div className="lens-data"><div className="lens-metrics"><span><strong>{nodes.length}</strong> nodes</span><span><strong>{edges.length}</strong> directory links</span></div><div className="dependency-edge-list">{edges.slice(0, 200).map((edge, index) => <div className="dependency-edge" key={`${String(edge.source)}:${String(edge.target)}:${index}`}><span className="mono">{String(edge.source).replace('file:', '')}</span><span aria-hidden="true">→</span><span className="mono">{String(edge.target).replace('directory:', '')}</span><small>directory membership</small></div>)}</div>{edges.length > 200 && <p className="availability-note">Showing the first 200 topology links.</p>}</div>;
}

function FindingsPanel({
  findings,
  pendingFindingId,
  error,
  onUpdateFinding,
  onSelectEvidence,
}: {
  findings: PersistedReview['findings'];
  pendingFindingId: string | null;
  error: string | null;
  onUpdateFinding: (findingId: string, status: PersistedFinding['status'], reason?: string) => void;
  onSelectEvidence: (path: string | null, line: number | null) => void;
}) {
  const [dismissTarget, setDismissTarget] = useState<string | null>(null);
  const [dismissReason, setDismissReason] = useState('');
  return <div className="pr-findings">{error && <p className="error-banner" role="alert">{error}</p>}{findings.length === 0 && <div className="empty-state">No findings match the selected file.</div>}{findings.map((finding) => {
    const payload = findingPayload(finding);
    const path = typeof payload.path === 'string' ? payload.path : null;
    const line = typeof payload.line === 'number' ? payload.line : null;
    const impact = typeof payload.impact === 'string' ? payload.impact : null;
    const recommendation = typeof payload.recommendation === 'string' ? payload.recommendation : null;
    return <article className="finding-card" key={finding.id}>
      <div className="finding-card__top"><span className={`severity severity--${payload.severity ?? 'info'}`}>{String(payload.severity ?? 'info')}</span><span className="mono">{String(payload.category ?? 'review')}</span></div>
      <h3>{String(payload.title ?? 'Finding')}</h3>
      {(path || line) && <button type="button" className="finding-card__location mono" onClick={() => onSelectEvidence(path, line)}>{path ?? 'Review'}{line ? `:${line}` : ''}</button>}
      <p>{String(payload.explanation ?? 'Review the linked evidence.')}</p>
      {impact && <p><strong>Impact:</strong> {impact}</p>}
      {recommendation && <p><strong>Recommendation:</strong> {recommendation}</p>}
      <div className="finding-card__footer"><small>{finding.status} · {String(payload.confidence ?? 'unknown')}</small><div className="finding-card__actions">
        {finding.status === 'dismissed' || finding.status === 'resolved'
          ? <button type="button" className="button button--small" disabled={pendingFindingId === finding.id} onClick={() => onUpdateFinding(finding.id, 'reopened')}>Reopen</button>
          : <><button type="button" className="button button--small" disabled={pendingFindingId === finding.id} onClick={() => onUpdateFinding(finding.id, 'resolved')}>Resolve</button><button type="button" className="button button--small" disabled={pendingFindingId === finding.id} onClick={() => { setDismissTarget(finding.id); setDismissReason(''); }}>Dismiss</button></>}
      </div></div>
    </article>;
  })}{dismissTarget && <div className="dialog-backdrop" role="presentation"><section className="quick-dialog" role="dialog" aria-modal="true" aria-labelledby="dismiss-finding-title"><h2 id="dismiss-finding-title">Dismiss finding</h2><p>Record why this finding is not actionable for the current review.</p><label className="action-input"><span>Reason</span><textarea autoFocus value={dismissReason} onChange={(event) => setDismissReason(event.target.value)} /></label><div className="dialog-actions"><button className="button" onClick={() => setDismissTarget(null)}>Cancel</button><button className="button button--primary" disabled={!dismissReason.trim() || pendingFindingId === dismissTarget} onClick={() => { onUpdateFinding(dismissTarget, 'dismissed', dismissReason.trim()); setDismissTarget(null); }}>Dismiss finding</button></div></section></div>}</div>;
}

function SummaryPanel({ summaryMarkdown, comments, saveState, onChange, onAddComment, onCommentChange }: { summaryMarkdown: string; comments: ReviewCommentDraft[]; saveState: string; onChange: (value: string) => void; onAddComment: () => void; onCommentChange: (id: string, body: string) => void }) {
  return <div className="authoring-panel"><div className="panel-heading"><h2>Local review summary</h2><span className="save-indicator"><Save aria-hidden="true" />{saveState}</span></div><textarea aria-label="Local review summary" className="pr-summary-editor" onChange={(event) => onChange(event.target.value)} placeholder="Write the review summary…" value={summaryMarkdown} /><div className="panel-heading"><h3>Comment drafts</h3><button className="button button--small" onClick={onAddComment}>Add anchored draft</button></div>{comments.map((comment) => <label className="comment-draft" key={comment.id}><span className="mono">{comment.path ?? 'Review'}:{comment.line ?? '—'}</span><textarea aria-label={`Comment draft at ${comment.path ?? 'review'}`} onChange={(event) => onCommentChange(comment.id, event.target.value)} placeholder="Draft a local comment…" value={comment.body} /></label>)}</div>;
}

function ChecklistPanel({ checklist, onToggle }: { checklist: ReviewChecklistItem[]; onToggle: (id: string) => void }) {
  return <div className="checklist-panel"><div className="panel-heading"><h2>Review checklist</h2><span>{checklist.filter((item) => item.checked).length}/{checklist.length}</span></div>{checklist.map((item) => <label className="checklist-row" key={item.id}><input checked={item.checked} onChange={() => onToggle(item.id)} type="checkbox" /><span>{item.checked ? <Check aria-hidden="true" /> : null}{item.label}</span></label>)}</div>;
}

function ProvenancePanel({ review, comparison }: { review: PersistedReview; comparison: ReviewComparison | null }) {
  return <dl className="provenance-list"><div><dt>Review ID</dt><dd className="mono">{review.id}</dd></div><div><dt>Action</dt><dd className="mono">{review.actionId}</dd></div><div><dt>Base revision</dt><dd className="mono">{review.baseRevision}</dd></div><div><dt>Head revision</dt><dd className="mono">{review.headRevision}</dd></div><div><dt>Worktree digest</dt><dd className="mono">{review.worktreeDigest}</dd></div><div><dt>Created</dt><dd>{new Date(review.createdAt).toLocaleString()}</dd></div>{comparison?.previousReviewId && <div><dt>Compared with</dt><dd className="mono">{comparison.previousReviewId}</dd></div>}</dl>;
}
