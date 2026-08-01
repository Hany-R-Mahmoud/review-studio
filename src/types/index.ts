export type ActionReadWriteClass = 'read_only' | 'external_write' | 'local_write';

export type JobStatus =
  | 'queued'
  | 'running'
  | 'succeeded'
  | 'failed'
  | 'cancelled'
  | 'blocked'
  | 'unknown'
  | 'stale';

export type HandlerAvailability = 'ready' | 'missing_prereq' | 'unconfigured_live';

export interface Workspace {
  id: string;
  pathHash: string;
  displayPath: string;
  repositoryRoot: string;
  repositoryName: string;
  branch: string;
  revision: string;
  shortRevision: string;
  dirty: boolean;
  worktreeDigest: string;
  isGit: boolean;
  lastOpened: string;
  manifests: string[];
  handlerAvailability: Record<string, HandlerAvailability>;
}

export interface ActionDefinition {
  id: string;
  moduleId: string;
  packName: string;
  lane: 'change_intelligence' | 'quality_evidence' | 'maintainability' | 'protection_ops' | 'readiness';
  title: string;
  purpose: string;
  scope: string;
  readWriteClass: ActionReadWriteClass;
  prerequisites: string[];
  expectedOutputs: string[];
  handlerAvailable: boolean;
  handlerStatus: HandlerAvailability;
  defaultOptions: Record<string, unknown>;
  optionsSchema?: Record<string, unknown>;
}

export interface Job {
  id: string;
  workspaceId: string;
  actionId: string;
  predecessorId?: string;
  idempotencyKey?: string;
  status: JobStatus;
  progress: number;
  phase: string;
  input: Record<string, unknown>;
  repositoryState: {
    branch: string;
    revision: string;
    dirty: boolean;
    worktreeDigest: string;
  };
  handlerVersion: string;
  queuedAt: string;
  startedAt?: string;
  finishedAt?: string;
  exitCode?: number;
  errorCode?: string;
  errorMessage?: string;
  summary?: Record<string, unknown>;
  outputTruncated?: boolean;
}

export interface JobEvent {
  jobId: string;
  sequence: number;
  timestamp: string;
  type: 'progress' | 'stdout' | 'stderr' | 'warning' | 'finding' | 'artifact' | 'status' | 'heartbeat';
  level: 'debug' | 'info' | 'warning' | 'error';
  progress?: number;
  message: string;
  data?: Record<string, unknown>;
}

export interface Finding {
  id: string;
  jobId: string;
  key: string;
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info';
  category: string;
  title: string;
  explanation: string;
  evidence: {
    file?: string;
    line?: number;
    endLine?: number;
    codeSnippet?: string;
    hunk?: string;
    symbol?: string;
    [key: string]: unknown;
  };
  confidence: 'verified' | 'inferred' | 'unknown';
  verificationState: 'verified' | 'unverified' | 'dismissed';
  impact: string;
  recommendation: string;
  provenance: {
    tool: string;
    ruleId?: string;
  };
  status: 'open' | 'resolved' | 'dismissed';
}

export type VisualizationKind =
  | 'diff'
  | 'heatmap'
  | 'dependency_graph'
  | 'related_code_graph'
  | 'coverage_overlay'
  | 'treemap'
  | 'security_map'
  | 'timeline'
  | 'table'
  | 'metrics';

export interface VisualizationData {
  id: string;
  jobId: string;
  kind: VisualizationKind;
  title: string;
  schemaVersion: number;
  data: Record<string, unknown>;
  sourceFindingIds?: string[];
  generatedAt: string;
}

export interface Artifact {
  id: string;
  jobId: string;
  name: string;
  mediaType: string;
  format: 'json' | 'markdown' | 'html';
  sizeBytes: number;
  sha256: string;
  storagePath: string;
  provenance: string;
  incomplete: boolean;
  createdAt: string;
}

export interface CommentDraft {
  id: string;
  sessionRef: string;
  targetPath: string;
  side: 'LEFT' | 'RIGHT';
  line: number;
  endLine?: number;
  body: string;
  sourceFindingId?: string;
  verificationState: 'verified' | 'unverified';
  selected: boolean;
  status: 'draft' | 'submitted' | 'outdated';
  remoteId?: string;
  createdAt: string;
  updatedAt: string;
}

export interface ReviewSession {
  id: string;
  workspaceId: string;
  sourceKind: 'local_git' | 'github_pr';
  sourceReference: string;
  baseBranch: string;
  headBranch: string;
  baseRevision: string;
  headRevision: string;
  riskFactors: Array<{ name: string; level: 'low' | 'medium' | 'high'; description: string }>;
  summaryDraft: string;
  checklist: Array<{ id: string; label: string; completed: boolean; required: boolean }>;
  comments: CommentDraft[];
  status: 'active' | 'submitted' | 'archived';
  createdAt: string;
  updatedAt: string;
}

export interface ReviewSubmissionPreview {
  repositoryOwner: string;
  repositoryName: string;
  prNumber: number;
  baseRevision: string;
  headRevision: string;
  event: 'COMMENT' | 'REQUEST_CHANGES' | 'APPROVE';
  selectedCommentsCount: number;
  comments: CommentDraft[];
  summary: string;
  credentialSource: string;
  adapterConfigured: boolean;
}

export interface VerificationReceipt {
  id: string;
  workspaceId: string;
  repositoryState: Record<string, unknown>;
  selectedChecks: string[];
  status: 'passed' | 'failed' | 'gaps_found';
  gaps: string[];
  reportArtifactId?: string;
  createdAt: string;
}

export interface ReleaseEvaluation {
  id: string;
  workspaceId: string;
  policyDigest: string;
  repositoryState: Record<string, unknown>;
  overallStatus: 'ready' | 'blocked' | 'unknown';
  gates: Array<{ name: string; passed: boolean; details: string }>;
  gaps: string[];
  createdAt: string;
}

export type ProviderStatus = 'not_configured' | 'checking' | 'connected' | 'invalid_key' | 'endpoint_unreachable' | 'model_unavailable' | 'protocol_incompatible' | 'rate_limited';

export interface ProviderConfig {
  id: string;
  kind: 'openai' | 'anthropic' | 'openai_compatible';
  endpoint: string;
  model: string;
  status: ProviderStatus;
  isDefault: boolean;
  hasCredential: boolean;
  validatedAt?: string;
  statusMessage?: string;
}

export interface Settings {
  storagePath: string;
  concurrencyLimit: number;
  defaultProviderId?: string;
  providers: ProviderConfig[];
  aiDailyCallLimit: number;
  aiFallbackEnabled: boolean;
  aiUsageSummary: {
    calls: number;
    succeeded: number;
    failed: number;
    cacheHits: number;
    estimatedInputTokens: number;
    estimatedOutputTokens: number;
    lastUsedAt?: string;
  };
}

export interface AIContextPreview {
  actionId: string;
  contextDigest: string;
  files: string[];
  categories: string[];
  byteCount: number;
  characterCount: number;
  estimatedInputTokens: number;
  redactionCount: number;
  truncated: boolean;
  providerId?: string;
  providerKind?: ProviderConfig['kind'];
  model?: string;
  endpointHost?: string;
  privacyBoundary: string;
}

export interface AIUsageRecord {
  id: string;
  jobId: string;
  actionId: string;
  providerId: string;
  providerKind: ProviderConfig['kind'];
  model: string;
  endpointHost: string;
  startedAt: string;
  finishedAt: string;
  status: 'succeeded' | 'failed' | 'cache_hit' | 'budget_blocked';
  latencyMs: number;
  contextDigest: string;
  contextFiles: number;
  contextBytes: number;
  estimatedInputTokens: number;
  estimatedOutputTokens: number;
  tokenCountEstimated: boolean;
  fallbackAttempt: number;
  errorCode?: string;
}

export interface PersistedFinding {
  id: string;
  reviewId: string;
  payload: Record<string, unknown>;
  status: 'open' | 'dismissed' | 'resolved' | 'reopened';
  reason?: string;
}

export interface PersistedReview {
  id: string;
  jobId: string;
  workspaceId: string;
  actionId: string;
  baseRevision: string;
  headRevision: string;
  worktreeDigest: string;
  stale: boolean;
  createdAt: string;
  summary: Record<string, unknown>;
  findings: PersistedFinding[];
}

export interface APIErrorResponse {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
    retryable?: boolean;
    correlationId: string;
  };
}
