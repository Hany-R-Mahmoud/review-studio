# Codex Integration Handoff Document

## Overview
RepoDeck Control Center Dashboard provides the local control plane, job execution engine, SSE event streaming, structured visualization framework, and PR review workspace.

## Stable Action Contracts & Extension Points
The following backend action handlers are registered in `server.ts` / action registry:
- `workspace.inspect` (Real Node/Python filesystem inspection slice)
- `workspace.git_status` (Real Git status CLI slice via execFile)
- `pr.*` (PR analysis, diff, heatmaps, dependency graph, GitHub composer)
- `test.*` (Affected test selection, coverage, failure lab)
- `lint.*` (Lint quality gate, rules comparison)
- `complexity.*` (Complexity hotspots, refactor plans)
- `deadcode.*` & `dependency.*` (Dead code scan, vulnerability audit)
- `security.*` (Secret scanning, remediation plans)
- `type.*` & `docs.*` (Type strictness, missing documentation)
- `runtime.*` (Log importer, error clustering)
- `verification.*` & `release.*` (Readiness evaluation, receipts)

## Production Analyzer Handoff Rules
1. To connect production analyzers in the next phase, replace or decorate the handler function in `server/actions/registry.ts`.
2. Handlers must accept `(jobId, input, workspace)` and return a typed `JobResult`.
3. Handlers should emit SSE events using `jobEngine.emitEvent(jobId, event)`.
4. Handlers must respect path boundaries and not perform unconfirmed mutating git operations.
