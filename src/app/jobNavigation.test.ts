import assert from 'node:assert/strict';
import test from 'node:test';
import { jobParentRoute } from './jobNavigation';

test('returns to the pack that opened a job', () => {
  assert.equal(jobParentRoute('/packs/pr'), '/packs/pr');
});

test('keeps history as the parent for jobs opened from history', () => {
  assert.equal(jobParentRoute('/history'), '/history');
});

test('uses overview for direct job links and unrelated routes', () => {
  assert.equal(jobParentRoute('/jobs/job-123'), '/overview');
  assert.equal(jobParentRoute('/settings'), '/overview');
});
