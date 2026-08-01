import fs from 'fs';
import path from 'path';
import {
  Workspace,
  ActionDefinition,
  Job,
  JobEvent,
  Finding,
  VisualizationData,
  Artifact,
  ReviewSession,
  CommentDraft,
  VerificationReceipt,
  ReleaseEvaluation,
  Settings,
} from '../src/types';
import {
  DEMO_WORKSPACE,
  DEMO_ACTIONS,
  DEMO_JOBS,
  DEMO_FINDINGS,
  DEMO_VISUALIZATIONS,
  DEMO_ARTIFACTS,
  DEMO_REVIEW_SESSION,
  DEMO_SETTINGS,
  DEMO_VERIFICATION_RECEIPT,
  DEMO_RELEASE_EVALUATION,
} from '../src/fixtures/demoData';

export interface AuditEvent {
  id: string;
  eventType: string;
  actorClass: string;
  targetType: string;
  targetId: string;
  metadata: Record<string, unknown>;
  timestamp: string;
}

class RepoDeckDb {
  public workspace: Workspace = { ...DEMO_WORKSPACE };
  public actions: Map<string, ActionDefinition> = new Map();
  public jobs: Map<string, Job> = new Map();
  public events: Map<string, JobEvent[]> = new Map();
  public findings: Map<string, Finding[]> = new Map(); // jobId -> findings
  public visualizations: Map<string, VisualizationData[]> = new Map(); // jobId -> visualizations
  public artifacts: Map<string, Artifact[]> = new Map(); // jobId -> artifacts
  public reviewSessions: Map<string, ReviewSession> = new Map();
  public verificationReceipts: VerificationReceipt[] = [];
  public releaseEvaluations: ReleaseEvaluation[] = [];
  public settings: Settings = { ...DEMO_SETTINGS };
  public auditEvents: AuditEvent[] = [];

  constructor() {
    this.seedDefaults();
  }

  private seedDefaults() {
    DEMO_ACTIONS.forEach((a) => this.actions.set(a.id, { ...a }));
    DEMO_JOBS.forEach((j) => this.jobs.set(j.id, { ...j }));

    this.findings.set('job-demo-pr-01', DEMO_FINDINGS);
    this.visualizations.set('job-demo-pr-01', DEMO_VISUALIZATIONS);
    this.artifacts.set('job-demo-pr-01', DEMO_ARTIFACTS);

    this.reviewSessions.set(DEMO_REVIEW_SESSION.id, { ...DEMO_REVIEW_SESSION });
    this.verificationReceipts.push({ ...DEMO_VERIFICATION_RECEIPT });
    this.releaseEvaluations.push({ ...DEMO_RELEASE_EVALUATION });

    // Seed events for job-demo-pr-01
    this.events.set('job-demo-pr-01', [
      { jobId: 'job-demo-pr-01', sequence: 1, timestamp: new Date(Date.now() - 3598000).toISOString(), type: 'status', level: 'info', progress: 0, message: 'Job queued' },
      { jobId: 'job-demo-pr-01', sequence: 2, timestamp: new Date(Date.now() - 3597000).toISOString(), type: 'status', level: 'info', progress: 10, message: 'Analyzing local diff against target branch main' },
      { jobId: 'job-demo-pr-01', sequence: 3, timestamp: new Date(Date.now() - 3595000).toISOString(), type: 'stdout', level: 'info', progress: 30, message: 'Inspecting 20 modified files in src/payment...' },
      { jobId: 'job-demo-pr-01', sequence: 4, timestamp: new Date(Date.now() - 3594000).toISOString(), type: 'warning', level: 'warning', progress: 50, message: 'Warning: 14 lines in src/payment/webhook.ts missing unit coverage' },
      { jobId: 'job-demo-pr-01', sequence: 5, timestamp: new Date(Date.now() - 3592000).toISOString(), type: 'finding', level: 'info', progress: 80, message: 'Generated 5 structured risk findings' },
      { jobId: 'job-demo-pr-01', sequence: 6, timestamp: new Date(Date.now() - 3590000).toISOString(), type: 'status', level: 'info', progress: 100, message: 'Job finished successfully' },
    ]);
  }

  public resetToDemo() {
    this.jobs.clear();
    this.events.clear();
    this.findings.clear();
    this.visualizations.clear();
    this.artifacts.clear();
    this.reviewSessions.clear();
    this.verificationReceipts = [];
    this.releaseEvaluations = [];
    this.auditEvents = [];
    this.seedDefaults();
  }

  public addAuditEvent(type: string, actor: string, targetType: string, targetId: string, metadata: Record<string, unknown> = {}) {
    const evt: AuditEvent = {
      id: `audit-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`,
      eventType: type,
      actorClass: actor,
      targetType,
      targetId,
      metadata,
      timestamp: new Date().toISOString(),
    };
    this.auditEvents.unshift(evt);
    return evt;
  }
}

export const db = new RepoDeckDb();
