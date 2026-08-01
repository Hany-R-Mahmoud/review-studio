import type { ActionDefinition } from '../types';

export type LaneKey = ActionDefinition['lane'];

export interface PackDefinition {
  route: string;
  number: number;
  name: string;
  laneNumber: number;
  laneName: string;
  lane: LaneKey;
  question: string;
  modules: string[];
}

export const PACKS: PackDefinition[] = [
  {
    route: '/packs/pr',
    number: 1,
    name: 'PR Review & Visuals',
    laneNumber: 1,
    laneName: 'Change Intelligence',
    lane: 'change_intelligence',
    question: 'What changed, what is the risk, and how do the affected files connect?',
    modules: ['pr'],
  },
  {
    route: '/packs/tests',
    number: 2,
    name: 'Test Impact & Repair',
    laneNumber: 2,
    laneName: 'Quality Evidence',
    lane: 'quality_evidence',
    question: 'Which tests are affected and where are the coverage gaps?',
    modules: ['test'],
  },
  {
    route: '/packs/lint',
    number: 3,
    name: 'Lint Quality & Gate',
    laneNumber: 2,
    laneName: 'Quality Evidence',
    lane: 'quality_evidence',
    question: 'Does the current change satisfy the configured static checks?',
    modules: ['lint'],
  },
  {
    route: '/packs/complexity',
    number: 4,
    name: 'Complexity & Refactoring',
    laneNumber: 1,
    laneName: 'Change Intelligence',
    lane: 'change_intelligence',
    question: 'Which functions require focused, safe refactoring?',
    modules: ['complexity'],
  },
  {
    route: '/packs/dependencies',
    number: 5,
    name: 'Dead Code & Dependencies',
    laneNumber: 3,
    laneName: 'Maintainability',
    lane: 'maintainability',
    question: 'Are exports unused or dependencies vulnerable?',
    modules: ['deadcode', 'dependency'],
  },
  {
    route: '/packs/security',
    number: 6,
    name: 'Security & Secret Review',
    laneNumber: 4,
    laneName: 'Protection & Operations',
    lane: 'protection_ops',
    question: 'Are secrets or security risks present in the current change?',
    modules: ['security'],
  },
  {
    route: '/packs/types-docs',
    number: 7,
    name: 'Types & Documentation',
    laneNumber: 3,
    laneName: 'Maintainability',
    lane: 'maintainability',
    question: 'Where are type guarantees or documentation incomplete?',
    modules: ['type', 'docs'],
  },
  {
    route: '/packs/runtime',
    number: 8,
    name: 'Runtime Failure Intelligence',
    laneNumber: 4,
    laneName: 'Protection & Operations',
    lane: 'protection_ops',
    question: 'What runtime failures can be connected to this revision?',
    modules: ['runtime'],
  },
  {
    route: '/packs/verification',
    number: 9,
    name: 'Verification & Release Readiness',
    laneNumber: 5,
    laneName: 'Readiness',
    lane: 'readiness',
    question: 'Is the repository verifiably ready for release?',
    modules: ['verification', 'release', 'workspace'],
  },
];

export function actionsForPack(
  actions: ActionDefinition[],
  pack: PackDefinition,
): ActionDefinition[] {
  return actions.filter((action) => pack.modules.includes(action.moduleId));
}
