import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import {
  aiContextPreviewSchema,
  aiUsageSchema,
  analysisSummarySchema,
  jobEventSchema,
  providerSchema,
  workspaceSchema,
} from './schemas';

describe('API boundary schemas', () => {
  it('rejects an incomplete workspace payload', () => {
    // Given
    const payload: unknown = { repositoryName: 'review-studio' };

    // When
    const result = workspaceSchema.safeParse(payload);

    // Then
    assert.equal(result.success, false);
  });

  it('accepts a terminal status event from the SSE contract', () => {
    // Given
    const payload: unknown = {
      jobId: 'job-1',
      sequence: 3,
      timestamp: '2026-08-01T12:00:00Z',
      type: 'status',
      level: 'info',
      progress: 100,
      message: 'Workspace evidence refreshed',
    };

    // When
    const result = jobEventSchema.safeParse(payload);

    // Then
    assert.equal(result.success, true);
  });

  it('accepts a normalized live action result', () => {
    const payload: unknown = {
      schemaVersion: 1,
      actionId: 'pr.analyze_local',
      overview: 'Analyzed one changed file.',
      completeness: 'complete',
      metrics: { changedFiles: 1 },
      findings: [],
      outputs: ['src/App.tsx'],
      provenance: {
        handler: 'review-studio/pr.analyze_local@1',
        workspace: '/workspace/review-studio',
        revision: 'abc123',
        sources: ['git diff --numstat HEAD'],
        networkUsed: false,
      },
    };

    const result = analysisSummarySchema.safeParse(payload);

    assert.equal(result.success, true);
  });

  it('accepts a terminal result with a primary readable report', () => {
    const result = analysisSummarySchema.safeParse({
      schemaVersion: 3,
      actionId: 'workspace.inspect',
      resultStatus: 'blocked',
      overview: 'A prerequisite is missing.',
      completeness: 'unknown',
      metrics: {},
      findings: [],
      outputs: ['Retry after selecting a readable workspace.'],
      artifacts: [],
      primaryReportArtifactId: 'artifact-report',
      provenance: {
        handler: 'review-studio/workspace.inspect@terminal',
        workspace: '/workspace/review-studio',
        revision: 'abc123',
        sources: ['job terminal state'],
        networkUsed: false,
      },
    });

    assert.equal(result.success, true);
  });

  it('accepts a review file result without a review session or AI provenance', () => {
    // Given
    const payload: unknown = {
      schemaVersion: 3,
      actionId: 'pr.create_review_file',
      resultStatus: 'succeeded',
      overview: 'Created an editable, revision-bound Markdown review file.',
      completeness: 'complete',
      metrics: { changedFiles: 2, workspaceCopy: false },
      findings: [],
      outputs: ['/local/artifacts/review-studio-review-abc1234.md'],
      artifacts: [{
        id: 'artifact-report',
        name: 'review-studio-review-abc1234.md',
        mediaType: 'text/markdown',
        sizeBytes: 460,
        sha256: 'a'.repeat(64),
        storagePath: '/local/artifacts/review-studio-review-abc1234.md',
        provenance: 'review-studio/pr.create_review_file@2',
        incomplete: false,
      }],
      reviewSessionId: null,
      primaryReportArtifactId: 'artifact-report',
      provenance: {
        handler: 'review-studio/pr.create_review_file@1',
        workspace: '/workspace/review-studio',
        revision: 'abc1234',
        sources: ['current local diff'],
        networkUsed: false,
        aiProvider: null,
        aiModel: null,
      },
    };

    // When
    const result = analysisSummarySchema.safeParse(payload);

    // Then
    assert.equal(result.success, true);
  });

  it('accepts a provider response with unset optional fields omitted', () => {
    const result = providerSchema.safeParse({
      id: 'openai',
      kind: 'openai',
      endpoint: 'https://api.openai.com/v1',
      model: 'gpt-test',
      status: 'not_configured',
      isDefault: true,
      hasCredential: false,
    });

    assert.equal(result.success, true);
  });

  it('accepts a credential-free remote-context preview', () => {
    const result = aiContextPreviewSchema.safeParse({
      actionId: 'test.generate_focused',
      contextDigest: 'a'.repeat(64),
      files: ['src/payment.ts', 'tests/payment.test.ts'],
      categories: ['git-diff', 'source', 'tests'],
      byteCount: 4096,
      characterCount: 4096,
      estimatedInputTokens: 1024,
      redactionCount: 1,
      truncated: false,
      providerId: 'local-provider',
      providerKind: 'openai_compatible',
      model: 'fixture-model',
      endpointHost: 'provider.test',
      privacyBoundary: 'Only previewed evidence is eligible.',
    });

    assert.equal(result.success, true);
  });

  it('rejects a usage receipt without its context digest', () => {
    const result = aiUsageSchema.safeParse({
      id: 'usage-1',
      jobId: 'job-1',
      actionId: 'pr.analyze_local',
      providerId: 'provider-1',
      providerKind: 'openai',
      model: 'fixture-model',
      endpointHost: 'provider.test',
      startedAt: '2026-08-02T10:00:00Z',
      finishedAt: '2026-08-02T10:00:01Z',
      status: 'succeeded',
      latencyMs: 1000,
      contextFiles: 2,
      contextBytes: 4096,
      estimatedInputTokens: 1024,
      estimatedOutputTokens: 128,
      tokenCountEstimated: true,
      fallbackAttempt: 0,
    });

    assert.equal(result.success, false);
  });
});
