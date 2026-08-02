import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { normalizeRoute, routeMetadata } from './routeMetadata';

describe('dashboard route metadata', () => {
  it('normalizes the root and trailing slashes', () => {
    assert.equal(normalizeRoute('/'), '/overview');
    assert.equal(normalizeRoute('/settings/'), '/settings');
  });

  it('describes packs and job evidence without exposing repository data', () => {
    assert.equal(routeMetadata('/packs/pr').title, 'PR Review & Visuals');
    assert.equal(routeMetadata('/jobs/job-123').title, 'Execution evidence');
  });

  it('labels unknown routes honestly', () => {
    assert.equal(routeMetadata('/missing').title, 'Page not found');
  });
});
