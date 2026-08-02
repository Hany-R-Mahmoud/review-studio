# Review Studio project reference

## Document purpose

This document records the product scope, decisions, feature packs, execution model, safety rules, and delivery split agreed during discovery. It is the reference for product design, dashboard construction, Python integration, review, and later planning.

`Review Studio` is a working product name and may be changed without altering the product contract.

## Product definition

Review Studio is a local repository review control center. A developer opens any folder or Git repository in a terminal and runs one command:

```bash
review-studio
```

Review Studio resolves the working directory, starts a local server bound to `127.0.0.1`, opens a browser dashboard, and exposes predefined review actions. Dashboard buttons invoke allowlisted Python handlers. Handlers run internal analysis or fixed CLI argument vectors, stream progress and output, persist results, and return structured findings and downloadable artifacts.

No remote hosting is required. Local analysis is the default. Network access occurs only for an explicitly configured integration such as GitHub or an optional AI provider.

## Problem and intended outcome

Repository review work is fragmented across terminal commands, GitHub pages, raw logs, coverage files, lint reports, security tools, and manually written summaries. Developers lose context switching between them and often cannot prove which checks ran against which repository state.

Review Studio provides one dashboard where a developer can:

- launch review and verification actions safely;
- observe queued, running, succeeded, failed, cancelled, blocked, unknown, and stale states;
- watch live stdout and stderr;
- inspect exit codes, progress, warnings, and actionable errors;
- explore visual representations of changes and related code;
- generate evidence-backed PR summaries and review reports;
- draft inline GitHub comments and submit a controlled review;
- download logs, JSON, Markdown, HTML, CSV, SVG, or other generated artifacts;
- revisit command and decision history bound to repository revision and worktree state.

## Primary workflow

1. Developer enters a folder or repository in a terminal.
2. Developer runs `review-studio`.
3. Review Studio detects repository context and opens the local dashboard.
4. Dashboard shows repository path, branch, revision, dirty state, tool availability, and recent jobs.
5. Developer opens one of nine review packs.
6. Developer selects a predefined action and reviews its exact scope and command preview.
7. Review Studio validates inputs and starts a job through an allowlisted handler.
8. Dashboard streams status, progress, stdout, stderr, findings, and artifacts.
9. Developer inspects results through tables, diffs, charts, graphs, and evidence views.
10. Developer exports a report, generates a PR summary, or explicitly submits selected comments to GitHub.
11. Review Studio stores job history and marks evidence stale when the repository state changes.

## Execution contract

The agreed execution path is:

```text
Dashboard action
API receives an action identifier and validated options
Action registry resolves one allowlisted Python handler
Handler runs internal Python logic or a fixed CLI argument vector
Job runner captures progress, stdout, stderr, exit code, and artifacts
Server streams structured events to the dashboard
Dashboard renders status, results, errors, visuals, and downloads
History binds the result to repository state
```

Important implementation decisions:

- Never execute command text supplied by a dashboard text field.
- Never use `shell=True`.
- Use `subprocess` argument arrays or `asyncio.create_subprocess_exec`.
- Resolve executable, arguments, working directory, timeout, environment, output limits, and artifact rules from an action definition.
- Validate project-relative paths against the selected workspace.
- Preview write-capable operations and require explicit confirmation.
- Keep read-only analysis and external write operations as separate action classes.
- Do not install tools, commit, push, merge, tag, publish, deploy, reset, clean, or rewrite history automatically.

## Nine consolidated product packs

### 1. PR review, visualization, and GitHub collaboration

Merged concepts: Muraqeb, PRLens, diffview, ProofReview, and PRBrief.

Required functions:

- analyze the current diff, staged diff, selected commit range, or GitHub PR;
- summarize what changed, why it matters, affected modules, tests, risks, migrations, rollout, and rollback;
- calculate an explainable risk score using change size, sensitive paths, dependencies, coverage, complexity, migrations, and security findings;
- display file-level and line-level findings with evidence, impact, confidence, reproduction or validation steps, and minimal fixes;
- generate English output by default with optional Arabic summary and complete RTL handling;
- save editable PR summaries and reviewer checklists;
- generate Markdown and self-contained HTML review reports;
- create GitHub inline-comment drafts from selected findings;
- preview and submit individual comments or a batched GitHub review only after explicit confirmation;
- support `COMMENT`, `REQUEST_CHANGES`, and `APPROVE` review events, while never auto-approving or auto-merging.

Required visuals:

- PR orientation and a compact metric strip for files, additions, deletions, commits, checks, and risk;
- changed-file tree and side-by-side or unified diff;
- change heatmap by file, symbol, risk, complexity, coverage, or security severity;
- import/dependency graph;
- related-code graph showing callers, callees, imports, exports, and modified symbols;
- coverage overlay on changed lines;
- complexity treemap;
- security-finding map;
- commit and change timeline;
- synchronized selection: clicking a visual item opens the relevant file, symbol, diff hunk, and findings.

Primary buttons:

- Analyze current diff
- Analyze GitHub PR
- Visualize PR
- Show change heatmap
- Show dependency graph
- Show related code
- Show coverage impact
- Show complexity hotspots
- Generate PR summary
- Open GitHub review composer
- Add inline comment
- Submit review to GitHub
- Export review report

### 2. Test impact, coverage, generation, and repair

Merged concepts: TestGap, testcov, TestSelect, TestCaseStudio, and TestFixLab.

Required functions:

- map changed files and symbols to direct, transitive, and risk-selected tests;
- explain why each selected or omitted test is connected to the change;
- parse supported coverage formats and highlight uncovered changed lines and branches;
- generate focused test proposals for normal, invalid, boundary, failure, and side-effect behavior;
- use the repository's existing test framework and conventions;
- record exact failing output, hypotheses, candidate patches, reruns, and regression evidence;
- separate verified evidence, inference, environmental failure, and unknown state;
- export test plans, coverage findings, commands, and outcomes.

Primary buttons:

- Select affected tests
- Analyze coverage
- Generate focused tests
- Diagnose failing test
- Run selected tests
- Export test report

### 3. Lint quality and change gate

Merged concepts: LintHistory and lintdiff.

Required functions:

- discover and run repository-owned lint scripts;
- import ESLint, Stylelint, or compatible structured reports;
- compare baseline and current reports;
- distinguish new, fixed, persistent, suppressed, and unparsed issues;
- show violation trends, per-rule distribution, and per-file heatmaps;
- recommend enforcement priorities without silently changing configuration;
- return stable CI-compatible status and structured output.

Primary buttons:

- Run lint
- Compare lint reports
- View lint history
- Evaluate lint gate
- Export lint report

### 4. Complexity and safe refactoring

Merged concepts: RefactorScope, complexity, and RefactorGuard.

Required functions:

- calculate cyclomatic complexity, cognitive complexity, coupling, size, and churn where supported;
- rank file, class, and function hotspots;
- visualize hotspots using a treemap and annotated source view;
- identify public behavior, callers, TODO/FIXME risk, and missing guardrail tests;
- generate a refactor plan with small steps, verification commands, and rollback points;
- preserve public behavior and stop at planning until change approval is provided outside this product flow.

Primary buttons:

- Scan complexity
- Show hotspots
- Create refactor plan
- Propose guardrail tests
- Export refactor plan

### 5. Dead code and dependency health

Merged concepts: DeadCode, deadfinder, MigratePath, and DepAudit.

Required functions:

- trace supported import and export graphs;
- find unused exports, unreachable modules, and declared-but-unused dependencies;
- rank cleanup candidates by size, confidence, and dependency impact;
- read package manifests, lockfiles, audit results, and locally available metadata;
- classify known vulnerabilities with source, severity, affected version, and remediation;
- parse changelogs when explicitly fetched or supplied;
- identify likely breaking changes and produce a sequenced upgrade plan;
- never remove or upgrade dependencies automatically.

Primary buttons:

- Scan dead code
- Audit dependency usage
- Check vulnerabilities
- Plan dependency upgrade
- Export remediation report

### 6. Security and secret review

Merged concepts: SafeSecLab and SecretScan.

Required functions:

- scan selected diffs or repository scope for credential-shaped values and supported security findings;
- mask sensitive values in logs, reports, screenshots, and model inputs;
- show exact evidence while avoiding secret disclosure;
- require a harmless focused test or proof before marking a high-impact finding verified;
- describe trigger, exploit chain, exploitability, impact, confidence, minimal fix, and regression test;
- label unsupported or unproven findings as unverified;
- optionally generate pre-commit configuration after preview and explicit approval;
- never use destructive payloads, real credentials, or external targets.

Primary buttons:

- Scan secrets
- Review security
- Validate finding
- Generate remediation plan
- Prepare pre-commit check
- Export security report

### 7. Type safety and documentation

Merged concepts: TypeGuard and CommentCraft.

Required functions:

- inspect supported TypeScript configuration and source files;
- find `any`, unsafe casts, implicit returns, strictness gaps, and other selected type escapes;
- calculate an explainable strictness score and prioritized migration list;
- identify missing JSDoc or TSDoc on selected public functions and classes;
- generate proposed annotations and documentation as editable diffs;
- never apply generated changes without a separate explicit approval flow.

Primary buttons:

- Scan type safety
- Find missing documentation
- Generate type proposals
- Generate documentation proposals
- Export migration plan

### 8. Runtime failure intelligence

Based on ErrorAtlas.

Required functions:

- import bounded JSON, NDJSON, text logs, and supported test/runtime output;
- normalize stack traces while preserving original evidence;
- cluster likely duplicate failures;
- display frequency, recency, affected paths, and timelines;
- generate evidence-linked root-cause hypotheses;
- link failures to changed files, tests, commits, PRs, and remediation tasks when evidence exists;
- never present a hypothesis as a verified cause.

Primary buttons:

- Import logs
- Cluster errors
- Explain selected cluster
- Link failure to changes
- Export incident report

### 9. Verification and release readiness

Merged concepts: Verification Receipt and Release Readiness Radar.

Required functions:

- discover repository-owned or explicitly configured checks;
- show exact executable and argument vector before execution;
- require explicit selection of approved checks;
- record start time, duration, exit code, status, output digest, and redacted diagnostic excerpt;
- bind receipts to revision, branch, and deterministic worktree state;
- detect stale revision, stale worktree, missing evidence, malformed evidence, and unsupported checks;
- evaluate a repository-local release policy and return `ready`, `blocked`, or `unknown` with evidence;
- never perform a release action.

Primary buttons:

- Discover checks
- Run approved checks
- Inspect verification receipt
- Check receipt freshness
- Evaluate release readiness
- Export readiness report

## Shared dashboard requirements

### Application shell

- Persistent 248px left rail with Overview, five review lanes containing the nine packs, History, Reports, Settings, and Help.
- 64px workspace bar showing path, branch, revision, dirty state, language/tool detection, refresh, theme, and active-job count.
- Main evidence stage with approximately 32px desktop gutters and an on-demand 360px global Job Dock for active jobs and recent failures.
- Spacious desktop-first composition with deliberate reflow at 1440px, 1200px, 768px, and 320px; dense evidence belongs in progressive-detail regions, not everywhere at once.
- Light theme by default and a deliberate dark semantic remap; no decorative marketing content.

### Job execution UI

Every action uses the same job presentation contract:

- action title and scope;
- repository snapshot;
- command or operation preview;
- confirmation when required;
- queued/running progress;
- live stdout and stderr with pause, follow, copy, search, wrap, and download controls;
- elapsed time and cancellation;
- exit code and machine-readable error code;
- findings summary by severity;
- detailed findings linked to evidence;
- visualizations where relevant;
- generated artifact list with size, type, checksum, and download action;
- retry when safe;
- history and stale-evidence indicator.

### Status model

- `queued`
- `running`
- `succeeded`
- `failed`
- `cancelled`
- `blocked`
- `unknown`
- `stale`

Status must use icon, text, and color. Color alone is insufficient.

### History and reporting

- Filter history by repository, branch, action, pack, status, date, and revision.
- Preserve command preview, validated inputs, timing, exit code, output digest, findings, decisions, and artifacts.
- Mark prior results stale after relevant repository changes.
- Export one job or a selected review session as JSON, Markdown, or HTML.
- Keep raw logs bounded and configurable; preserve digests when output is truncated.

## Design and experience agreement

### Product experience model

Review Studio is an **Evidence Studio**, not a generic admin dashboard and not a terminal wrapped in cards. Its visible mental model is:

```text
workspace → review lane → pack → action → job → evidence → decision, draft, or artifact
```

The Overview is the **Review Runway**: five editorial, full-width lane bands organize all nine packs and their current evidence. Do not present nine identical cards.

| Review lane | Pack contents | Categorical surface |
|---|---|---|
| Change Intelligence | PR Review; Complexity & Refactoring | Purple `#7a3dff` |
| Quality Evidence | Tests & Coverage; Lint & Gates | Blue `#3b89ff` |
| Maintainability | Dead Code & Dependencies; Types & Docs | Pink `#ed52cb` |
| Protection & Operations | Security; Runtime Failures | Orange `#ff6b00` |
| Readiness | Verification & Release | Green `#00d722` |

Lane colors communicate category only. Operational status uses separate semantic colors and always includes text and an icon. Red is reserved for destructive or error meaning; green success must not be confused with the green Readiness lane.

Each pack follows one composition grammar:

```text
lane band → pack orientation → action ledger → evidence stage → history strip
```

Actions are rows or a structured ledger, not a repeated card grid. Every representative result exposes an **Evidence Ribbon** linking source → observation → finding → confidence → decision, draft, or artifact.

### Visual system

The supplied Webflow-inspired reference is design input, not a product to clone. Record observed source facts separately from Review Studio adaptations. Do not copy Webflow logos, proprietary art, or proprietary fonts, and do not imply affiliation.

- Canvas: white `#ffffff`; primary ink/actions: `#080808`; strong ink: `#222222`; body: `#363636`; muted text: `#5a5a5a` and `#898989`; hairline: `#d8d8d8`.
- Categorical accents: purple `#7a3dff`, pink `#ed52cb`, blue `#3b89ff`, orange `#ff6b00`, green `#00d722`. Supporting semantic colors may include info `#146ef5`, warning `#ffae13`, and error `#ee1d36`.
- Primary buttons are near-black with white text. Categorical colors belong mainly to lane bands and data surfaces, not competing primary buttons.
- Use Inter or a metrically compatible bundled/open sans-serif for interface text and Inconsolata or a compatible bundled/open monospace for code/output. Maximum routine font weight is 600; do not fetch fonts at runtime.
- Spacing scale: 2, 4, 8, 12, 16, 20, 24, and 32px. Default radii: 0, 2, 4, and 8px; pills only for compact statuses or filters.
- Use hairlines and spacing for most hierarchy. Reserve layered shadow for overlays and genuinely featured surfaces.
- The job console is a purposeful near-black inset within the evidence product; the full application must not become a default cyber-neon dark interface.

### Interaction and responsive rules

- PR Workspace uses synchronized source, visualization, and evidence regions: 240–300px file pane, flexible center pane with a 560px desktop minimum, and 320–420px inspector. Panes are resizable, collapsible, keyboard operable, and restorable.
- At 1200–1439px the inspector becomes a drawer; at 768–1199px the left rail becomes collapsible and PR regions become tabs; at 320–767px navigation becomes a drawer, jobs become a full-screen sheet, actions stack, and data views gain accessible table/list fallbacks.
- Running Job Detail prioritizes current phase, progress, cancellation, and live output. Completed Job Detail prioritizes evidence and folds raw output into an **Execution transcript**.
- Loading, empty, unavailable, blocked, stale, disconnected, failed, partial-success, truncated-output, and long-content states are designed—not left to framework defaults.
- All workflows meet WCAG 2.2 AA: keyboard navigation, visible focus, logical reading order, non-color meaning, reduced motion, accessible dialogs, chart descriptions/table alternatives, and appropriate async announcements.
- Avoid generic bento grids, gradients, glass effects, colored-left-border card repetition, giant marketing headings, icon spam, invented metrics, rainbow charts, hover-only controls, and all-terminal typography.

### Design governance

The implementation must maintain:

- `docs/design-system/MASTER.md` as the accepted design and interaction source of truth;
- `docs/design-system/SOURCE-NOTES.md` for observed source rules versus adaptations;
- one machine-readable primitive → semantic → component token pipeline;
- `DESIGN-DECISIONS.md` for the three initial composition studies and later material decisions;
- page-specific exceptions only when documented against the master system;
- visual-regression evidence for Overview, a pack, PR Workspace, and running/completed Job Detail across representative widths and both themes.

## GitHub integration agreement

GitHub read and write actions are separate.

Read actions may load PR metadata, commits, files, checks, and diff content after authentication. Write actions require a preview and explicit confirmation every time.

Required review composer behavior:

- select a file, side, line, or diff hunk;
- draft manually or generate a suggestion from an existing finding;
- edit before submission;
- preview rendered Markdown;
- batch selected drafts into one pending review;
- choose `COMMENT`, `REQUEST_CHANGES`, or `APPROVE`;
- show comment count, target repository, PR number, and review event before submission;
- store remote URLs and response identifiers in the local audit trail;
- handle outdated diff positions, permission denial, rate limiting, and partial submission without duplicate comments.

GitHub credentials must be obtained from a user-controlled source such as GitHub CLI authentication, device flow, environment reference, or OS keychain. Tokens must not be stored in SQLite or logs.

## Architecture agreement

Recommended baseline:

- Python CLI package exposing `review-studio`;
- FastAPI local server;
- React and TypeScript frontend;
- Server-Sent Events for one-way job progress and output;
- SQLite for local durable state;
- local artifact storage through a replaceable storage adapter;
- an action registry containing only predefined handlers;
- subprocess execution with fixed argument arrays and `shell=False`;
- optional adapters for GitHub and AI providers;
- no Redis, Celery, remote database, or hosted service for the initial product.

The frontend is divided into application shell, review-pack features, shared evidence components, PR review workspace, design-system foundations, and typed data-access/event layers. URL state owns shareable navigation; server state owns persisted jobs/evidence; SSE owns transient execution updates; local state owns drafts and pane preferences. Feature components consume semantic or component tokens and must not introduce raw palette values.

The local server binds to `127.0.0.1`, uses an ephemeral or user-selected available port, and opens a session-specific URL. Same-origin requests, CSRF protection, strict origin checks, and a per-launch secret reduce exposure to other local processes or hostile browser pages.

## Core data concepts

- **Workspace:** canonical folder, repository root, repository identity, branch, revision, worktree digest, and detection metadata.
- **Module:** one of the nine product packs.
- **Action definition:** stable action ID, display metadata, input schema, capability checks, handler reference, command policy, write classification, timeout, and artifact rules.
- **Job:** one action execution bound to validated inputs and a workspace snapshot.
- **Job event:** ordered progress, output, warning, error, finding, status, or artifact event.
- **Finding:** severity, category, title, explanation, evidence location, confidence, verification status, impact, recommendation, and provenance.
- **Artifact:** generated file metadata, checksum, retention state, and download location.
- **Review session:** selected repository change, findings, summary, decisions, and comment drafts.
- **Comment draft:** target file/line/hunk, body, provenance, verification state, local status, and remote identifier after submission.
- **Verification receipt:** selected checks and results bound to repository state.
- **Release evaluation:** policy digest, gate results, evidence gaps, and overall status.
- **Setting:** local preference, tool path override, retention, theme, provider choice, or privacy control.

## Security and trust boundaries

- Local-first does not mean automatically safe. Treat repository files, logs, diffs, imported reports, and rendered Markdown as untrusted input.
- Prevent path traversal and symlink escape from the selected workspace and artifact roots.
- Sanitize rendered Markdown, ANSI output, filenames, URLs, and imported JSON.
- Redact credential-shaped values before persistence, UI rendering, export, or model submission.
- Enforce output, file-size, concurrency, timeout, and retention limits.
- Restrict child-process environment and working directory.
- Cancel process groups safely and record incomplete output.
- Separate verified findings, inference, and unknown data.
- Keep AI optional and advisory. Deterministic analysis remains usable without a model.
- Never claim security, release, or correctness guarantees.

## Delivery split

### Builder-agent phase

Extract the supplied source rules, compare three composition studies, record the selected design, then build the complete dashboard, five-lane navigation, Evidence Studio visual system, shared evidence components, job experience, local server shell, persistence schema, API/event contracts, action registry interface, fixture/demo mode, and one harmless real vertical slice proving that live job execution works. Production analyzers and GitHub write handlers remain intentionally unimplemented but must have complete UI and typed integration contracts.

### Codex integration phase

After UI acceptance, inspect the generated code and design-system records, then implement production Python helpers, capability detection, safe CLI adapters, parsers, structured findings, artifacts, GitHub integration, action registration, tests, and documentation. Preserve accepted tokens, shell composition, shared evidence patterns, responsive behavior, and interaction contracts; adapt backend results to the UI rather than redesigning it.

## Explicit non-goals for initial release

- Remote hosted multi-user service.
- Arbitrary terminal command console.
- Automatic package or tool installation.
- Automatic code modification, dependency removal, dependency upgrade, commit, push, merge, tag, publish, deployment, or release.
- Automatic GitHub approval, comment submission, or merge.
- Production CI replacement.
- Cryptographic attestation.
- Unlimited repository size, output, runtime, or history.
- Mandatory paid AI or cloud service.
- Claims that a successful result proves code correctness, security, or production readiness.

## Acceptance criteria

- `review-studio` launches from any accessible folder and identifies Git context when present.
- Dashboard exposes all nine packs without duplicate concepts through the five-lane Review Runway, not nine interchangeable cards.
- The accepted Evidence Studio visual system, design-token pipeline, source notes, and design decisions are documented and implemented consistently.
- Light is the default theme; dark is a deliberate semantic remap. Lane colors remain distinct from status semantics.
- Every button has a defined action ID, input schema, availability state, and result contract.
- Every long-running action displays live status, output, progress, cancellation, result, exit code, and artifacts.
- PR workspace includes synchronized source, visualizations, evidence inspection, summary generation, comment drafting, and confirmed GitHub review submission contracts.
- The Evidence Ribbon traces representative results from source through finding to decision, draft, or artifact.
- No arbitrary command input reaches a shell.
- Results bind to repository state and become stale when evidence no longer matches.
- Demo data is clearly labeled; no synthetic result appears as real analysis.
- UI remains usable without GitHub or AI credentials.
- Primary workflows are verified at 320px, 768px, 1200px, and 1440px in both themes, with keyboard access and accessible alternatives for visualizations.
- Visual-regression evidence covers Overview, a pack, PR Workspace, and running/completed Job Detail.
- Another developer can install, run, test, and understand the project using repository documentation alone.

## Reversible defaults and open choices

These are implementation defaults, not unresolved blockers:

- Working name: Review Studio.
- Command: `review-studio`.
- Primary technical language: English.
- Optional generated summary language: Arabic with RTL support.
- Local database: SQLite.
- Live transport: Server-Sent Events.
- Frontend: React and TypeScript.
- Backend and CLI: Python and FastAPI.
- Visual direction: Review Studio Evidence Studio.
- Overview composition: five-lane Review Runway.
- Default theme: light, with dark mode available as a deliberate semantic remap.
- Interface typography: Inter or compatible bundled/open sans-serif; Inconsolata or compatible bundled/open monospace for code and output.
- Default history retention: 30 days or 500 jobs per workspace, configurable.
- Default concurrent jobs: two, configurable within a safe bound.
- Default network posture: denied except explicit GitHub or AI actions.

Changing these defaults must not weaken action allowlisting, repository isolation, evidence provenance, or confirmation requirements.
