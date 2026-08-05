import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import type { PersistedFinding, PersistedReview } from '../types';
import { findingsForSelectedPath, selectLatestReview } from './PRReviewWorkspace';

function review(overrides: Partial<PersistedReview>): PersistedReview {
  return {
    id: 'review-default',
    jobId: 'job-default',
    workspaceId: 'workspace-default',
    actionId: 'pr.analyze_local',
    baseRevision: 'base',
    headRevision: 'head',
    worktreeDigest: 'digest-old',
    stale: false,
    createdAt: '2026-08-04T10:00:00Z',
    summary: {},
    findings: [],
    schemaVersion: 1,
    files: [],
    lenses: [],
    ...overrides,
  };
}

function finding(id: string, path?: string): PersistedFinding {
  return { id, reviewId: 'review', payload: path ? { path } : { title: 'Global finding' }, status: 'open' };
}

describe('PR review workspace integrity helpers', () => {
  it('prefers current evidence, then newest review, across action types', () => {
    const current = review({ id: 'current', actionId: 'review.run_full', worktreeDigest: 'digest-current', createdAt: '2026-08-04T09:00:00Z' });
    const newerStale = review({ id: 'stale-newer', actionId: 'pr.analyze_local', createdAt: '2026-08-04T11:00:00Z' });
    const unrelated = review({ id: 'unrelated', actionId: 'pr.generate_summary', createdAt: '2026-08-04T12:00:00Z' });
    assert.equal(selectLatestReview([current, newerStale, unrelated], 'digest-current')?.id, 'current');
  });

  it('keeps review-level findings visible when a file is selected', () => {
    const findings = [finding('global'), finding('selected', 'src/App.tsx'), finding('other', 'src/Other.tsx')];
    assert.deepEqual(findingsForSelectedPath(findings, 'src/App.tsx').map((item) => item.id), ['global', 'selected']);
  });
});
