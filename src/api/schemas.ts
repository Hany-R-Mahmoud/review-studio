import * as z from 'zod';

const jsonRecordSchema = z.record(z.string(), z.unknown());

const diffLineSchema = z.object({
  kind: z.enum(['context', 'added', 'removed']),
  content: z.string(),
  oldLine: z.number().int().positive().nullable().optional(),
  newLine: z.number().int().positive().nullable().optional(),
});

const diffHunkSchema = z.object({
  id: z.string(),
  path: z.string(),
  oldStart: z.number().int().nonnegative(),
  oldLines: z.number().int().nonnegative(),
  newStart: z.number().int().nonnegative(),
  newLines: z.number().int().nonnegative(),
  header: z.string(),
  lines: z.array(diffLineSchema),
});

const changedFileSchema = z.object({
  path: z.string(),
  status: z.enum(['added', 'modified', 'deleted', 'renamed', 'unknown']),
  additions: z.number().int().nonnegative(),
  deletions: z.number().int().nonnegative(),
  binary: z.boolean(),
  truncated: z.boolean(),
  hunks: z.array(diffHunkSchema),
});

const dependencyGraphSchema = z.object({
  schemaVersion: z.number().int().positive(),
  nodes: z.array(z.object({
    id: z.string(),
    path: z.string(),
    language: z.enum(['python', 'javascript', 'typescript']),
    changed: z.boolean(),
  })),
  edges: z.array(z.object({
    source: z.string(),
    target: z.string(),
    specifier: z.string(),
    kind: z.enum(['import', 're_export', 'require']),
    language: z.enum(['python', 'javascript', 'typescript']),
    line: z.number().int().positive().nullable().optional(),
    confidence: z.enum(['verified', 'inferred']),
  })),
  unresolvedSpecifiers: z.array(z.string()),
  unsupportedFiles: z.array(z.string()),
  truncated: z.boolean(),
});

const coverageOverlaySchema = z.object({
  schemaVersion: z.number().int().positive(),
  reportPath: z.string(),
  revision: z.string(),
  worktreeDigest: z.string(),
  lines: z.array(z.object({
    path: z.string(),
    line: z.number().int().positive(),
    hits: z.number().int(),
    changed: z.boolean(),
  })),
  executableLines: z.number().int().nonnegative(),
  coveredLines: z.number().int().nonnegative(),
  changedLines: z.number().int().nonnegative(),
  changedLinesCovered: z.number().int().nonnegative(),
  truncated: z.boolean(),
});

const reviewContextSchema = z.object({
  source: z.enum(['local', 'github']),
  comparisonMode: z.enum(['base_branch', 'staged', 'unstaged', 'commit_range', 'github_pr']),
  title: z.string().nullable().optional(),
  prNumber: z.number().int().positive().nullable().optional(),
  url: z.string().nullable().optional(),
  state: z.string().nullable().optional(),
  baseRef: z.string().nullable().optional(),
  headRef: z.string().nullable().optional(),
  baseRevision: z.string(),
  headRevision: z.string(),
  additions: z.number().int().nonnegative(),
  deletions: z.number().int().nonnegative(),
  changedFileCount: z.number().int().nonnegative(),
  truncated: z.boolean(),
});

const reviewLensSchema = z.object({
  id: z.string(),
  kind: z.string(),
  title: z.string(),
  state: z.enum(['ready', 'partial', 'blocked', 'unavailable']),
  description: z.string(),
  data: jsonRecordSchema,
  provenanceSources: z.array(z.string()),
  sourceFindingIds: z.array(z.string()),
  truncated: z.boolean(),
  reason: z.string().nullable().optional(),
});

const checklistItemSchema = z.object({
  id: z.string(),
  label: z.string(),
  checked: z.boolean(),
  sourceFindingIds: z.array(z.string()),
});

const commentDraftSchema = z.object({
  id: z.string(),
  body: z.string(),
  path: z.string().nullable().optional(),
  line: z.number().int().positive().nullable().optional(),
  endLine: z.number().int().positive().nullable().optional(),
  hunkId: z.string().nullable().optional(),
  findingId: z.string().nullable().optional(),
  stale: z.boolean(),
});

export const reviewDraftSchema = z.object({
  reviewId: z.string(),
  version: z.number().int().nonnegative(),
  summaryMarkdown: z.string(),
  checklist: z.array(checklistItemSchema),
  comments: z.array(commentDraftSchema),
  updatedAt: z.string(),
});

export const reviewComparisonSchema = z.object({
  reviewId: z.string(),
  previousReviewId: z.string().nullable().optional(),
  newFindingIds: z.array(z.string()),
  fixedFindingIds: z.array(z.string()),
  persistentFindingIds: z.array(z.string()),
  reopenedFindingIds: z.array(z.string()),
});

export const handlerAvailabilitySchema = z.enum([
  'ready',
  'missing_prereq',
  'unconfigured_live',
]);

const actionInputFieldSchema = z.object({
  key: z.string(),
  type: z.enum(['string', 'integer', 'boolean']),
  label: z.string(),
  required: z.boolean().optional(),
  default: z.union([z.string(), z.number(), z.boolean(), z.null()]).optional(),
  minimum: z.number().int().optional(),
  placeholder: z.string().optional(),
  help: z.string().optional(),
});

const actionConfirmationSchema = z.object({
  required: z.boolean(),
  kind: z.literal('fixed_command'),
  previewEndpoint: z.string(),
});

export const jobStatusSchema = z.enum([
  'queued',
  'running',
  'succeeded',
  'failed',
  'cancelled',
  'blocked',
]);

export const workspaceSchema = z.object({
  id: z.string(),
  pathHash: z.string(),
  displayPath: z.string(),
  repositoryRoot: z.string(),
  repositoryName: z.string(),
  branch: z.string(),
  revision: z.string(),
  shortRevision: z.string(),
  dirty: z.boolean(),
  worktreeDigest: z.string(),
  isGit: z.boolean(),
  lastOpened: z.string(),
  manifests: z.array(z.string()),
  handlerAvailability: z.record(z.string(), handlerAvailabilitySchema),
  defaultBaseBranch: z.string().optional(),
  changedFileCount: z.number().int().nonnegative(),
});

export const actionSchema = z.object({
  id: z.string(),
  moduleId: z.string(),
  packName: z.string(),
  lane: z.enum([
    'change_intelligence',
    'quality_evidence',
    'maintainability',
    'protection_ops',
    'readiness',
  ]),
  title: z.string(),
  purpose: z.string(),
  scope: z.string(),
  readWriteClass: z.enum(['read_only', 'external_write', 'local_write']),
  prerequisites: z.array(z.string()),
  expectedOutputs: z.array(z.string()),
  handlerAvailable: z.boolean(),
  handlerStatus: handlerAvailabilitySchema,
  availabilityReason: z.string().nullable().optional(),
  inputFields: z.array(actionInputFieldSchema),
  confirmation: actionConfirmationSchema.nullable().optional(),
  aiSupported: z.boolean(),
  defaultOptions: jsonRecordSchema,
});

export const actionPreviewSchema = z.object({
  actionId: z.string(),
  commands: z.array(z.array(z.string())),
  sources: z.array(z.string()),
  sideEffects: z.array(z.string()),
  timeoutSeconds: z.number().int().nonnegative(),
  worktreeDigest: z.string(),
  confirmationDigest: z.string(),
});

const repositoryStateSchema = z.object({
  branch: z.string(),
  revision: z.string(),
  dirty: z.boolean(),
  worktreeDigest: z.string(),
});

export const analysisSummarySchema = z.object({
  schemaVersion: z.number().int().positive(),
  actionId: z.string(),
  resultStatus: z.enum(['succeeded', 'failed', 'blocked', 'cancelled']).default('succeeded'),
  overview: z.string(),
  completeness: z.enum(['complete', 'partial', 'unknown']),
  metrics: z.record(
    z.string(),
    z.union([z.string(), z.number(), z.boolean(), z.null()]),
  ),
  findings: z.array(z.object({
    id: z.string(),
    severity: z.enum(['critical', 'high', 'medium', 'low', 'info']),
    category: z.string(),
    title: z.string(),
    explanation: z.string(),
    path: z.string().optional(),
    line: z.number().int().positive().optional(),
    endLine: z.number().int().positive().optional(),
    codeSnippet: z.string().optional(),
    hunk: z.string().optional(),
    symbol: z.string().optional(),
    confidence: z.enum(['verified', 'inferred', 'unknown']),
    verificationState: z.enum(['verified', 'unverified', 'unknown']),
    impact: z.string(),
    recommendation: z.string(),
    validationHint: z.string().optional(),
    tool: z.string(),
    ruleId: z.string().optional(),
    status: z.enum(['open', 'dismissed', 'resolved', 'reopened']),
  })),
  outputs: z.array(z.string()),
  artifacts: z.array(z.object({
    id: z.string(),
    name: z.string(),
    mediaType: z.string(),
    sizeBytes: z.number().int().nonnegative(),
    sha256: z.string(),
    storagePath: z.string(),
    provenance: z.string(),
    incomplete: z.boolean(),
  })).default([]),
  visualizations: z.array(z.object({
    id: z.string(),
    title: z.string(),
    kind: z.literal('change_topology'),
    schemaVersion: z.number().int().positive(),
    description: z.string(),
    nodes: z.array(z.object({
      id: z.string(),
      label: z.string(),
      kind: z.enum(['file', 'directory']),
      path: z.string().nullable().optional(),
      weight: z.number().int().positive(),
      additions: z.number().int().nonnegative(),
      deletions: z.number().int().nonnegative(),
    })),
    edges: z.array(z.object({
      source: z.string(),
      target: z.string(),
      kind: z.literal('directory_membership'),
      weight: z.number().int().positive(),
    })),
    truncated: z.boolean(),
  })).default([]),
  files: z.array(changedFileSchema).default([]),
  dependencyGraph: dependencyGraphSchema.nullable().optional(),
  coverageOverlay: coverageOverlaySchema.nullable().optional(),
  diffTruncated: z.boolean().default(false),
  reviewSessionId: z.string().nullable().optional(),
  primaryReportArtifactId: z.string().nullable().optional(),
  provenance: z.object({
    handler: z.string(),
    workspace: z.string(),
    revision: z.string(),
    sources: z.array(z.string()),
    networkUsed: z.boolean(),
    aiProvider: z.string().nullable().optional(),
    aiModel: z.string().nullable().optional(),
    worktreeDigest: z.string().optional(),
  }),
});

export const jobSchema = z.object({
  id: z.string(),
  workspaceId: z.string(),
  actionId: z.string(),
  status: jobStatusSchema,
  progress: z.number().int().min(0).max(100),
  phase: z.string(),
  input: jsonRecordSchema,
  repositoryState: repositoryStateSchema,
  handlerVersion: z.string(),
  queuedAt: z.string(),
  startedAt: z.string().optional(),
  finishedAt: z.string().optional(),
  exitCode: z.number().int().optional(),
  errorCode: z.string().optional(),
  errorMessage: z.string().optional(),
  summary: jsonRecordSchema.optional(),
  predecessorId: z.string().optional(),
});

export const jobPageSchema = z.object({
  items: jobSchema.array(),
  nextCursor: z.string().nullable().optional(),
});

export const jobEventSchema = z.object({
  jobId: z.string(),
  sequence: z.number().int().positive(),
  timestamp: z.string(),
  type: z.enum(['progress', 'stdout', 'stderr', 'warning', 'finding', 'artifact', 'status', 'heartbeat']),
  level: z.enum(['debug', 'info', 'warning', 'error']),
  progress: z.number().int().min(0).max(100).optional(),
  message: z.string(),
  data: jsonRecordSchema.optional(),
});

export const refreshSchema = z.object({
  message: z.string(),
  jobId: z.string(),
  workspace: workspaceSchema,
});

export const errorSchema = z.object({
  detail: z.string().optional(),
  error: z
    .object({
      message: z.string(),
    })
    .optional(),
});

export const providerStatusSchema = z.enum([
  'not_configured', 'checking', 'connected', 'invalid_key',
  'endpoint_unreachable', 'model_unavailable', 'protocol_incompatible', 'rate_limited',
]);

export const providerSchema = z.object({
  id: z.string(),
  kind: z.enum(['openai', 'anthropic', 'openai_compatible']),
  endpoint: z.string(),
  model: z.string(),
  status: providerStatusSchema,
  isDefault: z.boolean(),
  hasCredential: z.boolean(),
  authMode: z.enum(['api_key', 'none']).default('api_key'),
  validatedAt: z.string().optional(),
  statusMessage: z.string().optional(),
});

export const settingsSchema = z.object({
  storagePath: z.string(),
  concurrencyLimit: z.number().int().min(1).max(8),
  defaultProviderId: z.string().optional(),
  providers: z.array(providerSchema),
  aiDailyCallLimit: z.number().int().min(1).max(1000),
  aiFallbackEnabled: z.boolean(),
  aiUsageSummary: z.object({
    calls: z.number().int().nonnegative(),
    succeeded: z.number().int().nonnegative(),
    failed: z.number().int().nonnegative(),
    cacheHits: z.number().int().nonnegative(),
    estimatedInputTokens: z.number().int().nonnegative(),
    estimatedOutputTokens: z.number().int().nonnegative(),
    lastUsedAt: z.string().optional(),
  }),
});

export const aiContextPreviewSchema = z.object({
  actionId: z.string(),
  contextDigest: z.string(),
  files: z.array(z.string()),
  categories: z.array(z.string()),
  byteCount: z.number().int().nonnegative(),
  characterCount: z.number().int().nonnegative(),
  estimatedInputTokens: z.number().int().nonnegative(),
  redactionCount: z.number().int().nonnegative(),
  truncated: z.boolean(),
  providerId: z.string().optional(),
  providerKind: z.enum(['openai', 'anthropic', 'openai_compatible']).optional(),
  model: z.string().optional(),
  endpointHost: z.string().optional(),
  privacyBoundary: z.string(),
});

export const aiUsageSchema = z.object({
  id: z.string(),
  jobId: z.string(),
  actionId: z.string(),
  providerId: z.string(),
  providerKind: z.enum(['openai', 'anthropic', 'openai_compatible']),
  model: z.string(),
  endpointHost: z.string(),
  startedAt: z.string(),
  finishedAt: z.string(),
  status: z.enum(['succeeded', 'failed', 'cache_hit', 'budget_blocked']),
  latencyMs: z.number().int().nonnegative(),
  contextDigest: z.string(),
  contextFiles: z.number().int().nonnegative(),
  contextBytes: z.number().int().nonnegative(),
  estimatedInputTokens: z.number().int().nonnegative(),
  estimatedOutputTokens: z.number().int().nonnegative(),
  tokenCountEstimated: z.boolean(),
  fallbackAttempt: z.number().int().nonnegative(),
  errorCode: z.string().optional(),
});

export const aiUsagePageSchema = z.object({
  items: aiUsageSchema.array(),
  nextCursor: z.string().nullable().optional(),
});

export const reviewFindingSchema = z.object({
  id: z.string(),
  reviewId: z.string(),
  payload: jsonRecordSchema,
  status: z.enum(['open', 'dismissed', 'resolved', 'reopened']),
  reason: z.string().optional(),
});

export const reviewSessionSchema = z.object({
  id: z.string(),
  jobId: z.string(),
  workspaceId: z.string(),
  actionId: z.string(),
  baseRevision: z.string(),
  headRevision: z.string(),
  worktreeDigest: z.string(),
  stale: z.boolean(),
  createdAt: z.string(),
  summary: jsonRecordSchema,
  findings: z.array(reviewFindingSchema),
  schemaVersion: z.number().int().positive().default(1),
  context: reviewContextSchema.nullable().optional(),
  files: z.array(changedFileSchema).default([]),
  lenses: z.array(reviewLensSchema).default([]),
  draft: reviewDraftSchema.nullable().optional(),
});

export const artifactSchema = z.object({
  id: z.string(), jobId: z.string(), reviewId: z.string().optional(), name: z.string(),
  mediaType: z.string(), sizeBytes: z.number().int(), sha256: z.string(),
  storagePath: z.string(), createdAt: z.string(),
});
