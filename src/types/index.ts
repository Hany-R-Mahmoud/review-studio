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
  defaultBaseBranch?: string;
  changedFileCount: number;
}

export interface ActionInputField {
  key: string;
  type: 'string' | 'integer' | 'boolean';
  label: string;
  required?: boolean;
  default?: unknown;
  minimum?: number;
  placeholder?: string;
  help?: string;
}

export interface ActionConfirmation {
  required: boolean;
  kind: 'fixed_command';
  previewEndpoint: string;
}

export interface ActionPreview {
  actionId: string;
  commands: string[][];
  sources: string[];
  sideEffects: string[];
  timeoutSeconds: number;
  worktreeDigest: string;
  confirmationDigest: string;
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
  availabilityReason?: string;
  inputFields?: ActionInputField[];
  confirmation?: ActionConfirmation;
  aiSupported?: boolean;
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

export interface JobPage {
  items: Job[];
  nextCursor?: string;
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
  validationHint?: string;
  provenance: {
    tool: string;
    ruleId?: string;
  };
  status: 'open' | 'resolved' | 'dismissed';
}

export type VisualizationKind =
  | 'diff'
  | 'change_topology'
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

export interface ChangeTopologyNode {
  id: string;
  label: string;
  kind: 'file' | 'directory';
  path?: string | null;
  weight: number;
  additions: number;
  deletions: number;
}

export interface ChangeTopologyEdge {
  source: string;
  target: string;
  kind: 'directory_membership';
  weight: number;
}

export interface ChangeTopologyVisualization {
  id: string;
  title: string;
  kind: 'change_topology';
  schemaVersion: number;
  description: string;
  nodes: ChangeTopologyNode[];
  edges: ChangeTopologyEdge[];
  truncated: boolean;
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
  authMode: 'api_key' | 'none';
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

export interface AIUsagePage {
  items: AIUsageRecord[];
  nextCursor?: string;
}

export interface PersistedFinding {
  id: string;
  reviewId: string;
  payload: Record<string, unknown>;
  status: 'open' | 'dismissed' | 'resolved' | 'reopened';
  reason?: string;
}

export interface ReviewDiffLine {
  kind: 'context' | 'added' | 'removed';
  content: string;
  oldLine?: number | null;
  newLine?: number | null;
}

export interface ReviewDiffHunk {
  id: string;
  path: string;
  oldStart: number;
  oldLines: number;
  newStart: number;
  newLines: number;
  header: string;
  lines: ReviewDiffLine[];
}

export interface ChangedReviewFile {
  path: string;
  status: 'added' | 'modified' | 'deleted' | 'renamed' | 'unknown';
  additions: number;
  deletions: number;
  binary: boolean;
  truncated: boolean;
  hunks: ReviewDiffHunk[];
}

export interface ReviewDependencyGraph {
  schemaVersion: number;
  nodes: Array<{
    id: string;
    path: string;
    language: 'python' | 'javascript' | 'typescript';
    changed: boolean;
  }>;
  edges: Array<{
    source: string;
    target: string;
    specifier: string;
    kind: 'import' | 're_export' | 'require';
    language: 'python' | 'javascript' | 'typescript';
    line?: number | null;
    confidence: 'verified' | 'inferred';
  }>;
  unresolvedSpecifiers: string[];
  unsupportedFiles: string[];
  truncated: boolean;
}

export interface ReviewCoverageOverlay {
  schemaVersion: number;
  reportPath: string;
  revision: string;
  worktreeDigest: string;
  lines: Array<{ path: string; line: number; hits: number; changed: boolean }>;
  executableLines: number;
  coveredLines: number;
  changedLines: number;
  changedLinesCovered: number;
  truncated: boolean;
}

export interface ReviewContext {
  source: 'local' | 'github';
  comparisonMode: 'base_branch' | 'staged' | 'unstaged' | 'commit_range' | 'github_pr';
  title?: string | null;
  prNumber?: number | null;
  url?: string | null;
  state?: string | null;
  baseRef?: string | null;
  headRef?: string | null;
  baseRevision: string;
  headRevision: string;
  additions: number;
  deletions: number;
  changedFileCount: number;
  truncated: boolean;
}

export interface ReviewLens {
  id: string;
  kind: string;
  title: string;
  state: 'ready' | 'partial' | 'blocked' | 'unavailable';
  description: string;
  data: Record<string, unknown>;
  provenanceSources: string[];
  sourceFindingIds: string[];
  truncated: boolean;
  reason?: string | null;
}

export interface ReviewChecklistItem {
  id: string;
  label: string;
  checked: boolean;
  sourceFindingIds: string[];
}

export interface ReviewCommentDraft {
  id: string;
  body: string;
  path?: string | null;
  line?: number | null;
  endLine?: number | null;
  hunkId?: string | null;
  findingId?: string | null;
  stale: boolean;
}

export interface ReviewDraft {
  reviewId: string;
  version: number;
  summaryMarkdown: string;
  checklist: ReviewChecklistItem[];
  comments: ReviewCommentDraft[];
  updatedAt: string;
}

export type ReviewExportVariant = 'human' | 'evidence';

export interface ReviewComparison {
  reviewId: string;
  previousReviewId?: string | null;
  newFindingIds: string[];
  fixedFindingIds: string[];
  persistentFindingIds: string[];
  reopenedFindingIds: string[];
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
  schemaVersion: number;
  context?: ReviewContext | null;
  files: ChangedReviewFile[];
  lenses: ReviewLens[];
  draft?: ReviewDraft | null;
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
