import * as z from 'zod';

const jsonRecordSchema = z.record(z.string(), z.unknown());

export const handlerAvailabilitySchema = z.enum([
  'ready',
  'missing_prereq',
  'unconfigured_live',
]);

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
  defaultOptions: jsonRecordSchema,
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
  reviewSessionId: z.string().optional(),
  provenance: z.object({
    handler: z.string(),
    workspace: z.string(),
    revision: z.string(),
    sources: z.array(z.string()),
    networkUsed: z.boolean(),
    aiProvider: z.string().optional(),
    aiModel: z.string().optional(),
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
});

export const artifactSchema = z.object({
  id: z.string(), jobId: z.string(), reviewId: z.string().optional(), name: z.string(),
  mediaType: z.string(), sizeBytes: z.number().int(), sha256: z.string(),
  storagePath: z.string(), createdAt: z.string(),
});
