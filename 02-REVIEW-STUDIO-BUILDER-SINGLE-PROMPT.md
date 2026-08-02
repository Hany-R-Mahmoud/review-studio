---
id: "review-studio-builder-001"
source_collection: "apexyard-portfolio-idea-groups"
source_id: "review-studio-consolidated-code-review-suite"
title: "Local Repository Review Control Center Dashboard"
brand: "Review Studio"
category: "developer-tooling"
platform: "local CLI with responsive web dashboard"
difficulty: "expert"
capabilities: "cli, local-first, realtime, file-import, file-export, charts, graphs, code-diff, github, ai-ready, accessibility, rtl-ready"
regulated_domain: "none"
---

# Build `Review Studio` — Local Repository Review Control Center Dashboard

You are the product manager, UX designer, software architect, full-stack engineer, Python engineer, database engineer, QA engineer, security reviewer, accessibility reviewer, and technical writer for this project.

Build the product end to end. Produce a real, locally runnable implementation, not a mockup, planning document, or collection of disconnected snippets. Read the complete specification before coding. Choose sensible reversible defaults for unspecified details. Ask at most one question only when a missing decision genuinely blocks the core build.

This prompt covers the complete dashboard, local control plane, job experience, persistence, visualizations, integration contracts, and one harmless real execution path. A later Codex implementation phase will connect production repository-analysis helpers to the stable action contracts created here. Do not invent or simulate production analysis and present it as real.

---

## 1. Product overview

**Product name:** `Review Studio`

**Product type:** A Python CLI that launches a local FastAPI service and responsive browser dashboard.

**Difficulty:** expert

**Category:** developer tooling

**Concept:** Review Studio turns repository review into one local visual workspace. From any folder or Git repository, a developer runs `review-studio`; the command resolves the workspace, starts a server on `127.0.0.1`, opens a browser, and presents nine consolidated review packs. Every long-running action has live output, status, progress, findings, visualizations, evidence, downloadable reports, and revision-aware history.

**Problem being solved:** Review work is fragmented across terminal tools, GitHub pages, raw diffs, lint and coverage reports, security scanners, logs, and manually composed summaries. Existing commands expose output but rarely present a coherent visual story or durable evidence bound to repository state.

**Proposed solution:** Build a local dashboard and control plane with predefined action identifiers, validated inputs, an allowlisted handler registry, durable job history, Server-Sent Event streams, reusable result components, interactive PR/change visuals, and GitHub review-composer interfaces. Production actions not implemented in this phase must expose truthful capability states and deterministic, visibly labeled demo fixtures.

**Primary users:** Individual software developers, maintainers, tech leads, and authorized reviewers working from a local repository. Users are comfortable with Git and terminal commands but should not need to interpret every raw tool output manually.

**Secondary users:** Engineering managers or stakeholders who consume exported review summaries without running Review Studio.

**Primary success outcome:** A new user runs `review-studio` in a repository, opens the dashboard, launches the harmless workspace-inspection action, watches live events, views structured results, downloads a report, and understands how each of the nine packs will behave without documentation assistance.

**Comparable products or references:** GitHub pull-request review, Reviewable, SonarQube, Code Climate, terminal task dashboards, and local developer tools that open browser reports. These are interaction references only; do not copy their branding.

### Product principles

- One terminal command reaches useful repository context immediately.
- Local-first and read-only are defaults.
- Every action is allowlisted and schema-validated.
- Visuals explain evidence; they do not decorate empty dashboards.
- Raw output and structured results remain available together.
- Findings distinguish verified evidence, inference, and unknown information.
- Every external write requires preview and explicit confirmation.
- Demo data is unmistakably labeled and never presented as repository analysis.
- The product remains useful without GitHub credentials, AI credentials, or network access.
- No required UI control may be dead. A control must either run, explain its unavailable prerequisite, open its configuration path, or run a clearly labeled demo fixture.

---

## 2. Clarification protocol

Before writing code, output a **Before I build** block containing:

1. Product summary in two or three sentences.
2. Target user and context.
3. Primary journey from terminal command to exported result.
4. Selected dependency versions and compatibility notes.
5. Reversible defaults for naming, styling, folder structure, persistence, and ports.
6. Numbered assumptions.
7. Interface inventory.
8. Initial data-model sketch.
9. Statement that production analyzer wiring is intentionally reserved for the later Codex phase.

Inspect the builder environment for Python, Node.js, package managers, filesystem access, terminal access, browser preview, SQLite, and test runners.

Ask a question only when the answer changes an irreversible architecture decision, requires credentials, changes a security boundary, or blocks a required capability with no safe default. Ask no more than one blocking question per turn. Do not ask about hosting or deployment; both are out of scope.

Record assumptions and resolved dependency versions in the README. When no genuine blocker exists, say `No blockers — starting implementation` and proceed.

---

## 3. Scope and product-specific contract

Build an expert-tier, multi-screen, local-first developer product with a Python CLI, FastAPI backend, React dashboard, SQLite persistence, durable job state, Server-Sent Events, complex visual components, typed adapter boundaries, comprehensive tests, accessibility, security controls, and documented scale limits.

### Functional contract

Running `review-studio` from any accessible directory resolves its canonical path and, when available, Git repository root, branch, revision, and dirty state. The command starts a local FastAPI server on an available loopback port, creates a per-launch session secret, and opens the dashboard. The dashboard displays repository context, tool and integration availability, active jobs, recent history, and nine consolidated review packs.

Each pack exposes concrete buttons with stable action identifiers. Clicking a button opens an action sheet containing purpose, scope, validated options, prerequisites, expected outputs, read/write classification, and command or operation preview. Starting an action creates a durable job. The dashboard shows queued and running states, streams ordered progress and stdout/stderr events through SSE, supports safe cancellation, and renders final status, exit code, findings, metrics, visualizations, errors, and downloadable artifacts.

Build the complete UI for all nine packs and every shared result state. Implement one harmless real vertical slice named `workspace.inspect` using internal Python and a second harmless read-only slice named `workspace.git_status` using a fixed Git argument array when Git is available. These prove the control plane and live output are real. Other production analyzers remain capability-gated. In demo mode they run deterministic fixture handlers with an always-visible `Demo data` badge and fixture provenance. In live mode, missing handlers return the typed state `HANDLER_NOT_CONFIGURED` and show the later integration step; they must not fabricate success.

The PR workspace is the richest interface. It must present overview metrics, changed-file navigation, unified and side-by-side diffs, findings, comment drafts, summary editing, and synchronized visual tabs for heatmap, dependency graph, related-code graph, coverage overlay, complexity treemap, security map, and commit timeline. Selecting a node or visual segment must navigate to the associated file, symbol, diff hunk, and findings. Build a GitHub review composer that can draft, edit, preview, select, and batch comments. It supports explicitly selected `COMMENT`, `REQUEST_CHANGES`, and `APPROVE` review events; no event is inferred from findings and `APPROVE` is never preselected. Actual GitHub submission remains disabled unless a real write adapter is configured; the UI must show the exact confirmation experience and typed integration contract.

### Required capabilities

1. **One-command local launch** — Provide a Python package exposing `review-studio`. It accepts an optional path, `--port`, `--no-open`, `--demo`, `--data-dir`, `--log-level`, `--help`, and `--version`. It binds to loopback only, finds an available port, prints the URL, and shuts down cleanly.
2. **Workspace context** — Resolve canonical folder and Git metadata without mutating the repository. Show repository root, branch, revision, dirty state, detected manifests, and handler availability. Handle non-Git folders explicitly.
3. **Nine-pack dashboard** — Implement Overview, all nine pack pages, History, Reports, Settings, and Help with complete navigation and responsive states.
4. **Action registry contract** — Define stable action IDs, metadata, input schemas, prerequisite checks, read/write class, handler reference, timeout, concurrency key, output contract, and artifact rules.
5. **Durable job engine** — Persist jobs and ordered events. Support queued, running, succeeded, failed, cancelled, blocked, unknown, and stale states; retries create linked new jobs.
6. **Live execution presentation** — Stream progress, stdout, stderr, warnings, findings, status, and artifacts through SSE. Provide pause-follow, search, wrap, copy, clear-view, and download controls without losing persisted output.
7. **Structured result system** — Render metrics, findings, evidence locations, confidence, verification state, recommendations, visualizations, artifacts, and typed errors using reusable components.
8. **PR review workspace** — Build diff navigation, risk summary, evidence panel, editable PR summary, reviewer checklist, visualization tabs, and comment composer.
9. **Interactive visualizations** — Support heatmap, graph, treemap, timeline, coverage overlay, compact metric strips, and data table specifications. Visual selections must synchronize with source and findings.
10. **GitHub review composer contract** — Build comment drafting, Markdown preview, file/line targeting, batch selection, review-event selection, confirmation, partial-failure display, and local audit history. Do not submit to GitHub without a configured real adapter.
11. **History and freshness** — Search and filter jobs. Bind results to repository state and mark them stale after revision or relevant worktree changes.
12. **Artifacts and reports** — Generate and download bounded fixture or real vertical-slice JSON, Markdown, and self-contained HTML reports. Show filename, type, size, checksum, provenance, and retention.
13. **Settings and capability diagnostics** — Show paths, storage, retention, concurrency, theme, GitHub/AI adapter status, and detected tools. Never display secret values.
14. **Demo and fixture mode** — Supply deterministic named fixtures for all nine packs and every state. Label all fixture results across evidence surfaces, visuals, exports, and history.
15. **Accessibility and localization readiness** — Meet WCAG 2.2 AA for primary workflows, support complete keyboard operation, and architect layouts for English plus optional Arabic RTL summaries.

### Stable action identifiers

Create these action definitions even when their live handlers are not yet configured:

```text
workspace.inspect
workspace.git_status

pr.analyze_local
pr.analyze_github
pr.build_visuals
pr.build_dependency_graph
pr.build_related_code_graph
pr.analyze_coverage_impact
pr.analyze_complexity_impact
pr.generate_summary
pr.create_comment_draft
pr.submit_github_review
pr.export_report

test.select_affected
test.analyze_coverage
test.generate_focused
test.diagnose_failure
test.run_selected
test.export_report

lint.run
lint.compare
lint.history
lint.evaluate_gate
lint.export_report

complexity.scan
complexity.create_refactor_plan
complexity.propose_guardrail_tests
complexity.export_report

deadcode.scan
dependency.audit_usage
dependency.audit_vulnerabilities
dependency.plan_upgrade
dependency.export_report

security.scan_secrets
security.review
security.validate_finding
security.create_remediation_plan
security.prepare_precommit
security.export_report

type.scan
docs.scan_missing
type.generate_proposals
docs.generate_proposals
type.export_plan

runtime.import_logs
runtime.cluster_errors
runtime.explain_cluster
runtime.link_changes
runtime.export_report

verification.discover_checks
verification.run_checks
verification.inspect_receipt
verification.check_freshness
release.evaluate_readiness
release.export_report
```

### Pack-specific button and view contract

#### Pack 1: PR review, visualization, and GitHub collaboration

Buttons: Analyze current diff, Analyze GitHub PR, Visualize PR, Show change heatmap, Show dependency graph, Show related code, Show coverage impact, Show complexity hotspots, Generate PR summary, Open GitHub review composer, Add inline comment, Submit review to GitHub, Export review report.

Results: overview metrics, explainable risk, file tree, diff, findings, evidence, summary editor, checklist, comments, remote links, heatmap, graph, treemap, coverage overlay, security map, and timeline.

#### Pack 2: Test impact, coverage, generation, and repair

Buttons: Select affected tests, Analyze coverage, Generate focused tests, Diagnose failing test, Run selected tests, Export test report.

Results: selected and omitted tests with rationale, dependency paths, uncovered changed lines, test proposals, failure hypotheses, run evidence, and reports.

#### Pack 3: Lint quality and change gate

Buttons: Run lint, Compare lint reports, View lint history, Evaluate lint gate, Export lint report.

Results: new/fixed/persistent issues, trends, rule distribution, file heatmap, gate decision, exit status, and artifacts.

#### Pack 4: Complexity and safe refactoring

Buttons: Scan complexity, Show hotspots, Create refactor plan, Propose guardrail tests, Export refactor plan.

Results: metrics, ranked hotspots, treemap, annotated source, caller context, plan steps, verification commands, and rollback points.

#### Pack 5: Dead code and dependency health

Buttons: Scan dead code, Audit dependency usage, Check vulnerabilities, Plan dependency upgrade, Export remediation report.

Results: import/export graph, cleanup candidates, declared-versus-used dependencies, vulnerability table, changelog evidence, and sequenced plan.

#### Pack 6: Security and secret review

Buttons: Scan secrets, Review security, Validate finding, Generate remediation plan, Prepare pre-commit check, Export security report.

Results: redacted findings, evidence, verification state, exploit-chain explanation, severity, minimal fix, regression-test proposal, and remediation checklist.

#### Pack 7: Type safety and documentation

Buttons: Scan type safety, Find missing documentation, Generate type proposals, Generate documentation proposals, Export migration plan.

Results: strictness score, type escapes, missing docs, prioritized targets, editable proposed diffs, and Markdown plan.

#### Pack 8: Runtime failure intelligence

Buttons: Import logs, Cluster errors, Explain selected cluster, Link failure to changes, Export incident report.

Results: normalized stack traces, clusters, counts, timeline, affected paths, evidence-linked hypotheses, related changes, and report.

#### Pack 9: Verification and release readiness

Buttons: Discover checks, Run approved checks, Inspect verification receipt, Check receipt freshness, Evaluate release readiness, Export readiness report.

Results: approved command previews, check results, timings, output digests, gaps, freshness, policy gates, and `ready`, `blocked`, or `unknown` decision.

### AI and LLM capability contract

AI is optional and advisory. This builder phase creates typed provider interfaces, UI states, fixture outputs, privacy controls, and fallback behavior. It does not require a paid model or make external calls unless explicitly configured by the user.

- **Default provider:** none.
- **Optional local provider contract:** Ollama-compatible HTTP API on a user-configured loopback endpoint.
- **Optional remote provider contract:** OpenAI-compatible API behind explicit opt-in and secret-reference configuration.
- **Triggers:** Generate PR summary, propose review comment, propose tests, explain failure cluster, propose refactor plan, or generate type/documentation proposals.
- **Input:** bounded, redacted context selected by the user; show an input manifest before remote submission.
- **Output:** validated structured JSON with provenance and model metadata.
- **Fallback:** deterministic non-AI analysis remains available; UI shows `AI unavailable` and retry/configuration actions.
- **Cost guard:** configurable per-launch call and token budget; default remote calls disabled.
- **Privacy:** never send credentials, full environment files, Git remotes containing credentials, personal paths, or unrelated repository content.

### Business rules and invariants

- Action IDs are fixed; users cannot supply executable command text.
- `shell=True` is forbidden.
- Loopback binding is mandatory.
- Repository mutation is forbidden in this builder phase.
- External writes require a separate write-class action, preview, and confirmation.
- A GitHub review is never auto-approved, auto-submitted, or auto-merged. Manual `APPROVE` requires the same exact preview and explicit confirmation as every other external write.
- Demo results contain fixture provenance and a visible `Demo data` label everywhere.
- Every finding contains provenance, evidence or an explicit evidence gap, confidence, and verification state.
- Unknown and stale results never display as successful or green.
- Rerunning a job creates a new immutable result linked to its predecessor.
- Cancellation preserves partial logs and marks incomplete artifacts.
- Credentials are references to OS keychain, environment, or external CLI auth; secret values are never persisted in SQLite.
- Result freshness uses repository revision plus a deterministic worktree-state digest.

### Feature completion rule

A feature is not complete when only its visual surface exists. For every required capability implement a reachable entry point, validated input, availability state, loading/running state, success state, empty state, failure state, recovery path, persistence, audit record, accessibility behavior, and tests.

Production actions reserved for later integration satisfy this phase only when:

- their interface is complete;
- their action definition and schemas exist;
- demo behavior is deterministic and visibly labeled;
- live mode reports `HANDLER_NOT_CONFIGURED` truthfully;
- capability diagnostics explain missing prerequisites;
- no synthetic output is stored or exported as real evidence.

### Explicit non-goals

- Full production analyzers or mutating repository helpers in this builder phase.
- Arbitrary terminal command execution.
- Remote hosting or multi-user accounts.
- Redis, Celery, Kafka, or a remote database.
- Automatic package or tool installation.
- Automatic file editing, dependency removal, upgrades, commits, pushes, merges, tags, releases, publishing, or deployment.
- Automatic GitHub review submission, approval, or merge.
- Mandatory GitHub or AI credentials.
- CI replacement, cryptographic attestation, or correctness/security guarantees.
- Unlimited repository size, log size, runtime, artifact size, or history retention.
- Browser extensions, Electron/Tauri packaging, and mobile-native applications.

### Product-specific constraints

- The finished dashboard must run outside the builder preview.
- Use only local, free, open-source infrastructure for required behavior.
- Preserve portability between macOS, Linux, and Windows where Python, Node.js, browser, Git, and filesystem behavior permit.
- Store app data outside the repository by default using OS-appropriate application-data directories; export into the repository only when the user chooses a safe path.
- Treat all repository and imported content as untrusted.

---

## 4. Technical and frontend architecture

Use these stable baselines, update only for verified compatibility, and record exact resolved versions in lockfiles and README:

- Python 3.12
- FastAPI 0.115.x
- Uvicorn 0.34.x
- Pydantic 2.11.x
- SQLAlchemy 2.0.x
- Alembic 1.16.x
- Typer 0.16.x
- platformdirs 4.x
- httpx 0.28.x
- pytest 8.x, pytest-asyncio 1.x, Ruff 0.11.x
- React 19.x
- TypeScript 5.8.x
- Vite 6.x
- React Router 7.x
- TanStack Query 5.x
- Tailwind CSS 4.x
- Radix UI primitives 1.x or accessible equivalents
- Apache ECharts 5.6.x
- Cytoscape.js 3.31.x or later within major version 3
- CodeMirror 6 or Monaco Editor for diff/source display, chosen from measured bundle, large-file, keyboard, and screen-reader tradeoffs
- Vitest 3.x
- Playwright 1.52.x or compatible current release
- npm or pnpm with a committed lockfile

### Architectural model

Build Review Studio as six cooperating layers with one-way dependencies:

```text
CLI launcher
  -> FastAPI control plane
     -> action registry and durable job engine
        -> SSE/API contracts
           -> application shell and feature routes
              -> shared evidence components and design system
```

The frontend is not a set of independent dashboard pages. It is one coherent **Evidence Studio** with persistent repository context, consistent action behavior, and reusable result surfaces. Keep domain and action contracts independent from FastAPI and React. Keep visual components independent from pack-specific fetching logic.

### Frontend boundaries

Organize the frontend by responsibility:

1. **Application shell** — routing, workspace bar, navigation, global command/search entry, job dock, session state, errors, and responsive shell behavior.
2. **Review packs** — one feature slice per pack containing route composition, action entry points, pack-specific filters, and result adapters.
3. **Evidence system** — findings ledger, source locations, metrics, visualizations, execution transcript, artifacts, receipts, provenance, and stale-state treatment shared by all packs.
4. **Review workspace** — diff/source navigation, visualization lenses, evidence inspector, summary editor, checklist, and GitHub review composer.
5. **Design system** — primitive, semantic, and component tokens; foundations; components; patterns; chart themes; icon rules; motion; accessibility contracts.
6. **Data access** — typed API client, query keys, SSE client, schema validation, retry policy, and frontend error normalization.

Pack routes may compose shared components but may not fork their styling or recreate job/result behavior. The PR workspace may have page-specific layout overrides, documented in the design-system page override file.

### State ownership

Use one clear owner per state category:

- **URL state:** route, selected pack, job, file, hunk, visualization lens, search query, shareable filters.
- **Server state:** workspaces, capabilities, action definitions, jobs, findings, visualizations, artifacts, review sessions; managed through TanStack Query or the existing equivalent.
- **SSE state:** live ordered events merged into the server-state cache through one tested event adapter.
- **Local ephemeral state:** panel widths, open drawers, console follow-tail, temporary selection; component or scoped store only.
- **Durable user state:** drafts, settings, retention, history, and review-session edits; persisted through APIs, never browser storage alone.
- **Presentation preferences:** theme, density, reduced motion, and optional panel positions; local persistence is acceptable when mirrored by accessible defaults.

Do not introduce a global state store merely for convenience. Do not duplicate API objects into separate mutable frontend models without a typed transformation boundary.

### Design-system source of truth

Create and maintain this minimum structure:

```text
docs/design-system/
  MASTER.md
  SOURCE-NOTES.md
  pages/
    overview.md
    pack-workspace.md
    pr-workspace.md
    job-detail.md
frontend/src/design-system/
  tokens/
    primitives.css
    semantic.css
    components.css
    charts.ts
    tokens.json
  foundations/
    typography.css
    layout.css
    motion.css
  components/
  patterns/
  index.ts
```

- `SOURCE-NOTES.md` records which rules came directly from the supplied Webflow-inspired source and which are Review Studio adaptations.
- `MASTER.md` owns the visual thesis, token rationale, global component behavior, responsive model, accessibility rules, and anti-patterns.
- `tokens.json` is the machine-readable source or generated mirror; CSS and TypeScript consumers must not drift from it.
- Page files document deviations only. They may not copy the complete master system.
- Use primitive -> semantic -> component token layers. Components must not hardcode raw colors, spacing, radii, or shadows.
- Add a focused token-consistency test that rejects unapproved raw hex values in feature components.

### Preferred repository shape

```text
review-studio/
  backend/
    review-studio/
      api/
      actions/
      domain/
      jobs/
      persistence/
      security/
      services/
      storage/
      fixtures/
      cli.py
      main.py
    tests/
    pyproject.toml
  frontend/
    src/
      app/
      design-system/
      shell/
      evidence/
      review-workspace/
      features/
      visualizations/
      api/
      types/
      fixtures/
    tests/
    package.json
  docs/
    design-system/
  scripts/
  README.md
  .env.example
```

Equivalent structure is allowed when the existing builder environment strongly favors another convention, but preserve the boundaries and source-of-truth rules. Provide exact install, run, reset, seed, test, lint, typecheck, and build commands. Verify the application in a clean local setup, not only builder preview.

### Rendering and performance architecture

- Lazy-load pack routes and heavy visualization libraries.
- Virtualize long event streams, file lists, findings, and tables without breaking keyboard navigation or screen-reader summaries.
- Move expensive graph layout or large parsing work off the main thread where practical.
- Reserve dimensions for async panels and charts to prevent layout shifts.
- Keep the shell and current job status responsive while a large visualization renders.
- Persist panel dimensions with safe min/max bounds; never let a collapsed or resized panel make its content unreachable.

---

## 5. Users, roles, and permissions

No application account system is required. Review Studio is a single-user local product.

Local permission boundary:

- **Local operator:** may select a workspace, run read-only allowlisted actions, view local history, and export artifacts.
- **Confirmed external writer:** same operator after a per-action preview and explicit confirmation; may submit selected GitHub comments or a review through a configured credential adapter.
- **Demo operator:** may run deterministic fixtures only; generated evidence remains labeled as demo.

Permission matrix:

| Capability | Local operator | Confirmed external writer | Demo operator |
|---|---:|---:|---:|
| View workspace and history | Yes | Yes | Fixture only |
| Run read-only action | Yes | Yes | Fixture only |
| Cancel own local job | Yes | Yes | Yes |
| Export local result | Yes | Yes | Demo-labeled only |
| Draft GitHub comment | Yes | Yes | Fixture only |
| Submit GitHub comment or review | No | Yes, after confirmation | No |
| Execute arbitrary command | No | No | No |
| Mutate Git or repository | No | No | No |
| Administer other users | Not applicable | Not applicable | Not applicable |

Enforce this boundary in trusted backend logic, not only by hiding buttons.

---

## 6. Main user journeys

### 1. First-use journey

User installs the package, opens a repository, and runs `review-studio --demo`. CLI prints detected workspace and local URL, then opens the dashboard. Overview shows an explicit Demo Mode banner, fictional repository context, and the five-lane Review Runway containing all nine packs without reducing them to a repetitive card grid. An onboarding checklist leads the user through `workspace.inspect`, live events, structured evidence, and a demo-labeled Markdown report. Failure to open a browser leaves the printed URL usable.

### 2. Primary workflow

User runs `review-studio` from a real repository. Dashboard loads repository context. User chooses a pack and action, inspects scope and availability, supplies validated options, previews the operation, and starts it. A job appears in the global tray. Live output and progress stream to the detail view. Completion shows status, exit code, metrics, findings, visuals, provenance, and artifacts. User exports the result or returns to history.

### 3. PR visual review journey

User opens Pack 1 and selects a fixture or available PR analysis result. File tree and diff load. User switches among heatmap, dependency graph, related-code graph, coverage overlay, complexity treemap, security map, and timeline. Selecting a node focuses the matching file and hunk. User generates or edits a PR summary, drafts comments from findings, previews Markdown, and sees the confirmation contract. Without a configured GitHub writer the final submit action is blocked with a clear configuration path.

### 4. Review and update journey

User reopens an existing review session, adjusts filters, edits summary and comment drafts, changes selected findings, and regenerates only derived fixture artifacts. Immutable completed job evidence remains unchanged. New exports receive new identifiers and provenance.

### 5. Failure-recovery journey

If a handler is unavailable, input is invalid, SSE disconnects, the server restarts, a job times out, output reaches its cap, or an artifact fails, the dashboard names the failure and preserves recoverable state. SSE reconnects using the last event ID. Jobs interrupted by restart become failed or unknown according to recorded state. Safe retry creates a linked new job. User input and drafts survive reload.

### 6. Data-ownership journey

User exports selected jobs and settings, downloads artifacts, changes retention, deletes individual review drafts, or resets all local data after typed confirmation. Deletion never touches repository files. Backup and restore validate schema and reject unsafe paths.

### 7. External-write trust journey

User opens GitHub review composer, selects drafts, chooses a review event, and opens confirmation. Confirmation shows repository owner/name, PR number, base/head revisions, comment targets, Markdown, count, and credential source. Submission remains impossible without a configured real adapter. Partial failures show which comments succeeded and prevent duplicate resubmission using idempotency data.

---

## 7. Experience architecture, navigation, and screen composition

Create the information architecture before implementing components. Review Studio's mental model must remain visible throughout the product:

```text
Workspace
  -> review lane
     -> pack
        -> action
           -> job
              -> evidence
                 -> decision, draft, or export
```

Users should always know which repository snapshot they are inspecting, what question the current pack answers, whether an action is available, what is running, and whether displayed evidence is current.

### Review lanes and nine-pack organization

Keep all nine agreed packs, grouped into five visual review lanes to reduce navigation overload:

1. **Change Intelligence / purple** — PR Review; Complexity.
2. **Quality Evidence / blue** — Tests; Lint.
3. **Maintainability / pink** — Dead Code and Dependencies; Types and Documentation.
4. **Protection and Operations / orange** — Security; Runtime Failures.
5. **Readiness / green** — Verification and Release Readiness.

The lane is navigation and visual identity, not status. A green Readiness lane does not imply that the release is ready. Status remains a separate labeled semantic system.

### Route map

Implement stable, deep-linkable routes equivalent to:

```text
/
/overview
/packs/pr
/packs/tests
/packs/lint
/packs/complexity
/packs/dependencies
/packs/security
/packs/types-docs
/packs/runtime
/packs/verification
/reviews/:reviewSessionId
/jobs/:jobId
/history
/reports
/settings
/help
```

Use URL search parameters for selected file, hunk, visualization lens, finding, tab, and shareable filters. Browser back/forward must restore meaningful context without replaying actions.

### Global application shell

The desktop shell has three persistent concepts, not three permanently visible panels:

- **Left navigation rail:** 248px preferred width; typographic Review Studio wordmark, Overview, five grouped review lanes containing nine packs, History, Reports, Settings, Help. Collapse to a 72px labeled-icon rail only when the user chooses it or space requires it.
- **Workspace bar:** 64px preferred height above the main stage; canonical repository name/path, branch, short revision, dirty state, live/demo provenance, capability summary, global search/command entry, and job-dock trigger.
- **Main stage:** flexible evidence canvas with 32px desktop gutters. It may use the full available width for diffs, graphs, tables, and logs; do not force dense work into a narrow marketing-page container.
- **Job dock:** a global 360px right drawer or bounded bottom dock opened on demand. It shows running jobs and recent failures without permanently shrinking the main stage.

```text
┌──────────────────────┬──────────────────────────────────────────────────────┐
│ Review Studio             │ Workspace / branch / revision       Search   Jobs   │
│                      ├──────────────────────────────────────────────────────┤
│ Overview             │                                                      │
│ CHANGE               │                    Main stage                        │
│   PR Review          │         pack, evidence, result, or history           │
│   Complexity         │                                                      │
│ QUALITY              │                                                      │
│   Tests              │                                                      │
│   Lint               │                                                      │
│ ...                  │                                                      │
└──────────────────────┴──────────────────────────────────────────────────────┘
```

Keep global controls stable across routes. Do not move repository selection, job access, or primary navigation between pages.

### Overview — the Review Runway

Do not use nine identical cards. Build an editorial, highly legible overview with this reading order:

1. **Repository orientation:** repository, branch/revision, dirty state, live/demo mode, last refresh, and one clear refresh action.
2. **Continue where you left off:** one active or most relevant review/job, only when real state exists.
3. **Review Runway:** five full-width chromatic lane bands. Inside each band, show its numbered packs as structured rows with the question each pack answers, capability state, latest evidence time, unresolved count when real, and one clear entry action.
4. **Active execution:** compact running-job list with current phase and progress.
5. **Recent evidence:** chronological results with revision, freshness, and outcome—not decorative trend cards.

The runway is the product's primary visual signature. It should feel like a confident editorial index, not a bento grid or SaaS analytics template.

### Pack-page template

Every pack route uses the same spatial grammar:

1. **Lane band:** a full-width colored orientation band with pack number, pack name, one-sentence review question, current repository snapshot, and at most one primary action.
2. **Action ledger:** a vertical list or table of actions. Each row shows purpose, availability, required input, read/write class, last result, expected outputs, and a near-black Run button. Avoid a grid of identical action cards.
3. **Evidence stage:** the most recent or selected result, using pack-specific visualization plus shared findings, provenance, and artifacts.
4. **History strip:** recent relevant jobs and comparison entry point.

Use progressive disclosure. First show what matters for choosing and understanding an action; keep raw options and advanced settings in a secondary sheet or expandable region.

### Required interfaces

1. **Launch CLI** — workspace selection, flags, startup diagnostics, URL, graceful shutdown.
2. **Overview** — Repository orientation, Review Runway, active execution, recent evidence, onboarding, demo disclosure.
3. **Pack 1: PR Review** — action ledger, PR context, diff workspace, lenses, findings, summary, checklist, comments.
4. **Pack 2: Tests** — affected-test map, coverage tree, proposals, failure lab, run results.
5. **Pack 3: Lint** — current gate, comparison, trends, rule and file ledger.
6. **Pack 4: Complexity** — ranked hotspots, treemap, source metrics, refactor plan.
7. **Pack 5: Dependencies** — dead-code graph, package usage, vulnerabilities, upgrade plan.
8. **Pack 6: Security** — redacted findings, evidence, validation, remediation, pre-commit preview.
9. **Pack 7: Types and Docs** — strictness, findings, missing docs, proposed diffs.
10. **Pack 8: Runtime** — importer, clusters, timeline, traces, hypotheses, links.
11. **Pack 9: Verification** — check discovery, command approval, receipt, freshness, readiness gates.
12. **Review session** — persistent PR/change context, synchronized source and evidence, editable summary/checklist/comments.
13. **Job detail** — status, current phase, output, results, artifacts, provenance, errors, retry/cancel.
14. **History** — filters, search, comparison, stale state, bulk export/delete.
15. **Reports** — artifact ledger, preview, checksum, provenance, download, retention.
16. **Settings** — storage, retention, concurrency, theme, GitHub/AI adapter status, privacy, diagnostics.
17. **Help** — setup, action meaning, status glossary, trust model, keyboard shortcuts, troubleshooting.

### PR workspace — source, lens, evidence

The PR workspace is the deepest desktop surface. Its default wide-screen composition is:

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ PR title / base → head / risk factors / checks / primary review actions    │
├───────────────┬───────────────────────────────────────┬─────────────────────┤
│ Files         │ Diff or selected visual lens          │ Evidence inspector  │
│ 240–300px     │ min 560px, flexible                   │ 320–420px           │
│ filters       │ Diff · Heatmap · Dependency · Related │ finding / summary   │
│ changed tree  │ Coverage · Complexity · Security      │ checklist / comment │
│ symbols       │ Timeline                              │ provenance          │
└───────────────┴───────────────────────────────────────┴─────────────────────┘
```

- All three regions are resizable within safe minimum and maximum widths.
- Each region can collapse, but an always-visible control restores it.
- The center lens bar uses text labels; do not rely on icons alone.
- Selecting a graph node, heatmap cell, timeline event, coverage line, finding, or comment target synchronizes all applicable regions.
- Focus mode expands the center canvas without losing a route back to files and evidence.
- Summary, checklist, and comment drafts persist across lens changes and reloads.
- The GitHub composer appears in the evidence inspector or a deliberate wide drawer, never a tiny modal.

### Job detail — execution becomes evidence

During execution, prioritize current phase, progress, safe cancellation, elapsed time, and live output. After completion, prioritize summary, findings, visualizations, artifacts, and freshness; move raw output into a retained **Execution transcript** section instead of letting the terminal dominate forever.

Job detail reading order:

1. status and action identity;
2. repository snapshot and freshness;
3. current phase/progress or completion summary;
4. findings and visual evidence;
5. artifacts and decision/export actions;
6. execution transcript;
7. provenance and technical diagnostics.

### Job console behavior

- Use a near-black terminal surface inside the light canvas, making execution visually distinct from analysis.
- Separate `All`, `stdout`, `stderr`, `warnings`, and `events` tabs.
- Show sequence number and timestamp without requiring color.
- Follow-tail by default with explicit pause/resume.
- Provide search, wrap, copy selected, copy visible, and download.
- Show truncation with retained bytes/lines and complete-output digest.
- Preserve the user's scroll position when new lines arrive while follow-tail is paused.
- Rate-limit screen-reader announcements to meaningful phase changes, warnings, and terminal status.

### Interaction and state architecture

Every route and reusable component must specify:

- loading or skeleton state with reserved dimensions;
- useful empty state explaining why it is empty;
- no-results state that preserves filters and offers recovery;
- unavailable prerequisite with exact setup path;
- blocked or permission-denied state;
- disconnected/reconnecting state;
- stale evidence state;
- partial success or partial external-write state;
- fatal error with correlation ID and actionable recovery;
- cancelled/timed-out state;
- safe retry behavior;
- demo provenance.

Never use generic `Something went wrong` copy. Never show a disabled control without an adjacent reason or discoverable explanation.

### Responsive composition

- **Wide desktop, 1440px and above:** full navigation rail; PR three-region layout; optional job dock; generous 32px gutters.
- **Desktop, 1200–1439px:** 224px navigation; evidence inspector may narrow or become an overlay drawer; primary workflow stays side by side.
- **Tablet, 768–1199px:** navigation becomes an accessible drawer; pack stages use two regions; evidence inspector becomes a bottom or right sheet with persistent tabs.
- **Narrow, 320–767px:** single-column monitoring and decision flow. Repository orientation, status, summary, comments, and actions appear before deep visualizations. File navigation and evidence use full-height drawers. Diffs, code, and wide tables scroll inside bounded regions without creating page-level horizontal overflow.

Responsive behavior must follow content priority, not merely stack desktop columns in source order.

---

## 8. Design direction, visual system, and UX quality gates

### Design thesis — Review Studio Evidence Studio

Interpret the supplied `DESIGN-webflow.md` as source evidence, not as a marketing-page template to clone. Review Studio should feel like a professional review studio: a generous white evidence canvas, precise near-black typography and actions, full-surface chromatic lane moments, disciplined technical data, and very little ornamental chrome.

The creative tension is **editorial orientation plus engineering precision**:

- editorial lane bands make nine packs understandable at a glance;
- an engineered app shell keeps repository context and jobs stable;
- evidence surfaces use neutral canvas and hairlines so code and findings remain primary;
- color identifies review domains, while semantic status remains explicit and separate;
- the execution terminal is a deliberate near-black inset within the white workspace;
- the signature Evidence Ribbon connects source -> observation -> finding -> decision for selected evidence.

The interface must be memorable because of its information architecture, typography, and synchronized evidence—not gradients, card volume, or decorative motion.

### Design-source governance

- Record the supplied Webflow-inspired document as the source in `docs/design-system/SOURCE-NOTES.md`.
- Label exact observed values separately from Review Studio adaptations.
- Do not reproduce Webflow logos, proprietary artwork, page composition, or brand claims.
- Do not claim ownership of `WF Visual Sans Variable` or ship it unless a licensed font file is supplied.
- Use a typographic `Review Studio` wordmark until an approved logo asset exists. Do not invent a generic shield, code bracket, robot, or gradient logo.
- Keep all rules below self-contained so the project remains buildable if the external source file is unavailable later.

### Visual taste dials

Use these as the chosen direction:

| Dial | Review Studio setting | Meaning |
|---|---|---|
| Design variance | Medium-high | Editorial lane rhythm and asymmetric evidence layouts, without experimental navigation. |
| Visual density | High but layered | At least three meaningful context signals on major screens; progressive disclosure prevents overload. |
| Motion intensity | Low | Motion explains continuity, running state, and panel changes only. |
| Art direction | Medium | Strong typography and full-color bands; no decorative imagery. |
| Implementation clarity | Very high | Every layout and state is componentized and testable. |
| Image usage | Very low | Code, diffs, graphs, logs, and reports are the visual material. |
| Spacing generosity | Medium-high | Dense data inside generous page rhythm and clear region boundaries. |

### Primitive color palette

Use these supplied values as primitives:

| Token | Value | Role |
|---|---:|---|
| `black` | `#080808` | Primary action, headline ink, terminal canvas. |
| `ink-strong` | `#222222` | Strong secondary ink. |
| `body` | `#363636` | Default body text. |
| `body-mid` | `#5a5a5a` | Secondary text. |
| `mute` | `#898989` | Muted metadata after contrast validation. |
| `mute-soft` | `#ababab` | Placeholder or disabled support text; never essential text on white without validation. |
| `hairline` | `#d8d8d8` | Dividers, input and surface borders. |
| `canvas` | `#ffffff` | Default light canvas and surface. |
| `purple` | `#7a3dff` | Change Intelligence lane. |
| `pink` | `#ed52cb` | Maintainability lane. |
| `blue` | `#3b89ff` | Quality Evidence lane. |
| `blue-deep` | `#006acc` | Emphasis links where contrast passes. |
| `blue-info` | `#146ef5` | Information semantic. |
| `orange` | `#ff6b00` | Protection and Operations lane. |
| `green` | `#00d722` | Readiness lane and success primitive, distinguished by context and labeling. |
| `yellow` | `#ffae13` | Warning primitive. |
| `red` | `#ee1d36` | Error, destructive, and critical primitive. |

### Semantic color rules

- Primary actions are always near-black on light surfaces. Chromatic lane colors are not button colors.
- Secondary actions use white, ink, and a hairline border.
- Lane color appears in Overview bands, pack orientation bands, selected lane navigation, and bounded visualization series—not everywhere on the page.
- Findings and job states use semantic tokens with icon, text, and shape. Never infer severity from a pack color.
- Green lane identity never replaces an explicit `ready`, `blocked`, or `unknown` label.
- Red is reserved for actual error, destructive, critical, or high-severity meaning. Do not use red as a pack brand.
- Use no sixth decorative accent and no one-off hex values inside feature components.
- Build chart palettes from the five accents plus neutrals. When five colors are insufficient, use tints, patterns, line styles, or grouping before inventing hues.

### Light and dark themes

The default theme is **light**, because the supplied system's defining quality is a white canvas against near-black ink.

Dark mode is required but must be designed as a semantic remap, not a CSS inversion:

- dark canvas uses `black`;
- raised surfaces are generated through documented `color-mix(in oklch, ...)` relationships between black and white;
- primary action polarity flips to white surface with black text where needed;
- borders, muted text, diff colors, code syntax, and chromatic fills are retuned and contrast-tested independently;
- no feature component may branch on raw theme colors; it consumes semantic tokens only;
- include side-by-side theme specimens for every semantic state and visualization family.

### Typography

Use `WF Visual Sans Variable` only when licensed files are explicitly supplied. Otherwise use the source's documented open fallback: **Inter Variable** at weights 400, 500, 550 where supported, and 600. This is a grounded exception to the usual anti-generic-font rule; its restrained weight, tracking, and hierarchy must carry the identity. Use **Inconsolata** or the existing licensed mono fallback for code, logs, hashes, commands, and technical captions. Do not fetch fonts from a runtime CDN.

Application type roles:

| Role | Size / line height | Weight | Use |
|---|---|---:|---|
| `app-display` | 44.8 / 46.6px | 600 | Overview or pack opening statement on wide screens only. |
| `page-title` | 32 / 41.6px | 500 | Route and workspace titles. |
| `section-title` | 24 / 31.2px | 500 | Major evidence sections. |
| `subsection-title` | 20 / 28px | 500 | Panels and grouped controls. |
| `eyebrow` | 15 / 19.5px, `1.5px` tracking | 500 | Uppercase lane and section labels. |
| `eyebrow-small` | 12 / 12px, `0.6px` tracking | 500 | Compact metadata labels. |
| `body` | 16 / 25.6px | 400 | Default prose and form content. |
| `body-strong` | 16 / 25.6px | 500 | Emphasis and action labels. |
| `body-small` | 14 / 22.4px | 400 | Dense tables and secondary content. |
| `caption` | 12.8 / 15.36px | 550 | Badges and short metadata. |
| `mono-caption` | 12 / 18px | 400 | Technical metadata; not long prose. |

- Weight ceiling is 600; do not use 700–900.
- Use negative tracking only at display sizes. Do not compress body or code text.
- Use uppercase eyebrows sparingly to establish structure, not on every tiny component.
- Use tabular numerals for aligned metrics and durations.
- Use `text-wrap: balance` for short headings and `text-wrap: pretty` for prose where supported.
- Preserve code identifiers and hashes in left-to-right isolated spans inside Arabic or RTL content.

### Spacing, shape, and elevation

Use a 4px base rhythm:

```text
2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64px
```

The first eight values are supplied source tokens; 40, 48, and 64 are Review Studio composition extensions on the same grid.

- Desktop page gutter: 32px; wide editorial separation: 48–64px.
- Tablet gutter: 24px.
- Narrow gutter: 16px.
- Form/control gap: 8–12px.
- Standard component padding: 12px vertical and 16–20px horizontal.
- Evidence panel padding: 20–24px.
- Lane-band padding: 32px desktop, 24px tablet, 20px narrow.

Radius scale:

- 0px for full-width bands, tables, and strong structural regions;
- 2px for tight inline markers;
- 4px for buttons, inputs, badges, tabs, and compact controls;
- 8px for panels, dialogs, and the few true cards;
- full radius only for genuinely circular icon controls or avatars—not CTAs or status pills.

Elevation rules:

- Use flat canvas plus hairline dividers for most structure.
- Use a restrained five-stop layered shadow only for the open job dock, floating inspector, selected featured panel, or modal.
- Do not put shadows on every card or row.
- Use the strong modal shadow only for blocking dialogs and external-write confirmation.

### Core components and patterns

Build reusable components with default, hover, pressed, focus, selected, disabled, loading, success, warning, and error states where applicable:

- `AppShell`
- `WorkspaceBar`
- `ReviewLaneNav`
- `ReviewRunway`
- `LaneBand`
- `PackHeader`
- `ActionLedger` and `ActionRow`
- `JobDock` and `JobMiniRow`
- `StatusBadge`
- `CapabilityBadge`
- `EvidenceRibbon`
- `MetricStrip`
- `FindingLedger` and `FindingRow`
- `EvidenceInspector`
- `DataCanvas`
- `VisualizationLensBar`
- `ExecutionTranscript`
- `ArtifactLedger`
- `ProvenancePanel`
- `ReviewComposer`
- `ExternalWritePreview`
- `ConfirmationReceipt`
- `EmptyState`, `UnavailableState`, `ErrorState`, and `StaleState`

Component principles:

- Prefer rows, bands, split panes, and dividers over indiscriminate cards.
- A surface exists only when it groups controls, establishes hierarchy, scrolls independently, or needs elevation.
- Buttons communicate action hierarchy; color bands communicate domain identity.
- Icon-only controls require a familiar icon, accessible name, tooltip, and 44×44px target.
- Use one consistent outline icon family. Never use emoji as interface icons and never draw decorative SVG scenes.
- If a value is unavailable, show an honest unknown or placeholder label. Do not invent metrics, users, reviews, quotes, or trends.

### Evidence Ribbon — signature detail

Make one detail exceptional: a compact, synchronized Evidence Ribbon that communicates the chain behind the selected result:

```text
source file / command / report
  -> observation
     -> normalized finding
        -> confidence and verification
           -> proposed decision, comment, or artifact
```

Each segment is selectable, keyboard reachable, and linked to the corresponding source, finding, visual, or draft. It must remain useful, not decorative. On narrow screens it becomes a vertical disclosure list.

### Buttons and forms

- Primary: `#080808` background, white text, 4px radius, 12px × 20px padding, 16px/500 label.
- Secondary: white background, ink text, 1px hairline border, same geometry.
- Quiet/text action: ink text with a restrained underline or directional icon; never a colorful pseudo-link.
- Destructive: semantic red treatment used only after intent is clear.
- Inputs: white canvas, ink text, hairline border, 4px radius, persistent label, adjacent helper/error text.
- Focus rings must be clearly visible on white, dark, and chromatic surfaces and must not rely on subtle shadows alone.
- Never use chromatic pack colors for primary Run, Save, Submit, or Confirm buttons.

### Visualization and data-display rules

Every visualization starts with a review question. If the chart cannot answer a concrete question, use a table, list, or prose summary instead.

- Diff: readable line numbers, additions/deletions beyond color alone, sticky file/hunk context, comment targets, wrap control.
- Heatmap: labeled scale, sortable table equivalent, selectable cells, no rainbow gradient.
- Dependency and related-code graphs: progressive disclosure, bounded neighborhoods, typed edges, search, keyboard selection, and an adjacent inspector.
- Coverage overlay: covered, partial, uncovered, excluded, and unknown use color plus pattern/icon/label.
- Complexity treemap: area and color encode separately documented values; provide ranked table.
- Security map: never reveal secret values; severity uses semantic treatment.
- Timeline: clear chronology, event type, revision, and source; aggregation when dense.
- Metrics: use compact strips only for real decision-relevant values. No vanity counters.
- Tables: sticky headers where useful, column visibility controls, row focus, sorting/filter disclosure, and virtualization for large data.

Show title, question answered, legend, unit, metric definition, freshness, source, completeness, unsupported data, and truncation. Preserve selected entities, zoom, and filters when switching synchronized lenses. Export structured JSON and SVG when supported; PNG is optional and never required for verification.

Centralize ECharts and Cytoscape themes in the design system. Do not configure visual colors ad hoc in pack components.

### Motion and feedback

- Use one restrained shell-entry sequence, not scattered fade-up animations on every card.
- Interaction feedback should usually complete in 120–200ms; larger panel transitions may use 200–280ms.
- Motion must communicate continuity, hierarchy, progress, or cause and effect.
- Progress animation must not imply measured progress when only an indeterminate state exists.
- Animations are interruptible and use transform/opacity where practical.
- Respect `prefers-reduced-motion`; replace movement with immediate state changes and preserve meaning.
- Do not animate charts merely for spectacle or delay access to their values.

### Anti-generic design guardrails

Do not build:

- a dark cyber-neon dashboard by default;
- a purple/blue gradient background;
- a bento grid of nine near-identical pack cards;
- rounded cards with colored left borders;
- giant marketing headlines inside working routes;
- glassmorphism across the shell;
- decorative stock imagery or fake product illustrations;
- an icon before every label;
- invented activity, statistics, users, quotes, or repository evidence;
- rainbow charts where five system colors and neutral variations suffice;
- multiple competing primary buttons in one region;
- hover-only controls or unlabeled icon actions;
- a terminal aesthetic applied to all text merely because this is a developer tool.

One strong lane system and one excellent Evidence Ribbon are preferable to dozens of decorative details.

### Design exploration before full implementation

Before building all routes, create three lightweight composition studies using the same supplied tokens and real deterministic fixture content:

1. **Evidence Runway** — editorial Overview, balanced PR workspace, inspector on the right. This is the recommended baseline.
2. **Inspector First** — slightly denser result-led composition with persistent evidence inspector.
3. **Command Flow** — action-led pack composition emphasizing preview -> run -> result continuity.

Show at least Overview, PR workspace, and running Job Detail for each study. These are composition variations, not three unrelated visual brands. Compare them against hierarchy, comprehension, evidence traceability, accessibility, responsive behavior, implementation risk, and originality. If live feedback is available, present the comparison before full implementation. Otherwise select the strongest composition—defaulting to Evidence Runway—record the decision in `DESIGN-DECISIONS.md`, and proceed without blocking.

Use actual fixture labels and realistic bounded content. Do not use Lorem Ipsum or decorative fake metrics.

### UX and accessibility quality gates

Before accepting the design:

- normal text contrast is at least 4.5:1 and large text/meaningful graphics meet applicable contrast;
- focus is visible in every theme and on every lane color;
- keyboard order matches visual order across shell, split panes, lenses, tables, drawers, and dialogs;
- primary touch targets are at least 44×44px;
- color is never the only status, severity, diff, graph, or selection cue;
- every async surface reserves space and covers loading, empty, unavailable, partial, failed, disconnected, stale, and success states;
- forms preserve drafts, show persistent labels, place errors near fields, and focus the first invalid field when appropriate;
- route changes preserve relevant filters, selections, scroll, and drafts;
- charts have labels, units, descriptions, keyboard access, and table equivalents;
- long lists and graphs are bounded or virtualized without hiding evidence;
- mobile source order follows decision priority;
- English, Arabic, RTL, and mixed-direction code are visually tested;
- dark mode is independently contrast-tested rather than assumed from light mode;
- reduced motion retains understandable state transitions.

### CLI requirements

- Accessible plain-text output.
- Stable exit codes.
- `--help` and `--version`.
- No color-only meaning; honor `NO_COLOR`.
- Machine-readable startup data through `--json` where practical.
- Helpful errors naming invalid path, port, data directory, or missing runtime.

---

## 9. Data model

Use SQLite with migrations. Define at least these entities:

- **Workspace** — `id`, canonical path hash, display path, repository root, repository identity, branch, revision, worktree digest, dirty flag, detection JSON, created/updated/lastOpened timestamps. Do not persist credential-bearing remote URLs.
- **Module** — stable ID, title, description, order, enabled state.
- **ActionDefinitionSnapshot** — action ID, module ID, schema version, metadata JSON, read/write class, handler state, created timestamp. Runtime registry remains code-owned; snapshots preserve job provenance.
- **Job** — UUID, workspace ID, action ID, predecessor ID, idempotency key, status, progress, validated input JSON, repository-state JSON, handler version, demo flag, queued/started/finished timestamps, exit code, error code, summary JSON, output truncation metadata, version.
- **JobEvent** — job ID, monotonic sequence, event type, stream, level, message, structured data JSON, timestamp.
- **Finding** — job ID, stable finding key, severity, category, title, explanation, evidence JSON, confidence, verification state, impact, recommendation, provenance JSON, status.
- **Visualization** — job ID, kind, title, schema version, data JSON or artifact reference, source finding IDs, generated timestamp.
- **Artifact** — job ID, safe name, media type, relative storage path, byte size, SHA-256, provenance, retention state, incomplete flag, created timestamp.
- **ReviewSession** — workspace ID, source kind, source reference, base/head revisions, risk JSON, summary draft, checklist JSON, status, created/updated timestamps.
- **CommentDraft** — review session ID, target path, side, line or hunk reference, body, source finding ID, provenance, verification state, selected flag, local status, remote ID/URL, version, timestamps.
- **VerificationReceipt** — workspace ID, repository-state JSON, selected checks JSON, status, gaps JSON, report artifact ID, created timestamp.
- **ReleaseEvaluation** — workspace ID, policy digest, repository-state JSON, overall status, gates JSON, gaps JSON, report artifact ID, created timestamp.
- **Setting** — key, non-secret JSON value, updated timestamp.
- **AuditEvent** — immutable event type, actor class, target type/ID, metadata with redaction, timestamp.

Use explicit enums and validate transitions. Completed jobs and their evidence are immutable; mutable review drafts use optimistic concurrency.

```mermaid
erDiagram
  WORKSPACE ||--o{ JOB : runs
  MODULE ||--o{ ACTION_DEFINITION_SNAPSHOT : groups
  ACTION_DEFINITION_SNAPSHOT ||--o{ JOB : describes
  JOB ||--o{ JOB_EVENT : emits
  JOB ||--o{ FINDING : produces
  JOB ||--o{ VISUALIZATION : produces
  JOB ||--o{ ARTIFACT : produces
  JOB o|--o{ JOB : retries
  WORKSPACE ||--o{ REVIEW_SESSION : owns
  REVIEW_SESSION ||--o{ COMMENT_DRAFT : contains
  FINDING o|--o{ COMMENT_DRAFT : supports
  WORKSPACE ||--o{ VERIFICATION_RECEIPT : receives
  WORKSPACE ||--o{ RELEASE_EVALUATION : evaluates
  ARTIFACT o|--o{ VERIFICATION_RECEIPT : documents
  ARTIFACT o|--o{ RELEASE_EVALUATION : documents
```

Index common queries: workspace plus time, action plus status, job plus event sequence, finding severity/category, review session source reference, and artifact retention.

---

## 10. Backend, APIs, authentication, jobs, and files

### Authentication and local-session protection

No user account authentication. Generate a high-entropy per-launch session token. Use same-origin HTTP, strict Host and Origin validation, CSRF protection for mutations, secure response headers, and loopback-only binding. Never put secrets in URLs after initial bootstrap; exchange any bootstrap token for an HttpOnly SameSite session cookie where practical.

### Required API surface

Implement typed request, response, and error models for:

```text
GET    /api/health
GET    /api/session
GET    /api/workspaces/current
POST   /api/workspaces/refresh
GET    /api/modules
GET    /api/actions
GET    /api/actions/{action_id}
POST   /api/actions/{action_id}/validate
POST   /api/jobs
GET    /api/jobs
GET    /api/jobs/{job_id}
GET    /api/jobs/{job_id}/events
POST   /api/jobs/{job_id}/cancel
POST   /api/jobs/{job_id}/retry
GET    /api/jobs/{job_id}/findings
GET    /api/jobs/{job_id}/visualizations
GET    /api/jobs/{job_id}/artifacts
GET    /api/artifacts/{artifact_id}/download
GET    /api/review-sessions
POST   /api/review-sessions
GET    /api/review-sessions/{session_id}
PATCH  /api/review-sessions/{session_id}
POST   /api/review-sessions/{session_id}/comments
PATCH  /api/comment-drafts/{comment_id}
DELETE /api/comment-drafts/{comment_id}
POST   /api/review-sessions/{session_id}/submission-preview
POST   /api/review-sessions/{session_id}/submit
GET    /api/history/export
GET    /api/settings
PATCH  /api/settings
POST   /api/data/export
POST   /api/data/import
DELETE /api/data
```

All errors use:

```json
{
  "error": {
    "code": "STABLE_MACHINE_CODE",
    "message": "Actionable human message",
    "details": {},
    "retryable": false,
    "correlationId": "uuid"
  }
}
```

### Job and event contracts

`POST /api/jobs` accepts only an `actionId`, validated action options, repository-state acknowledgement when required, demo flag, and idempotency key. It never accepts executable text.

SSE event envelope:

```json
{
  "jobId": "uuid",
  "sequence": 17,
  "timestamp": "ISO-8601",
  "type": "progress|stdout|stderr|warning|finding|artifact|status|heartbeat",
  "level": "debug|info|warning|error",
  "progress": 42,
  "message": "Scanning changed files",
  "data": {}
}
```

Final result envelope:

```json
{
  "schemaVersion": 1,
  "jobId": "uuid",
  "actionId": "pr.analyze_local",
  "status": "succeeded",
  "exitCode": 0,
  "summary": {},
  "metrics": [],
  "findings": [],
  "visualizations": [],
  "artifacts": [],
  "error": null,
  "provenance": {
    "demo": false,
    "workspace": {},
    "handler": {},
    "inputs": []
  }
}
```

Visualization kinds: `diff`, `heatmap`, `dependency_graph`, `related_code_graph`, `coverage_overlay`, `treemap`, `security_map`, `timeline`, `table`, and `metrics`. Define JSON Schema or Pydantic models for each.

### Background work

Use an in-process bounded worker appropriate for one local user. No Redis or Celery. Persist job state before execution. Use a concurrency limit of two by default. Recover interrupted jobs on startup into `failed` or `unknown` with an explanation. Support cancellation and timeouts. Preserve ordered events and bounded output.

### Safe execution adapter

Provide an interface for later production handlers. The builder may implement only `workspace.inspect`, `workspace.git_status`, and deterministic fixture handlers.

Required execution controls:

- fixed executable resolution;
- fixed or schema-derived argument array;
- `shell=False` or direct async process execution;
- canonical validated working directory;
- minimal sanitized environment;
- timeout and cancellation;
- process-group handling by platform;
- stdout/stderr byte and line caps;
- ANSI handling and redaction;
- stable exit interpretation;
- artifact allowlist and path containment.

### Files and artifacts

Use OS application-data directories through `platformdirs`. Store SQLite, bounded logs, and artifacts under separate roots. Accept imported `.json`, `.ndjson`, `.txt`, `.log`, `.xml`, `.lcov`, and `.info` only where a fixture contract exists. Default maximum import size: 25 MiB. Default artifact size: 50 MiB. Validate filename, extension, media type, and content structure. Reject traversal, symlink escape, and archive extraction in this phase.

---

## 11. Offline, synchronization, and resilience

Review Studio is local-first and fully usable for the dashboard, fixtures, workspace inspection, history, and reports without network access. GitHub and remote AI actions require explicit network configuration.

- SQLite is the local source of truth.
- SSE reconnects using `Last-Event-ID` and replays persisted events.
- Duplicate job creation is blocked with idempotency keys.
- Server restart preserves completed history and review drafts.
- Running jobs interrupted by restart never become succeeded automatically.
- Corrupt imports are rejected with details and do not partially overwrite data.
- Failed exports use atomic temporary files and cleanup.
- Storage quota warnings appear before hard failure.
- Capability changes refresh without deleting history.
- Stale results remain inspectable but visibly stale.

---

## 12. Search, filters, reporting, and scale

Search jobs by action, module, repository display path, summary text, finding title, or artifact name. Filter by status, demo/live, branch, revision, severity, verification state, date, and stale state. Preserve filters in the URL.

PR findings filter by file, category, severity, confidence, verification state, and comment status. Graph views filter by changed-only, depth, relation type, risk, and language. Logs search client-side within loaded bounded chunks and server-side for persisted events.

Use pagination or virtualization beyond 50 rows, 500 findings, 1,000 log lines, or 500 graph nodes. Aggregate large graphs. Document practical initial limits:

- 2 concurrent jobs;
- 10,000 persisted events per job by default;
- 10 MiB retained console output per stream by default;
- 500 jobs or 30 days per workspace by default;
- 5,000 files in fixture visualization contracts;
- 2,000 graph nodes before mandatory aggregation.

Make formulas, inputs, freshness, unsupported data, and truncation visible.

---

## 13. Security and privacy

- Bind only to `127.0.0.1` or `::1` when explicitly supported and tested.
- Reject hostile Host and Origin values.
- Protect mutation endpoints from CSRF.
- Never execute user-supplied command strings.
- Never use a shell.
- Validate all paths against canonical workspace, data, import, and artifact roots.
- Treat repository files, logs, diffs, Markdown, ANSI sequences, imported JSON, and filenames as untrusted.
- Sanitize rendered Markdown and never render raw repository HTML.
- Redact credential-shaped values before storage, UI, export, or AI input.
- Never store GitHub or AI token values in SQLite, fixtures, logs, screenshots, or reports.
- Store only credential-source references and availability state.
- Add CSP, frame restrictions, MIME sniffing protection, referrer policy, and safe download headers.
- Rate-limit mutation endpoints and cap job concurrency.
- Require explicit confirmation for external writes and local data deletion.
- Maintain immutable audit events for submissions, confirmations, exports, and deletions.
- Never claim automatic security, correctness, or release guarantees.

Most sensitive data: private source code, diffs, logs, findings, local paths, and GitHub credentials. Source content remains local by default. Persist the minimum bounded evidence required for history. Allow configurable retention and complete local-data deletion without touching the repository.

Document residual risks: malicious local repository content, compromised local process, unsafe third-party analyzer, browser extension access, and user-approved external data transmission.

---

## 14. Accessibility and localization

Meet WCAG 2.2 AA for primary workflows:

- semantic landmarks, headings, tables, buttons, dialogs, and form labels;
- complete keyboard navigation and visible focus;
- focus management for drawers, dialogs, job completion, and errors;
- non-color status cues;
- sufficient contrast;
- reduced motion;
- 44×44px touch targets where applicable;
- responsive reflow to 320px;
- accessible chart descriptions and table alternatives;
- screen-reader summaries for graph selections and async job changes;
- no rapid announcement of every output line;
- keyboard shortcuts documented and disableable.

Primary language: English (`en`). Optional generated-summary language: Arabic (`ar`) with RTL support. Build locale infrastructure and fully test the PR summary editor, comment preview, status components, tables, charts, and mixed-direction code/Arabic text. Do not generate incomplete placeholder translations; English remains the complete interface until an Arabic UI locale is fully supplied.

---

## 15. Seed data and fixtures

Create deterministic fictional fixtures centered on repository `northstar-payments`, PR `#184`, and fictional developers Nadia Hassan, Omar Saleh, and Salma Nabil. Clearly label all people, repositories, commits, findings, comments, and output as fictional demo data.

Include:

- clean and dirty workspace snapshots;
- Git and non-Git folders;
- at least 30 jobs across every status;
- active, completed, cancelled, blocked, failed, stale, and retry-linked jobs;
- one example result for every action ID;
- PR with 20 changed files, multiple languages, migration, security warning, coverage regression, and test evidence;
- all visualization kinds with synchronized source references;
- verified, inferred, unknown, dismissed, and unverified findings;
- draft, selected, submitted, outdated-position, permission-denied, and partial-failure comment states;
- coverage, lint, complexity, dependency, vulnerability, secret, type, docs, runtime, verification, and release examples;
- bounded stdout/stderr streams and truncation example;
- report artifacts with valid checksums;
- empty states and unavailable prerequisites.

Provide `review-studio demo reset` or equivalent documented reset command.

---

## 16. Testing and verification

Create and run:

- Python unit tests for path validation, state transitions, redaction, action schemas, idempotency, freshness, event ordering, and artifact containment.
- Backend integration tests for migrations, jobs, SSE replay, cancellation, restart recovery, exports, imports, sessions, and API errors.
- Frontend unit/component tests for every shared job state, result renderer, visual fallback, confirmation dialog, and unavailable capability.
- Design-system tests that reject raw color values in feature components, validate primitive-to-semantic token mapping, and cover every shared component state.
- Visual-regression tests for Overview, one representative pack, PR Workspace, running Job Detail, and completed Job Detail in light and dark themes at 320px, 768px, 1200px, and 1440px viewports.
- End-to-end tests for CLI launch, first-use demo, real workspace inspection, job stream, cancellation, history, stale marking, report download, PR visual navigation, comment drafting, blocked GitHub submission, and data deletion.
- Accessibility tests with axe plus keyboard-only Playwright journeys.
- Interaction tests for split-pane resizing, pane collapse and restoration, focus mode, Job Dock behavior, route restoration, and chart-to-table alternatives.
- Layout tests proving that no primary action, status, evidence reference, or recovery control is lost or hidden by horizontal overflow at supported widths.
- Security tests for Host/Origin rejection, CSRF, traversal, symlink escape, Markdown sanitization, ANSI sanitization, output redaction, arbitrary action rejection, command-string injection, and secret persistence.
- RTL/mixed-direction layout tests for PR summary and comments.

### Product-critical tests

1. A dashboard request containing an unknown action ID or executable text cannot launch a process.
2. `workspace.git_status` uses a fixed argument array, runs with shell disabled, streams ordered events, and performs zero repository mutation.
3. SSE reconnect resumes after the last persisted event without duplicates or gaps.
4. Every fixture result and artifact remains visibly and structurally marked as demo.
5. A stale repository state never appears current or ready.
6. GitHub submission cannot occur without configured credentials, exact preview, and explicit confirmation.
7. Selecting a PR visualization node navigates to the linked file/hunk and evidence.
8. Path traversal and symlink escape cannot read or write outside authorized roots.
9. A clean setup can install, launch, run tests, build the frontend, and execute the first-use journey using documented commands.
10. Overview presents five distinct review lanes with nine discoverable packs; it does not regress into nine identical dashboard cards.
11. Lane color and operational status remain semantically separate, and every status remains understandable without color.
12. The Evidence Ribbon links source, observation, finding, confidence, and resulting decision or artifact in every representative result flow.
13. At 320px, 768px, 1200px, and 1440px, all primary workflows remain reachable by keyboard without clipped dialogs or inaccessible pane controls.

Record exact commands, results, and evidence paths. Do not mark complete while any critical test fails.

### Advanced engineering requirements

- Use SSE heartbeats and persisted sequence IDs.
- Define typed visualization schemas and version them.
- Keep analyzer contracts pluggable and deterministic.
- Inject filesystem, process, clock, Git, credential, network, and storage adapters for tests.
- Use bounded queues with backpressure; do not let a fast child process exhaust memory.
- Record hashes for action definitions, handler versions, repository state, and artifacts.
- Define cancellation behavior on macOS, Linux, and Windows; document unavoidable differences.
- Measure first dashboard content, 10,000-event rendering, graph rendering, and history queries. Set realistic budgets and document results.
- Build without telemetry. Provide opt-in local diagnostics export with redaction.

---

## 17. Documentation and deliverables

Create:

1. `README.md` with product summary, screenshots or ASCII layouts, prerequisites, architecture, exact setup, launch, demo, reset, test, lint, typecheck, and build commands.
2. `.env.example` with safe placeholders and descriptions; no secrets.
3. Database migrations and deterministic seed/reset scripts.
4. API reference with request, response, SSE, result, visualization, and error contracts.
5. Action registry reference listing every action ID, input schema, availability state, write classification, and expected outputs.
6. Mermaid architecture, data-flow, state-machine, and ER diagrams.
7. Security and threat-boundary document.
8. GitHub adapter and AI adapter contracts, including disabled/fallback behavior.
9. Accessibility, keyboard, responsive, and RTL notes.
10. Fixture provenance guide explaining every demo label.
11. Import/export, retention, backup, restore, and deletion documentation.
12. Test commands with actual results and any limitations.
13. Known limitations and explicitly deferred production handlers.
14. `docs/design-system/MASTER.md` as the accepted visual and interaction source of truth, including design thesis, theme rules, typography, primitives, semantic tokens, components, patterns, responsive behavior, and accessibility constraints.
15. `docs/design-system/SOURCE-NOTES.md` distinguishing facts observed in the supplied Webflow-inspired reference from Review Studio adaptations and new decisions. Do not claim official Webflow affiliation or copy proprietary assets.
16. Machine-readable design tokens plus generated CSS variables, with a documented primitive → semantic → component mapping and no duplicate hand-maintained palette.
17. `DESIGN-DECISIONS.md` containing the three initial composition studies, the evaluation rubric, the selected direction, rejected alternatives, and later material design decisions.
18. Component/state inventory and visual-QA evidence for the required routes, themes, viewport classes, loading states, empty states, errors, stale evidence, unavailable prerequisites, and long-content stress cases.
19. `CODEX-INTEGRATION-HANDOFF.md` naming exact files, interfaces, schemas, action IDs, tests, extension points, and accepted design invariants the later Codex phase must preserve.
20. Completion receipt listing built, verified, deferred, and failed items honestly.

Another developer must understand and run the project without the original conversation.

---

## 18. Implementation workflow

Work in this order. Do not skip phases.

1. Summarize requirements, constraints, trust boundaries, assumptions, and the **Before I build** block.
2. Extract the supplied design source into observed rules, Review Studio adaptations, primitive tokens, semantic tokens, typography, spacing, shape, and accessibility requirements. Establish the design-system source-of-truth files.
3. Define the mental model, route map, five-lane information architecture, user journeys, interface inventory, and low-fidelity responsive wireframes before styling screens.
4. Produce the three lightweight composition studies—Evidence Runway, Inspector First, and Command Flow—using identical fixture content and tokens. Compare them against comprehension, evidence traceability, density, task speed, distinctiveness, accessibility, and responsive resilience. Show the comparison when feedback is available; otherwise select Evidence Runway and record why.
5. Implement the accepted tokens, themes, foundations, shared components, Evidence Ribbon, state gallery, and responsive shell before feature-specific pages.
6. Finalize system architecture, threat boundaries, action registry, result/event/visualization schemas, data model, and frontend state ownership.
7. Build project foundation, dependency locks, CLI shell, local server, environment configuration, and design-token generation.
8. Build SQLite migrations, repositories, fixture seeds, reset, retention, storage adapter, job engine, event persistence, SSE, cancellation, restart recovery, and safe execution adapter.
9. Build the application shell, Review Runway Overview, Job Dock, Job Detail, History, Reports, Settings, and Help using the accepted design system.
10. Build all nine pack pages and every action state using deterministic fixtures and the shared pack-page grammar.
11. Build the PR source/lens/evidence workspace, visualizations, summary editor, checklist, comment composer, and confirmation contract.
12. Implement real `workspace.inspect` and `workspace.git_status` vertical slices without bypassing shared contracts.
13. Complete loading, empty, unavailable, stale, disconnected, failure, recovery, truncation, long-content, and partial-success states.
14. Run functional, visual-regression, responsive, accessibility, RTL, security, and performance verification; repair material failures before handoff.
15. Complete source notes, design decisions, API/action documentation, visual-QA evidence, Codex handoff, completion receipt, and clean-install verification.

At the end of each phase output:

```text
Phase N complete.
Implemented: ...
Tested: ...
Remaining: ...
Limitations: ...
Next phase: ...
```

Do not request confirmation for reversible details. Continue until the defined dashboard phase is complete.

---

## 19. Definition of done

The dashboard phase is complete only when:

- [ ] `review-studio` launches from any accessible folder and handles non-Git folders.
- [ ] Local server binds only to loopback and opens a usable dashboard.
- [ ] All nine packs and required routes exist.
- [ ] Overview uses the five-lane Review Runway and keeps all nine packs discoverable without a repetitive nine-card grid.
- [ ] The accepted Review Studio Evidence Studio direction is implemented: white evidence canvas, near-black navigation and primary actions, restrained lane-color surfaces, hairline structure, and purposeful terminal insets.
- [ ] Primitive, semantic, and component tokens have one source of truth; feature components do not introduce raw color values or parallel token sets.
- [ ] Lane colors remain categorical while success, warning, error, information, stale, unknown, and disabled states use dedicated semantic tokens plus text and icons.
- [ ] The Evidence Ribbon makes source → observation → finding → confidence → decision/draft/artifact traceable in representative flows.
- [ ] Every named button has a stable action ID or a documented UI-only view action.
- [ ] Every production action has typed schemas, availability state, demo behavior, and truthful unconfigured-live behavior.
- [ ] Real workspace inspection and fixed-argument Git status jobs work end to end.
- [ ] Live output, progress, statuses, exit code, errors, cancellation, retry, history, freshness, and artifacts work.
- [ ] PR workspace includes diff, heatmap, dependency graph, related-code graph, coverage overlay, treemap, security map, timeline, summary editor, checklist, and GitHub review composer.
- [ ] Visuals synchronize with source and provide accessible table alternatives.
- [ ] No arbitrary command input can launch a process.
- [ ] No demo output appears as real evidence.
- [ ] GitHub write controls require a real adapter, preview, and confirmation.
- [ ] SQLite migrations, seeds, reset, retention, export, import, and deletion work.
- [ ] Critical tests pass.
- [ ] Light is the default theme, dark is a deliberate semantic remap, and both pass representative visual and accessibility checks.
- [ ] Accessibility and responsive behavior are verified at 320px, 768px, 1200px, and 1440px, including keyboard operation, focus management, pane controls, chart alternatives, and reduced motion.
- [ ] Every interactive control is labeled, enabled for a real reason, or visibly unavailable with a reason; no dead controls or hover-only functionality remain.
- [ ] Visual-regression evidence covers Overview, a pack page, PR Workspace, running Job Detail, completed Job Detail, and critical state variants.
- [ ] Project runs outside builder preview from clean documented setup.
- [ ] Design-system source notes, accepted decisions, token documentation, component inventory, and visual-QA evidence are complete.
- [ ] `CODEX-INTEGRATION-HANDOFF.md` is complete and accurate.
- [ ] Known limitations name all deferred production handlers.

Output a completion receipt containing what was built, what was tested, what was deferred to Codex, residual risks, and the exact clean-start command.

---

## 20. Reversible defaults

- Working name: Review Studio.
- Command: `review-studio`.
- Default interface language: English.
- Optional generated-summary language: Arabic.
- Default visual direction: Review Studio Evidence Studio.
- Default overview composition: five-lane Review Runway.
- Default theme: light; dark available as a deliberate semantic remap.
- Default typefaces: Inter or a metrically compatible bundled/open sans-serif; Inconsolata or a compatible bundled/open monospace. Do not fetch fonts at runtime.
- Default live transport: SSE.
- Default database: SQLite.
- Default concurrent jobs: two.
- Default history retention: 30 days or 500 jobs per workspace.
- Default app-data location: OS-standard directory through `platformdirs`.
- Default network posture: denied except explicit GitHub or AI action.
- Default AI provider: none.

Record changes to these defaults. Do not weaken action allowlisting, repository isolation, evidence provenance, demo labeling, or confirmation requirements.

---

## Start now

Begin with the **Before I build** block:

1. Concise understanding of Review Studio.
2. Assumptions and reversible defaults.
3. Selected stack with exact resolved versions.
4. Design-source extraction: observed facts, Review Studio adaptations, palette mapping, typography, spacing, and semantic-token plan.
5. Interface and route inventory, five-lane information architecture, and responsive shell outline.
6. The three composition studies, comparison rubric, selected direction, and decision record.
7. Initial action, result, event, and visualization contracts.
8. Initial data model and local permission matrix.
9. Deferred production-handler boundary.
10. One genuinely blocking question, or `No blockers — starting implementation`.

Then begin Phase 1 and continue through completion.
