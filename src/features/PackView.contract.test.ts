import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import type { ActionDefinition } from '../types';
import { PackView } from './PackView';

const ACTION: ActionDefinition = {
  id: 'lint.run',
  moduleId: 'lint',
  packName: 'Lint Quality & Gate',
  lane: 'quality_evidence',
  title: 'Run Lint Analysis',
  purpose: 'Run the repository-owned lint check.',
  scope: 'Current local workspace.',
  readWriteClass: 'read_only',
  prerequisites: ['A package.json lint script'],
  expectedOutputs: ['Exit code and redacted diagnostics'],
  handlerAvailable: true,
  handlerStatus: 'ready',
  defaultOptions: {},
};

const LOCAL_DIFF_ACTION: ActionDefinition = {
  ...ACTION,
  id: 'pr.analyze_local',
  moduleId: 'pr',
  packName: 'PR Review & Visuals',
  title: 'Analyze Current Diff',
};

describe('PackView action contract', () => {
  it('shows prerequisites and expected outcomes for the selected live action', () => {
    const markup = renderToStaticMarkup(
      createElement(PackView, {
        packName: 'Lint Quality & Gate',
        laneNumber: 2,
        laneName: 'Quality Evidence',
        question: 'Does the repository pass its lint policy?',
        actions: [ACTION],
        jobs: [],
        onRunAction: () => undefined,
        onSelectJob: () => undefined,
      }),
    );

    assert.match(markup, /Required before running/);
    assert.match(markup, /A package\.json lint script/);
    assert.match(markup, /Expected outcome/);
    assert.match(markup, /Exit code and redacted diagnostics/);
  });

  it('offers main as the editable base branch for local analysis', () => {
    const markup = renderToStaticMarkup(
      createElement(PackView, {
        packName: 'PR Review & Visuals',
        laneNumber: 1,
        laneName: 'Change Intelligence',
        question: 'What changed?',
        actions: [LOCAL_DIFF_ACTION],
        jobs: [],
        onRunAction: () => undefined,
        onSelectJob: () => undefined,
      }),
    );

    assert.match(markup, /Base branch/);
    assert.match(markup, /value="main"/);
  });
});
