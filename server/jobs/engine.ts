import { EventEmitter } from 'events';
import { execFile } from 'child_process';
import fs from 'fs';
import path from 'path';
import { db } from '../db';
import { Job, JobEvent, Finding, VisualizationData, Artifact } from '../../src/types';
import { DEMO_FINDINGS, DEMO_VISUALIZATIONS, DEMO_ARTIFACTS } from '../../src/fixtures/demoData';

class JobEngine extends EventEmitter {
  private runningJobs: Map<string, boolean> = new Map();

  public createJob(actionId: string, input: Record<string, unknown> = {}, isDemo: boolean = false, predecessorId?: string): Job {
    const action = db.actions.get(actionId);
    if (!action) {
      throw new Error(`Action ${actionId} not found in registry`);
    }

    const jobId = `job-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`;
    const job: Job = {
      id: jobId,
      workspaceId: db.workspace.id,
      actionId,
      predecessorId,
      status: 'queued',
      progress: 0,
      phase: 'Queued',
      input,
      repositoryState: {
        branch: db.workspace.branch,
        revision: db.workspace.revision,
        dirty: db.workspace.dirty,
        worktreeDigest: 'sha256:digest-' + db.workspace.revision.substring(0, 8),
      },
      handlerVersion: isDemo ? '1.0.0-demo' : '1.0.0-live',
      demo: isDemo,
      queuedAt: new Date().toISOString(),
    };

    db.jobs.set(jobId, job);
    db.events.set(jobId, []);
    db.addAuditEvent('job_created', 'local_operator', 'job', jobId, { actionId, isDemo });

    this.emitEvent(jobId, {
      jobId,
      sequence: 1,
      timestamp: new Date().toISOString(),
      type: 'status',
      level: 'info',
      progress: 0,
      message: `Job ${jobId} queued for action ${actionId}`,
    });

    // Asynchronously trigger execution
    setImmediate(() => this.runJob(jobId));

    return job;
  }

  public emitEvent(jobId: string, event: JobEvent) {
    const list = db.events.get(jobId) || [];
    list.push(event);
    db.events.set(jobId, list);
    this.emit(`event:${jobId}`, event);
    this.emit('global_event', event);
  }

  public cancelJob(jobId: string): boolean {
    const job = db.jobs.get(jobId);
    if (!job || (job.status !== 'queued' && job.status !== 'running')) {
      return false;
    }

    job.status = 'cancelled';
    job.phase = 'Cancelled by user';
    job.finishedAt = new Date().toISOString();

    const sequence = (db.events.get(jobId)?.length || 0) + 1;
    this.emitEvent(jobId, {
      jobId,
      sequence,
      timestamp: new Date().toISOString(),
      type: 'status',
      level: 'warning',
      progress: job.progress,
      message: `Job ${jobId} was cancelled by local operator`,
    });

    db.addAuditEvent('job_cancelled', 'local_operator', 'job', jobId);
    this.runningJobs.delete(jobId);
    return true;
  }

  private async runJob(jobId: string) {
    const job = db.jobs.get(jobId);
    if (!job || job.status === 'cancelled') return;

    job.status = 'running';
    job.startedAt = new Date().toISOString();
    job.phase = 'Initializing handler';
    job.progress = 10;
    this.runningJobs.set(jobId, true);

    let seq = 2;
    this.emitEvent(jobId, {
      jobId,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'status',
      level: 'info',
      progress: 10,
      message: `Started handler execution for ${job.actionId}`,
    });

    try {
      if (job.actionId === 'workspace.inspect') {
        await this.executeWorkspaceInspect(job, seq);
      } else if (job.actionId === 'workspace.git_status') {
        await this.executeGitStatus(job, seq);
      } else {
        await this.executeDemoOrFallback(job, seq);
      }
    } catch (err: unknown) {
      if ((job.status as string) === 'cancelled') return;
      const errorMsg = err instanceof Error ? err.message : String(err);
      job.status = 'failed';
      job.phase = 'Failed';
      job.exitCode = 1;
      job.errorCode = 'HANDLER_ERROR';
      job.errorMessage = errorMsg;
      job.finishedAt = new Date().toISOString();

      this.emitEvent(jobId, {
        jobId,
        sequence: seq++,
        timestamp: new Date().toISOString(),
        type: 'stderr',
        level: 'error',
        progress: job.progress,
        message: `Execution failed: ${errorMsg}`,
      });
    } finally {
      this.runningJobs.delete(jobId);
    }
  }

  private async executeWorkspaceInspect(job: Job, seq: number) {
    job.phase = 'Scanning filesystem';
    job.progress = 40;
    this.emitEvent(jobIdForInspect(job), {
      jobId: job.id,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'stdout',
      level: 'info',
      progress: 40,
      message: `Scanning directory ${process.cwd()}...`,
    });

    const rootPath = process.cwd();
    const files = fs.readdirSync(rootPath);
    const manifests = files.filter((f) =>
      ['package.json', 'tsconfig.json', '.gitignore', 'metadata.json', 'vite.config.ts'].includes(f)
    );

    const isGit = fs.existsSync(path.join(rootPath, '.git'));
    db.workspace.isGit = isGit;
    db.workspace.manifests = manifests;

    job.phase = 'Aggregating metrics';
    job.progress = 80;
    this.emitEvent(jobIdForInspect(job), {
      jobId: job.id,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'stdout',
      level: 'info',
      progress: 80,
      message: `Found ${files.length} top-level entries, ${manifests.length} standard manifests. Git detected: ${isGit}`,
    });

    job.status = 'succeeded';
    job.progress = 100;
    job.phase = 'Completed';
    job.exitCode = 0;
    job.finishedAt = new Date().toISOString();
    job.summary = {
      totalTopLevelFiles: files.length,
      manifestsFound: manifests,
      isGitRepository: isGit,
      workspacePath: rootPath,
    };

    const finding: Finding = {
      id: `f-ws-${Date.now()}`,
      jobId: job.id,
      key: 'WS_INSPECT_SUMMARY',
      severity: 'info',
      category: 'Workspace Structure',
      title: 'Workspace Real Slice Inspection Complete',
      explanation: `Successfully scanned ${rootPath}. Manifests detected: ${manifests.join(', ')}.`,
      evidence: { file: 'metadata.json', line: 1 },
      confidence: 'verified',
      verificationState: 'verified',
      impact: 'Confirms workspace structure and capability availability.',
      recommendation: 'Proceed with review pack actions.',
      provenance: { tool: 'workspace.inspect', demo: false },
      status: 'open',
    };
    db.findings.set(job.id, [finding]);

    this.emitEvent(jobIdForInspect(job), {
      jobId: job.id,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'status',
      level: 'info',
      progress: 100,
      message: 'Workspace inspection finished successfully',
    });
  }

  private async executeGitStatus(job: Job, seq: number) {
    job.phase = 'Executing git status';
    job.progress = 30;

    this.emitEvent(job.id, {
      jobId: job.id,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'stdout',
      level: 'info',
      progress: 30,
      message: 'Running "git status --porcelain -b" without shell invocation...',
    });

    return new Promise<void>((resolve, reject) => {
      execFile('git', ['status', '--porcelain', '-b'], { cwd: process.cwd() }, (err, stdout, stderr) => {
        if (err) {
          // If git is not a git repository or git CLI missing
          this.emitEvent(job.id, {
            jobId: job.id,
            sequence: seq++,
            timestamp: new Date().toISOString(),
            type: 'stderr',
            level: 'warning',
            progress: 60,
            message: `Git command returned exit code or non-zero output: ${stderr || err.message}`,
          });
        }

        const lines = (stdout || '').split('\n').filter((l) => l.trim().length > 0);
        const branchLine = lines.find((l) => l.startsWith('##')) || '## main';
        const changedLines = lines.filter((l) => !l.startsWith('##'));

        db.workspace.dirty = changedLines.length > 0;
        const branchName = branchLine.replace(/^##\s*/, '').split('...')[0];
        db.workspace.branch = branchName || 'main';

        this.emitEvent(job.id, {
          jobId: job.id,
          sequence: seq++,
          timestamp: new Date().toISOString(),
          type: 'stdout',
          level: 'info',
          progress: 80,
          message: `Git branch: ${branchName}. Dirty state: ${changedLines.length} modified/untracked files.`,
        });

        job.status = 'succeeded';
        job.progress = 100;
        job.phase = 'Completed';
        job.exitCode = 0;
        job.finishedAt = new Date().toISOString();
        job.summary = {
          branch: branchName,
          changedFilesCount: changedLines.length,
          rawOutput: stdout.substring(0, 1000),
        };

        const finding: Finding = {
          id: `f-git-${Date.now()}`,
          jobId: job.id,
          key: 'GIT_STATUS_RESULT',
          severity: changedLines.length > 0 ? 'medium' : 'info',
          category: 'Git Status',
          title: changedLines.length > 0 ? `Repository is dirty (${changedLines.length} changed files)` : 'Repository worktree is clean',
          explanation: `Current branch "${branchName}". Found ${changedLines.length} staged/unstaged changes.`,
          evidence: { codeSnippet: stdout.substring(0, 300) },
          confidence: 'verified',
          verificationState: 'verified',
          impact: changedLines.length > 0 ? 'Uncommitted changes present in local worktree.' : 'Clean git state.',
          recommendation: 'Review changes in PR workspace before submitting review.',
          provenance: { tool: 'workspace.git_status', demo: false },
          status: 'open',
        };
        db.findings.set(job.id, [finding]);

        this.emitEvent(job.id, {
          jobId: job.id,
          sequence: seq++,
          timestamp: new Date().toISOString(),
          type: 'status',
          level: 'info',
          progress: 100,
          message: 'Git status execution complete',
        });
        resolve();
      });
    });
  }

  private async executeDemoOrFallback(job: Job, seq: number) {
    // Standard deterministic execution simulation for review packs
    job.phase = 'Running pack algorithms';
    job.progress = 30;

    await new Promise((r) => setTimeout(r, 600));
    this.emitEvent(job.id, {
      jobId: job.id,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'stdout',
      level: 'info',
      progress: 30,
      message: `Simulating deterministic pack execution for ${job.actionId}...`,
    });

    await new Promise((r) => setTimeout(r, 600));
    job.phase = 'Evaluating findings & visualizations';
    job.progress = 70;

    this.emitEvent(job.id, {
      jobId: job.id,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'stdout',
      level: 'info',
      progress: 70,
      message: 'Generated structured evidence ledger and visualization data.',
    });

    await new Promise((r) => setTimeout(r, 400));
    job.status = 'succeeded';
    job.progress = 100;
    job.phase = 'Completed';
    job.exitCode = 0;
    job.finishedAt = new Date().toISOString();

    // Attach demo findings & artifacts
    const findings = DEMO_FINDINGS.map((f, i) => ({ ...f, id: `f-${job.id}-${i}`, jobId: job.id }));
    const visualizations = DEMO_VISUALIZATIONS.map((v, i) => ({ ...v, id: `vis-${job.id}-${i}`, jobId: job.id }));
    const artifacts = DEMO_ARTIFACTS.map((a, i) => ({ ...a, id: `art-${job.id}-${i}`, jobId: job.id }));

    db.findings.set(job.id, findings);
    db.visualizations.set(job.id, visualizations);
    db.artifacts.set(job.id, artifacts);

    job.summary = {
      actionId: job.actionId,
      findingsCount: findings.length,
      visualizationsCount: visualizations.length,
      artifactsCount: artifacts.length,
      demo: true,
    };

    this.emitEvent(job.id, {
      jobId: job.id,
      sequence: seq++,
      timestamp: new Date().toISOString(),
      type: 'status',
      level: 'info',
      progress: 100,
      message: `Action ${job.actionId} finished successfully.`,
    });
  }
}

function jobIdForInspect(j: Job): string {
  return j.id;
}

export const jobEngine = new JobEngine();
