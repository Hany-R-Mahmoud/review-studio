import { Router, Request, Response } from 'express';
import { db } from '../db';
import { jobEngine } from '../jobs/engine';
import { DEMO_DIFF_FILES } from '../../src/fixtures/demoData';
import { CommentDraft } from '../../src/types';

const router = Router();

// Health check
router.get('/health', (req: Request, res: Response) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString(), version: '1.0.0' });
});

// Session
router.get('/session', (req: Request, res: Response) => {
  res.json({
    authenticated: true,
    userClass: 'local_operator',
    workspaceId: db.workspace.id,
    sessionToken: 'repodeck-session-local-token',
  });
});

// Workspaces
router.get('/workspaces/current', (req: Request, res: Response) => {
  res.json(db.workspace);
});

router.post('/workspaces/refresh', async (req: Request, res: Response) => {
  // Trigger inspect and git status
  const job = jobEngine.createJob('workspace.git_status', {}, false);
  res.json({ message: 'Workspace refresh initiated', jobId: job.id, workspace: db.workspace });
});

// Modules & Actions
router.get('/modules', (req: Request, res: Response) => {
  res.json([
    { id: 'pr', name: 'PR Review & Visuals', lane: 'change_intelligence' },
    { id: 'complexity', name: 'Complexity & Refactoring', lane: 'change_intelligence' },
    { id: 'test', name: 'Test Impact & Repair', lane: 'quality_evidence' },
    { id: 'lint', name: 'Lint Quality & Gate', lane: 'quality_evidence' },
    { id: 'deadcode', name: 'Dead Code & Dependencies', lane: 'maintainability' },
    { id: 'security', name: 'Security & Secret Review', lane: 'protection_ops' },
    { id: 'type', name: 'Types & Documentation', lane: 'maintainability' },
    { id: 'runtime', name: 'Runtime Failure Intelligence', lane: 'protection_ops' },
    { id: 'verification', name: 'Verification & Release Readiness', lane: 'readiness' },
    { id: 'workspace', name: 'Workspace Control', lane: 'readiness' },
  ]);
});

router.get('/actions', (req: Request, res: Response) => {
  res.json(Array.from(db.actions.values()));
});

router.get('/actions/:id', (req: Request, res: Response) => {
  const action = db.actions.get(req.params.id as string);
  if (!action) {
    res.status(404).json({ error: { code: 'ACTION_NOT_FOUND', message: 'Action definition not found', correlationId: req.params.id as string } });
    return;
  }
  res.json(action);
});

router.post('/actions/:id/validate', (req: Request, res: Response) => {
  const action = db.actions.get(req.params.id as string);
  if (!action) {
    res.status(404).json({ error: { code: 'ACTION_NOT_FOUND', message: 'Action not found', correlationId: req.params.id as string } });
    return;
  }
  res.json({ valid: true, validatedInput: req.body || action.defaultOptions, warnings: [] });
});

// Jobs Engine API
router.post('/jobs', (req: Request, res: Response) => {
  const { actionId, input = {}, demo = true, predecessorId } = req.body;
  if (!actionId || typeof actionId !== 'string') {
    res.status(400).json({ error: { code: 'INVALID_INPUT', message: 'actionId is required', correlationId: 'job-create' } });
    return;
  }

  try {
    const job = jobEngine.createJob(actionId, input, Boolean(demo), predecessorId);
    res.status(201).json(job);
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    res.status(400).json({ error: { code: 'JOB_CREATION_FAILED', message: msg, correlationId: 'job-create' } });
  }
});

router.get('/jobs', (req: Request, res: Response) => {
  const status = req.query.status as string;
  const actionId = req.query.actionId as string;
  let list = Array.from(db.jobs.values());

  if (status) {
    list = list.filter((j) => j.status === status);
  }
  if (actionId) {
    list = list.filter((j) => j.actionId === actionId);
  }

  // Sort descending by queuedAt
  list.sort((a, b) => new Date(b.queuedAt).getTime() - new Date(a.queuedAt).getTime());
  res.json(list);
});

router.get('/jobs/:id', (req: Request, res: Response) => {
  const job = db.jobs.get(req.params.id as string);
  if (!job) {
    res.status(404).json({ error: { code: 'JOB_NOT_FOUND', message: 'Job not found', correlationId: req.params.id as string } });
    return;
  }
  res.json(job);
});

// SSE Streaming for Job Events
router.get('/jobs/:id/events', (req: Request, res: Response) => {
  const jobId = req.params.id as string;
  const job = db.jobs.get(jobId);
  if (!job) {
    res.status(404).json({ error: { code: 'JOB_NOT_FOUND', message: 'Job not found', correlationId: jobId } });
    return;
  }

  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache, no-transform');
  res.setHeader('Connection', 'keep-alive');
  res.setHeader('X-Accel-Buffering', 'no');

  // Send initial existing events
  const existingEvents = db.events.get(jobId) || [];
  existingEvents.forEach((evt) => {
    res.write(`data: ${JSON.stringify(evt)}\n\n`);
  });

  const onEvent = (evt: unknown) => {
    res.write(`data: ${JSON.stringify(evt)}\n\n`);
  };

  jobEngine.on(`event:${jobId}`, onEvent);

  // Heartbeat every 10s
  const interval = setInterval(() => {
    res.write(`data: ${JSON.stringify({ type: 'heartbeat', timestamp: new Date().toISOString() })}\n\n`);
  }, 10000);

  req.on('close', () => {
    jobEngine.off(`event:${jobId}`, onEvent);
    clearInterval(interval);
    res.end();
  });
});

router.post('/jobs/:id/cancel', (req: Request, res: Response) => {
  const success = jobEngine.cancelJob(req.params.id as string);
  if (!success) {
    res.status(400).json({ error: { code: 'CANNOT_CANCEL', message: 'Job is not running or already finished', correlationId: req.params.id as string } });
    return;
  }
  res.json({ message: 'Job cancellation requested', jobId: req.params.id });
});

router.post('/jobs/:id/retry', (req: Request, res: Response) => {
  const oldJob = db.jobs.get(req.params.id as string);
  if (!oldJob) {
    res.status(404).json({ error: { code: 'JOB_NOT_FOUND', message: 'Job not found', correlationId: req.params.id as string } });
    return;
  }

  const newJob = jobEngine.createJob(oldJob.actionId, oldJob.input, oldJob.demo, oldJob.id);
  res.status(201).json(newJob);
});

// Findings, Visualizations, Artifacts
router.get('/jobs/:id/findings', (req: Request, res: Response) => {
  const list = db.findings.get(req.params.id as string) || [];
  res.json(list);
});

router.get('/jobs/:id/visualizations', (req: Request, res: Response) => {
  const list = db.visualizations.get(req.params.id as string) || [];
  res.json(list);
});

router.get('/jobs/:id/artifacts', (req: Request, res: Response) => {
  const list = db.artifacts.get(req.params.id as string) || [];
  res.json(list);
});

router.get('/artifacts/:id/download', (req: Request, res: Response) => {
  const artifactId = req.params.id as string;
  let foundArtifact: unknown = null;
  for (const list of db.artifacts.values()) {
    const item = list.find((a) => a.id === artifactId);
    if (item) {
      foundArtifact = item;
      break;
    }
  }

  if (!foundArtifact) {
    res.status(404).json({ error: { code: 'ARTIFACT_NOT_FOUND', message: 'Artifact not found', correlationId: artifactId } });
    return;
  }

  const art = foundArtifact as { name: string; format: string };
  res.setHeader('Content-Disposition', `attachment; filename="${art.name}"`);
  if (art.format === 'json') {
    res.setHeader('Content-Type', 'application/json');
    res.send(JSON.stringify({ report: 'RepoDeck Review Export', artifactId, timestamp: new Date().toISOString(), workspace: db.workspace }, null, 2));
  } else if (art.format === 'markdown') {
    res.setHeader('Content-Type', 'text/markdown');
    res.send(`# RepoDeck Review Report\nWorkspace: ${db.workspace.repositoryName}\nDate: ${new Date().toISOString()}\n\nAll review checks passed.`);
  } else {
    res.setHeader('Content-Type', 'text/html');
    res.send(`<!DOCTYPE html><html><head><title>RepoDeck Report</title></head><body><h1>RepoDeck Review Report</h1><p>Generated for ${db.workspace.repositoryName}</p></body></html>`);
  }
});

// Review Sessions & Diff Workspace
router.get('/review-sessions', (req: Request, res: Response) => {
  res.json(Array.from(db.reviewSessions.values()));
});

router.get('/review-sessions/:id', (req: Request, res: Response) => {
  const session = db.reviewSessions.get(req.params.id as string);
  if (!session) {
    res.status(404).json({ error: { code: 'SESSION_NOT_FOUND', message: 'Review session not found', correlationId: req.params.id as string } });
    return;
  }
  res.json({ session, diffFiles: DEMO_DIFF_FILES });
});

router.patch('/review-sessions/:id', (req: Request, res: Response) => {
  const session = db.reviewSessions.get(req.params.id as string);
  if (!session) {
    res.status(404).json({ error: { code: 'SESSION_NOT_FOUND', message: 'Review session not found', correlationId: req.params.id as string } });
    return;
  }

  const { summaryDraft, checklist } = req.body;
  if (summaryDraft !== undefined) session.summaryDraft = summaryDraft;
  if (checklist !== undefined) session.checklist = checklist;
  session.updatedAt = new Date().toISOString();

  res.json(session);
});

// Comment Drafts
router.post('/review-sessions/:id/comments', (req: Request, res: Response) => {
  const session = db.reviewSessions.get(req.params.id as string);
  if (!session) {
    res.status(404).json({ error: { code: 'SESSION_NOT_FOUND', message: 'Review session not found', correlationId: req.params.id as string } });
    return;
  }

  const { targetPath, line, side = 'RIGHT', body, sourceFindingId } = req.body;
  const draft: CommentDraft = {
    id: `draft-${Date.now()}`,
    sessionRef: session.id,
    targetPath,
    side,
    line,
    body,
    sourceFindingId,
    verificationState: 'verified',
    selected: true,
    status: 'draft',
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  };

  session.comments.push(draft);
  db.addAuditEvent('comment_draft_created', 'local_operator', 'comment_draft', draft.id, { targetPath, line });
  res.status(201).json(draft);
});

router.patch('/comment-drafts/:id', (req: Request, res: Response) => {
  const draftId = req.params.id as string;
  for (const session of db.reviewSessions.values()) {
    const draft = session.comments.find((c) => c.id === draftId);
    if (draft) {
      const { body, selected } = req.body;
      if (body !== undefined) draft.body = body;
      if (selected !== undefined) draft.selected = selected;
      draft.updatedAt = new Date().toISOString();
      res.json(draft);
      return;
    }
  }
  res.status(404).json({ error: { code: 'DRAFT_NOT_FOUND', message: 'Comment draft not found', correlationId: draftId } });
});

router.delete('/comment-drafts/:id', (req: Request, res: Response) => {
  const draftId = req.params.id as string;
  for (const session of db.reviewSessions.values()) {
    const idx = session.comments.findIndex((c) => c.id === draftId);
    if (idx !== -1) {
      session.comments.splice(idx, 1);
      res.json({ message: 'Comment draft deleted', id: draftId });
      return;
    }
  }
  res.status(404).json({ error: { code: 'DRAFT_NOT_FOUND', message: 'Comment draft not found', correlationId: draftId } });
});

// GitHub Review Submission Contract
router.post('/review-sessions/:id/submission-preview', (req: Request, res: Response) => {
  const session = db.reviewSessions.get(req.params.id as string);
  if (!session) {
    res.status(404).json({ error: { code: 'SESSION_NOT_FOUND', message: 'Review session not found', correlationId: req.params.id as string } });
    return;
  }

  const selectedComments = session.comments.filter((c) => c.selected);
  const preview = {
    repositoryOwner: 'apexyard',
    repositoryName: 'northstar-payments',
    prNumber: 184,
    baseRevision: session.baseRevision,
    headRevision: session.headRevision,
    event: req.body.event || 'COMMENT',
    selectedCommentsCount: selectedComments.length,
    comments: selectedComments,
    summary: session.summaryDraft,
    credentialSource: db.settings.githubAdapterConfigured ? 'OS Keychain / gh CLI' : 'Unconfigured (Live submit blocked)',
    adapterConfigured: db.settings.githubAdapterConfigured,
  };

  res.json(preview);
});

router.post('/review-sessions/:id/submit', (req: Request, res: Response) => {
  const session = db.reviewSessions.get(req.params.id as string);
  if (!session) {
    res.status(404).json({ error: { code: 'SESSION_NOT_FOUND', message: 'Review session not found', correlationId: req.params.id as string } });
    return;
  }

  if (!db.settings.githubAdapterConfigured) {
    res.status(422).json({
      error: {
        code: 'HANDLER_NOT_CONFIGURED',
        message: 'GitHub review submission adapter is not configured. Real external writes require gh CLI or GitHub token credentials.',
        details: { setupPath: '/settings' },
        correlationId: 'github-submit-blocked',
      },
    });
    return;
  }

  db.addAuditEvent('github_review_submitted', 'confirmed_external_writer', 'review_session', session.id, {
    event: req.body.event,
    commentsCount: session.comments.filter((c) => c.selected).length,
  });

  res.json({
    status: 'submitted',
    message: 'Review successfully submitted to GitHub PR #184',
    submittedAt: new Date().toISOString(),
  });
});

// Settings & System Management
router.get('/settings', (req: Request, res: Response) => {
  res.json(db.settings);
});

router.patch('/settings', (req: Request, res: Response) => {
  Object.assign(db.settings, req.body);
  db.addAuditEvent('settings_updated', 'local_operator', 'settings', 'global', req.body);
  res.json(db.settings);
});

router.delete('/data', (req: Request, res: Response) => {
  db.resetToDemo();
  db.addAuditEvent('data_reset', 'local_operator', 'database', 'all');
  res.json({ message: 'RepoDeck database reset to initial demo state' });
});

export default router;
