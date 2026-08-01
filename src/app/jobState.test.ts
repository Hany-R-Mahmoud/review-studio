import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import type { Job } from '../types';
import { upsertJob } from './jobState';

const queuedJob: Job = {
  id: 'job-1',
  workspaceId: 'workspace-1',
  actionId: 'workspace.git_status',
  status: 'queued',
  progress: 0,
  phase: 'Queued',
  input: {},
  repositoryState: {
    branch: 'main',
    revision: 'abc123',
    dirty: false,
    worktreeDigest: 'digest',
  },
  handlerVersion: '0.1.0-live',
  queuedAt: '2026-08-01T12:00:00Z',
};

describe('upsertJob', () => {
  it('replaces a stale snapshot with the terminal job', () => {
    // Given
    const terminalJob: Job = {
      ...queuedJob,
      status: 'succeeded',
      progress: 100,
      phase: 'Completed',
    };

    // When
    const result = upsertJob([queuedJob], terminalJob);

    // Then
    assert.deepEqual(result, [terminalJob]);
  });

  it('prepends a job that is not already present', () => {
    // Given
    const otherJob: Job = { ...queuedJob, id: 'job-2' };

    // When
    const result = upsertJob([queuedJob], otherJob);

    // Then
    assert.deepEqual(result.map((job) => job.id), ['job-2', 'job-1']);
  });
});
