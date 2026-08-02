---
id: "review-studio-codex-integration-001"
source_collection: "apexyard-portfolio-idea-groups"
source_id: "review-studio-consolidated-code-review-suite"
title: "Review Studio Production Action and Dashboard Integration"
brand: "Review Studio"
category: "developer-tooling"
platform: "local CLI with FastAPI backend and responsive web dashboard"
difficulty: "expert"
capabilities: "python, cli, fastapi, sse, sqlite, git, github, repository-analysis, reports, security, testing"
regulated_domain: "none"
---

# Complete `Review Studio` — Production Handlers and Dashboard Integration

You are Codex acting as the senior Python engineer, repository-tooling engineer, integration engineer, security engineer, test engineer, and technical writer for an existing Review Studio codebase.

The dashboard and its UI contracts have already been built. Your job is to inspect that implementation, replace capability-gated placeholders with truthful production logic, connect every supported dashboard button to its allowlisted Python handler, stream execution state into the existing UI, and verify the complete local workflow.

Work directly in the supplied repository. Produce a tested, maintainable implementation—not a plan, mockup, speculative architecture document, or disconnected snippets. Read this complete prompt before editing. Make reasonable, reversible decisions when details are unspecified. Ask only when a missing credential or genuinely irreversible choice blocks required work; otherwise proceed and clearly record assumptions.

Do not redesign the accepted dashboard. Preserve its navigation, visual language, accessibility behavior, and public contracts unless a small change is required for correct integration. When a contract must change, update backend models, frontend types, fixtures, tests, and documentation together, and explain why.

---

## 1. Product and phase objective

Review Studio is a local-first repository review control center. From any folder or Git repository, the user runs `review-studio`; the CLI resolves the workspace, starts a loopback-only FastAPI service, opens the dashboard, and exposes nine consolidated review packs.

The execution path is:

```text
Dashboard button
  -> stable action ID
  -> validated options
  -> allowlisted Python handler
  -> internal analysis or fixed CLI argument array
  -> ordered job events
  -> normalized result envelope
  -> pack-specific dashboard presentation
  -> optional downloadable report
```

This phase succeeds when every required button has a real integration outcome:

- it executes a production handler;
- it reports a precise unavailable prerequisite;
- it requests an explicit confirmation that is genuinely required; or
- it remains a clearly labeled deterministic demo fixture when no truthful production implementation is possible in the current environment.

No control may silently do nothing. Never turn missing integration into fabricated success.

---

## 2. Start by inspecting the existing implementation

Before changing code:

1. Read all applicable `AGENTS.md` files from repository root to the files you will edit.
2. Inspect `git status --short`; preserve unrelated user changes and do not reset, discard, stage, commit, or push them.
3. Read the root README, package manifests, lockfiles, backend and frontend entry points, test configuration, migrations, and local run instructions.
4. Read `CODEX-INTEGRATION-HANDOFF.md`, `docs/design-system/MASTER.md`, `docs/design-system/SOURCE-NOTES.md`, `DESIGN-DECISIONS.md`, machine-readable design tokens, and visual-regression configuration if the builder produced them.
5. Locate the action registry, Pydantic/API models, job engine, SSE implementation, database schema, artifact store, frontend API client, action buttons, result renderers, fixtures, and capability diagnostics.
6. Run the smallest existing checks that establish a clean baseline. Record pre-existing failures separately.
7. Build a concise action-contract matrix showing action ID, UI trigger, current handler, input model, output renderer, prerequisites, side-effect class, and implementation status.

Then print a short **Integration preflight** containing:

- detected stack and versions;
- relevant repository instructions;
- current contract locations;
- accepted design direction, token source, shell/route composition, shared evidence patterns, and existing visual baselines;
- existing working vertical slices;
- baseline test results;
- assumptions and risks;
- implementation order.

If no genuine blocker exists, state `No blockers — starting integration` and continue immediately. Do not stop after preflight.

Treat existing typed UI/API contracts as the starting source of truth. The stable action IDs in this prompt are mandatory. If the builder used aliases, add a compatibility mapping rather than breaking persisted jobs or buttons.

---

## 3. Non-negotiable execution and trust boundaries

Apply these constraints throughout the implementation:

- Bind the web service only to loopback interfaces by default.
- Accept action IDs and typed options only. Never accept executable command text from the browser.
- Use an explicit allowlisted action registry. Unknown action IDs fail closed.
- Run subprocesses with direct argument arrays and `shell=False`; never construct shell command strings.
- Resolve executables from a trusted capability detector and keep the executable path in provenance.
- Canonicalize the workspace and every input/output path. Reject traversal, symlink escape, and access beyond allowed roots.
- Use a minimal sanitized environment. Never expose tokens or broad environment dumps.
- Apply timeout, cancellation, process-group cleanup, output limits, ANSI handling, and redaction to every subprocess.
- Do not install missing repository tools automatically or mutate global environments.
- Do not edit source code, tests, manifests, lockfiles, Git configuration, hooks, branches, commits, tags, remotes, or deployment state as the result of a dashboard analysis action.
- Generated fixes, tests, comments, documentation, hook snippets, and upgrade changes are previews or downloadable artifacts only.
- Repository-owned test, lint, build, and verification commands may create their normal temporary caches. Preview them and classify this clearly.
- Never use real credentials in tests, fixtures, logs, reports, screenshots, or SQLite.
- Never send private source, diffs, logs, or findings to a remote AI service by default.
- Never auto-submit a GitHub review, auto-approve, merge, push, or modify a pull request.
- Every external write requires an exact preview, an explicit per-operation confirmation, current revision validation, and local audit evidence.

Read-only local analysis is the default. Network access, AI processing, and GitHub writes are separate capability classes and must be visible in the UI.

---

## 4. Preserve and complete the shared contracts

Use the existing implementation when it already satisfies these contracts. Repair or complete it when it does not.

### Action definition

Every action definition must include:

- stable action ID and schema version;
- pack ID, name, purpose, and risk description;
- typed input model with bounded values;
- prerequisite and capability checks;
- side-effect class: `read_only`, `local_process`, `network_read`, or `external_write`;
- handler reference;
- timeout and concurrency key;
- cancellation support;
- output and artifact kinds;
- repository-state requirements;
- availability reason and remediation guidance;
- demo-handler reference, when supported.

The registry—not frontend-supplied text—selects executable behavior.

### Job lifecycle

Support these durable states:

```text
queued
running
succeeded
failed
cancelled
blocked
unknown
stale
```

Persist a job before starting work. Preserve monotonic event ordering. A retry creates a linked new job rather than rewriting history. On server restart, recover interrupted jobs as `failed` or `unknown` with an explanation. Bind every result to the Git revision and relevant worktree fingerprint captured at start; mark it stale when that evidence no longer matches.

### SSE event envelope

Retain or implement this semantic shape:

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

Events must be safe to render, bounded, redacted, replayable after reconnect, and useful without parsing terminal color codes. Preserve raw stdout and stderr as separate streams while also emitting structured findings and progress.

### Final result envelope

Retain or implement this semantic shape:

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

Do not use a successful status to represent missing coverage, missing tools, parser failure, unavailable credentials, or skipped execution. Return a typed blocked, degraded, partial, or failed outcome with actionable detail. If the existing status enum cannot represent `partial`, keep the terminal job status valid and expose completeness explicitly in `summary` and provenance.

### Finding contract

Each finding must have a stable ID, category, rule ID when applicable, title, concise explanation, severity, confidence, verification state, evidence, repository-relative location, impact, recommendation, and source handler. Evidence may include file/line ranges, diff hunk IDs, tool messages, test names, dependency coordinates, stack fingerprints, or revision IDs. Distinguish observed facts from inference.

### Capability states

At minimum expose:

```text
ready
degraded
unavailable
credential_required
network_required
confirmation_required
handler_not_configured
```

Capability detection must never execute a write operation. Show exact missing prerequisites without revealing secret values.

---

## 5. Implement shared Python integration infrastructure first

Prefer small typed modules and adapters over one large command dispatcher. Fit them into the existing project structure rather than forcing new top-level architecture.

Implement or complete:

1. **Workspace resolver** — canonical directory, Git root, branch, HEAD, upstream, default branch, dirty state, changed paths, manifests, languages, repository size, and non-Git behavior.
2. **Repository fingerprint service** — revision plus a bounded digest of relevant status/diff state; never hash ignored build trees unnecessarily.
3. **Capability detector** — installed executable paths and versions, repository scripts, supported report files, configured GitHub access, network policy, and AI provider status.
4. **Action registry** — typed immutable definitions, aliases, validation, handler lookup, and side-effect metadata.
5. **Safe subprocess runner** — fixed argv, sanitized environment, canonical working directory, async streaming, cancellation, timeouts, process-group termination, output caps, redaction, and exit interpretation.
6. **Internal analysis runner** — cancellable Python work with structured progress and the same result contract as subprocess handlers.
7. **Parser registry** — versioned parsers for supported tool outputs with explicit unsupported-version diagnostics.
8. **Redaction service** — secrets, authorization headers, credentials in URLs, sensitive environment assignments, and high-confidence secret patterns; preserve enough context to diagnose failures.
9. **Artifact writer** — contained paths, bounded files, safe names, content types, checksums, provenance, and atomic writes.
10. **Report renderer** — JSON, Markdown, and self-contained HTML generated from normalized results, not from untrusted raw HTML.
11. **Git adapter** — fixed Git operations, revision validation, diff parsing, merge-base selection, blame/log metadata where needed, and no repository mutation.
12. **GitHub read/write adapters** — capability-separated interfaces with fake adapters for tests.
13. **Optional AI adapter** — local-first, explicit opt-in for remote processing, strict context limits, redaction, and deterministic non-AI fallback.
14. **Tool adapters** — repository-script and language-specific discovery, execution, and parsing behind stable interfaces.

Reuse existing dependencies. Add a dependency only when it materially reduces security or parser risk, is maintained, is compatible with lockfiles, and has focused tests. Update lockfiles through the repository's normal package manager.

---

## 6. Stable action identifiers and required behavior

Keep every identifier below. Every ID must be registered, schema-validated, discoverable through the API, mapped to at least one visible UI control, and covered by a contract test.

### Workspace foundation

#### `workspace.inspect`

- Use internal Python plus read-only Git queries.
- Return canonical workspace, Git root, branch, revision, dirty state, manifests, language signals, repository scripts, tool capabilities, and warnings.
- Support non-Git folders without pretending they are repositories.

#### `workspace.git_status`

- Run fixed Git argument arrays such as porcelain-v2 status and bounded diff statistics.
- Parse structured branch and path status while retaining redacted raw output.
- Never stage, restore, clean, checkout, fetch, or modify Git state.

### Pack 1 — PR review, visualization, and GitHub collaboration

#### `pr.analyze_local`

- Accept validated base/head revisions or derive them using this safe order: explicit input, upstream merge base, local default-branch merge base, then a clearly disclosed bounded fallback.
- Parse changed files, renames, binary files, additions/deletions, hunks, commits, and relevant repository metadata.
- Produce a risk score with transparent factors: change size, file type, ownership hints, dependencies, tests, coverage, migrations, configuration, generated files, public interfaces, and security-sensitive paths.
- Link every finding to evidence and label heuristic inferences.

#### `pr.analyze_github`

- Resolve owner/repository and PR number from validated inputs or the configured remote.
- Use the GitHub read adapter; do not checkout the PR or mutate remotes.
- Import metadata, base/head SHAs, changed files, patch data where available, commits, checks, and existing review context within documented limits.
- Report inaccessible, truncated, forked, outdated, and rate-limited states precisely.

#### `pr.build_visuals`

- Build normalized diff data, change heatmap, security map, and commit timeline from the active review session.
- Emit linked visualization IDs and source references so UI selections focus the correct file, hunk, or finding.

#### `pr.build_dependency_graph`

- Use supported language adapters and manifest/import data to construct a bounded graph around changed files and symbols.
- Mark static, inferred, unresolved, external, and test edges distinctly.
- Cap node/edge counts and explain truncation.

#### `pr.build_related_code_graph`

- Connect changed symbols to callers, imports, implementations, tests, configuration, and nearby runtime failures when evidence exists.
- Never invent symbol resolution. Represent unknown relationships explicitly.

#### `pr.analyze_coverage_impact`

- Discover existing coverage artifacts such as LCOV and common XML/JSON formats.
- Map changed executable lines to covered, uncovered, partial, excluded, and unknown states.
- Do not claim no coverage when no compatible fresh report exists; return `unknown` with remediation guidance.

#### `pr.analyze_complexity_impact`

- Compare complexity for changed functions/files where a supported parser is available.
- Return before/after or current-only values with method and threshold provenance.
- Build treemap-ready nodes and hotspot findings.

#### `pr.generate_summary`

- Generate an editable Markdown PR summary containing purpose, major changes, risk areas, tests/evidence, migration or rollout notes, reviewer focus, and known unknowns.
- Use deterministic evidence-based generation by default. Optional AI enhancement must preserve citations to local evidence and show provider/provenance.
- Support English and, when requested and configured, Arabic output without changing technical identifiers.

#### `pr.create_comment_draft`

- Convert selected findings into editable GitHub-ready comment drafts with concise evidence, impact, and actionable recommendation.
- Target a valid file, side, line/range, or general-review body. Mark comments that cannot be anchored inline.
- Draft only; never submit as a side effect.

#### `pr.submit_github_review`

- Implement the real external-write adapter for selected drafts only.
- Require configured credentials, exact owner/repository/PR, immutable head SHA, a fresh submission preview, selected comments, review body, allowed event, and explicit confirmation.
- Support explicitly selected `COMMENT`, `REQUEST_CHANGES`, and `APPROVE`. Never infer a review event from findings, never preselect `APPROVE`, and never silently convert one event into another.
- Revalidate head SHA and comment anchors immediately before submission.
- Use an idempotency record or operation fingerprint to prevent accidental duplicates.
- Record per-comment success/failure, GitHub identifiers, response timestamps, and sanitized diagnostics.
- Handle outdated lines, partial failures, rate limits, permission errors, and retries without reposting successful comments.
- Never submit in demo mode or tests against live GitHub.

#### `pr.export_report`

- Export normalized PR evidence, visuals, summary, checklist, findings, and review-draft status as JSON, Markdown, and self-contained HTML.
- Clearly distinguish local findings, imported GitHub facts, AI-assisted text, and submitted external state.

### Pack 2 — Test impact, coverage, generation, and failure repair

#### `test.select_affected`

- Map changed files/symbols to tests using imports, manifests, naming conventions, prior job evidence, and supported tool output.
- Return the smallest defensible selection, confidence, omissions, and rationale.

#### `test.analyze_coverage`

- Parse supported fresh coverage reports, summarize line/branch/function coverage, and highlight changed-code gaps.
- Preserve `unknown` for unsupported or stale evidence.

#### `test.generate_focused`

- Generate test proposals for normal, invalid, boundary, and failure cases as preview/download artifacts.
- Include target framework, assumptions, source evidence, and intended assertions.
- Do not write proposals into the repository automatically.

#### `test.diagnose_failure`

- Parse selected job output or imported test logs, group failures, identify the earliest useful cause, and produce ranked hypotheses with supporting and contradicting evidence.
- Proposed fixes remain patches or instructions in artifacts only.

#### `test.run_selected`

- Run only a validated selection through discovered repository-owned test scripts or known tool adapters.
- Show the exact fixed argv, working directory, timeout, and expected cache behavior before execution.
- Normalize test counts, failures, durations, and report artifacts while preserving stdout/stderr.

#### `test.export_report`

- Export affected-test rationale, coverage gaps, generated proposals, execution results, hypotheses, and revision-bound evidence.

### Pack 3 — Lint quality and change gate

#### `lint.run`

- Discover configured linters and repository scripts without installing anything.
- Prefer structured output formats. Run bounded fixed argv and normalize violations by tool, rule, severity, path, and location.

#### `lint.compare`

- Compare current normalized findings with a selected prior run or base artifact.
- Classify new, unchanged, moved, and fixed findings using stable fingerprints.

#### `lint.history`

- Return SQLite-backed trends, rule/file heatmaps, and run provenance. Do not execute a linter.

#### `lint.evaluate_gate`

- Evaluate a visible local policy such as no new errors or bounded warning increase.
- Return `pass`, `fail`, or `unknown` with exact evidence. Do not alter CI configuration.

#### `lint.export_report`

- Export current findings, baseline comparison, trend data, and gate outcome in human- and machine-readable forms.

### Pack 4 — Complexity and safe refactoring

#### `complexity.scan`

- Analyze supported source files for cyclomatic/cognitive complexity, size, nesting, coupling proxies, and churn where evidence exists.
- Emit per-symbol source locations, transparent algorithms, and treemap data.

#### `complexity.create_refactor_plan`

- Produce a sequenced, behavior-preserving plan with callers, invariants, guardrails, small commits, verification commands, and rollback points.
- Do not modify code or Git history.

#### `complexity.propose_guardrail_tests`

- Generate focused test proposals around public behavior and risky branches as artifacts only.

#### `complexity.export_report`

- Export hotspots, metrics, source links, plan, test proposals, limits, and unknowns.

### Pack 5 — Dead code and dependency health

#### `deadcode.scan`

- Combine configured analyzers with conservative internal import/export and reference checks.
- Separate definite unused code, likely unused code, dynamic-resolution uncertainty, generated code, and public API risk.
- Never delete code.

#### `dependency.audit_usage`

- Compare declared dependencies with supported source imports and tooling/config usage.
- Separate runtime, development, optional, transitive, dynamically loaded, missing, and apparently unused dependencies.

#### `dependency.audit_vulnerabilities`

- Use an already available lockfile-aware audit tool or configured advisory adapter.
- Clearly show database freshness, network use, package coordinates, severity, affected range, fixed range, exploit context, and uncertainty.
- Missing or stale advisory data is `unknown`, not safe.

#### `dependency.plan_upgrade`

- Read installed/local changelog evidence or configured official metadata and produce a staged upgrade plan, compatibility checks, verification commands, and rollback notes.
- Generate proposed manifest diffs only as downloadable artifacts.

#### `dependency.export_report`

- Export usage, vulnerability, freshness, upgrade, and remediation-priority evidence.

### Pack 6 — Security review and secret protection

#### `security.scan_secrets`

- Scan bounded repository content and selected diff scope with high-confidence detectors and entropy heuristics.
- Mask values at detection time; retain only safe fingerprints and minimal context.
- Respect ignores, binary limits, generated-file policy, and explicit scan scope.

#### `security.review`

- Run configured safe static analyzers plus conservative internal rules for changed code.
- Explain attack surface, prerequisite, impact, exploitability, confidence, minimal remediation, and regression-test idea.
- Never generate or execute destructive payloads or contact external targets.

#### `security.validate_finding`

- Validate with harmless static evidence, isolated local tests, or an explicit `unverified` outcome.
- Never use real credentials, production services, data-destructive operations, or weaponized proof of concept.

#### `security.create_remediation_plan`

- Produce prioritized minimal fixes, verification steps, ownership hints, and residual risk as an artifact.

#### `security.prepare_precommit`

- Generate a previewable pre-commit integration snippet and install instructions.
- Do not install hooks or edit configuration from the action.

#### `security.export_report`

- Export redacted findings and remediation evidence. Add a visible warning that reports may still contain sensitive repository context.

### Pack 7 — Type safety and code documentation

#### `type.scan`

- Detect supported type systems and configuration, then identify unsafe escapes, missing annotations, implicit behavior, unchecked casts, and weak strictness settings.
- Report language-specific evidence and a transparent score; do not compare unrelated ecosystems as if identical.

#### `docs.scan_missing`

- Identify missing or stale API documentation for public or high-risk symbols using repository conventions.
- Avoid noisy suggestions for trivial private code.

#### `type.generate_proposals`

- Generate prioritized annotation/configuration proposals and diff previews as artifacts only.

#### `docs.generate_proposals`

- Generate concise JSDoc, TSDoc, docstring, or ecosystem-appropriate documentation proposals grounded in actual behavior.
- Mark unresolved semantics instead of inventing them.

#### `type.export_plan`

- Export scores, findings, staged proposals, compatibility risks, and verification commands.

### Pack 8 — Runtime failure intelligence

#### `runtime.import_logs`

- Accept only supported bounded JSON, NDJSON, text, or log inputs through the existing safe file pipeline.
- Normalize timestamps, severity, exception type, message fingerprint, stack frames, service/context fields, and source provenance.
- Redact secrets and personal or credential-like data before persistence.

#### `runtime.cluster_errors`

- Cluster deterministically using normalized exception, message, and stack signatures.
- Preserve sample diversity and explain why records were grouped.

#### `runtime.explain_cluster`

- Produce ranked root-cause hypotheses with frequency, first/last seen, representative traces, affected paths, and evidence gaps.
- Optional AI may improve prose but must not replace deterministic fingerprints or evidence.

#### `runtime.link_changes`

- Link stack frames and paths to local source, recent commits, changed files, PR findings, and tests when matching evidence exists.
- Label correlation separately from causation.

#### `runtime.export_report`

- Export redacted clusters, timelines, hypotheses, links, and provenance without embedding raw secrets.

### Pack 9 — Verification and release readiness

#### `verification.discover_checks`

- Discover repository-approved checks from manifests, documented scripts, CI configuration, and Review Studio policy.
- Convert them into bounded server-side definitions. Never accept free-form executable text from the dashboard.
- Show source, command preview, side-effect class, expected duration when known, and missing prerequisites.

#### `verification.run_checks`

- Require explicit selection and preview confirmation.
- Run only discovered/allowlisted check definitions using the safe runner.
- Capture command identity, argv digest, revision/worktree fingerprint, start/end, duration, exit code, redacted diagnostics, result artifacts, and cancellation state.

#### `verification.inspect_receipt`

- Render a tamper-evident local receipt containing command/result digests and evidence provenance. Do not claim cryptographic identity unless an actual signing mechanism exists.

#### `verification.check_freshness`

- Compare receipt revision, worktree fingerprint, policy version, inputs, and relevant artifact timestamps with current state.
- Explain every stale or unknown reason.

#### `release.evaluate_readiness`

- Evaluate visible local policy against fresh verification, unresolved findings, coverage/security/dependency gates, and required evidence.
- Return exactly `ready`, `blocked`, or `unknown` with a reason tree.
- Never tag, publish, deploy, merge, or push.

#### `release.export_report`

- Export readiness decision, policy snapshot, receipts, blockers, unknowns, and revision-bound provenance.

---

## 7. Repository and tool adaptation

Review Studio must work across repositories without assuming one language. Implement adapter interfaces and capability-driven behavior.

Prioritize ecosystems detected in the existing fixtures and test repositories, then provide clean extension points for others. Typical evidence may include:

- Python: `pyproject.toml`, `requirements*.txt`, `poetry.lock`, `uv.lock`, pytest, coverage.py, Ruff, mypy, Pyright, Bandit, pip-audit, Radon;
- JavaScript/TypeScript: `package.json`, lockfiles, npm/pnpm/yarn scripts, Vitest/Jest, ESLint, Stylelint, TypeScript, LCOV, audit tools;
- Go: `go.mod`, `go test`, coverage profiles, vet, staticcheck when already installed;
- Rust: `Cargo.toml`, Cargo metadata/test/clippy/audit when already installed;
- Java/Kotlin: Maven or Gradle wrappers, JUnit, JaCoCo, Checkstyle, SpotBugs, dependency audit tools when configured.

This list is guidance, not permission to execute arbitrary commands. Each adapter owns fixed command templates, option schemas, parsers, capability checks, and side-effect metadata. Prefer repository wrappers and declared scripts where safe. Do not download plugins, toolchains, databases, or package dependencies automatically.

When no compatible tool exists, use a conservative internal analyzer only where it can produce defensible evidence. Otherwise return a useful unavailable/unknown state and tell the user exactly how to configure support.

Do not parse human-oriented output when a stable machine-readable format exists. Version every parser and include parser/tool versions in provenance.

---

## 8. Visualization data integration

The UI already owns presentation. Handlers must provide bounded, typed data—not rendered screenshots and not arbitrary HTML.

Support the existing versions of these visualization kinds:

```text
diff
heatmap
dependency_graph
related_code_graph
coverage_overlay
treemap
security_map
timeline
table
metrics
```

At minimum:

- every visualization has an ID, kind, schema version, title, description, generation time, provenance, truncation state, and source finding IDs;
- file references are repository-relative and normalized;
- line references use one documented indexing convention;
- graph nodes and edges have stable IDs, typed relationships, labels, evidence, and selectable targets;
- heatmap cells carry values, scales, labels, and accessible text;
- coverage overlays distinguish covered, partial, uncovered, excluded, and unknown;
- treemap nodes include hierarchy, metric, risk, and source target;
- timeline events include timestamp/order, revision, actor/source where known, and linked files/findings;
- security-map data never includes detected secret values;
- every chart has table-equivalent data for accessibility and export.

Add schema and interaction contract tests using fixture results. Clicking a visual element must continue to navigate to the corresponding file, symbol, diff hunk, or finding in the existing dashboard.

---

## 9. GitHub integration and review submission

Implement GitHub as two explicit capabilities:

1. **Read adapter** for PR metadata, diffs, commits, checks, and existing review context.
2. **Write adapter** for explicitly confirmed selected comments and review body.

Prefer the integration mechanism already scaffolded by the builder. A configured `gh` executable or a direct GitHub API client is acceptable when wrapped behind the adapter and tested. Never concatenate user input into `gh` arguments or URLs. Validate owner, repository, PR number, revision, path, line, side, and event fields.

Credential rules:

- use a supported OS credential source, `gh` authentication, or environment reference;
- never persist the token value in application settings or SQLite;
- show only provider and safe identity/scope diagnostics;
- redact authentication headers and URLs;
- distinguish absent, invalid, insufficient-scope, and rate-limited credentials.

Submission sequence:

```text
edit/select drafts
  -> request submission preview
  -> backend validates targets and head SHA
  -> backend returns preview ID, exact payload summary, and expiry
  -> user explicitly confirms that preview
  -> backend revalidates repository/PR/head and consumes preview once
  -> adapter submits
  -> backend stores sanitized per-item result and audit event
```

Invalidate the preview if drafts, event, review body, target PR, credentials, or head SHA change. Do not treat a frontend checkbox alone as confirmation. Use short-lived, single-use backend state. Build fake GitHub adapters and HTTP fixtures for all automated tests; tests must never reach live GitHub.

---

## 10. AI-assisted generation policy

Review Studio must remain useful without AI.

- Implement deterministic evidence-based summaries, checklists, comment drafts, test outlines, explanations, and remediation plans first.
- Keep AI behind a typed adapter with `disabled`, local-provider, and explicit remote opt-in states.
- Before a remote call, show what classes of repository data may leave the machine and require configuration consent.
- Send the minimum bounded redacted context. Never send credentials or entire repositories by default.
- Validate AI output into the same structured schemas as deterministic output.
- Label AI-assisted text and provider/model provenance without storing secrets.
- Do not let AI choose executable commands, bypass the registry, submit GitHub writes, or state that a finding is verified without evidence.
- If AI fails, preserve the deterministic result and report enhancement failure separately.

---

## 11. Connect handlers to the existing dashboard

Use the existing frontend API client, query/state system, and design system. Do not create a parallel integration path.

### Accepted design invariants

The accepted builder output is **Review Studio Evidence Studio**. This phase integrates production behavior into it; it does not redesign or flatten it.

- Preserve the five-lane Review Runway that organizes all nine packs. Do not replace it with nine identical cards or an off-the-shelf admin dashboard.
- Preserve the light-first white evidence canvas, near-black primary actions, categorical lane surfaces, hairline structure, restrained elevation, and purposeful near-black execution transcript.
- Preserve lane mapping: Change Intelligence/purple, Quality Evidence/blue, Maintainability/pink, Protection & Operations/orange, and Readiness/green. Lane color indicates category only; operational status keeps separate semantic tokens plus text and icon.
- Consume the established primitive → semantic → component token pipeline. Do not add raw color values in feature code, a second palette, runtime font fetching, or a parallel component library.
- Preserve the shell regions, workspace bar, left rail, Job Dock, pack-page grammar, Evidence Ribbon, Job Detail priority shift, and responsive behavior already accepted.
- Preserve the PR Workspace as synchronized source, visualization, and evidence regions with resizable/collapsible desktop panes and accessible tab/drawer transformations at narrower widths.
- Populate shared components such as the Action Ledger, Finding Ledger, Evidence Inspector, Data Canvas, Artifact Ledger, Provenance Panel, Review Composer, and Execution Transcript. Do not make one-off result layouts when a shared pattern fits.
- Extend typed result renderers or shared evidence components only when a real production result contains a shape the accepted contract cannot express. Record any material extension in `DESIGN-DECISIONS.md` and update component documentation and tests.
- Do not introduce gradients, glass effects, cyber-neon styling, colored-left-border card repetition, decorative bento grids, giant marketing headings, icon spam, invented metrics, rainbow charts, hover-only controls, or all-terminal typography.
- Preserve meaningful whitespace and progressive disclosure. Integration density must not turn every screen into a condensed console.

Backend handlers must adapt their normalized output to the accepted UI contracts. A backend implementation preference is not sufficient reason to change information architecture, visual hierarchy, interaction behavior, or component styling.

For every action button:

1. Fetch or reference its action definition.
2. Render purpose, scope, capability, read/write class, options, prerequisites, and operation preview.
3. Validate options server-side before job creation.
4. Create the job with a client-generated idempotency key.
5. Navigate to or open the existing job view.
6. Stream ordered events with reconnect support.
7. Show queued/running/succeeded/failed/cancelled/blocked/unknown/stale states.
8. Render stdout, stderr, progress, exit code, error, metrics, findings, visuals, provenance, and artifacts using the existing shared evidence components and the appropriate Evidence Ribbon links.
9. Refresh history and pack context when the job completes.
10. Preserve the result after reload.

Frontend code must never decide executable paths or argument arrays. It may submit only the stable action ID and schema-approved options.

Handle these UI cases explicitly:

- no Git repository;
- unsupported repository/language;
- missing executable or report;
- missing/stale coverage;
- missing credentials;
- network disabled or offline;
- confirmation required;
- command nonzero exit;
- parser failure despite command success;
- truncated output or graph;
- partial GitHub submission;
- cancelled or timed-out job;
- server restart/interrupted job;
- stale result after repository change;
- demo result versus live result.

Preserve keyboard access, focus restoration, live-region announcements, reduced-motion behavior, table alternatives, English/Arabic layout safety, viewport transformations, theme behavior, and visual-regression baselines already supplied by the UI.

---

## 12. Error, completeness, and provenance rules

Use stable machine-readable errors with correlation IDs. Include actionable human messages without leaking raw secrets or unsafe paths.

At minimum distinguish:

```text
ACTION_NOT_FOUND
INVALID_ACTION_INPUT
ACTION_UNAVAILABLE
HANDLER_NOT_CONFIGURED
NOT_A_GIT_REPOSITORY
INVALID_REVISION
REPOSITORY_STATE_CHANGED
EXECUTABLE_NOT_FOUND
COMMAND_TIMED_OUT
COMMAND_CANCELLED
COMMAND_FAILED
OUTPUT_LIMIT_REACHED
PARSER_UNSUPPORTED
PARSER_FAILED
REPORT_NOT_FOUND
REPORT_STALE
PATH_OUTSIDE_WORKSPACE
CREDENTIAL_REQUIRED
CREDENTIAL_INVALID
NETWORK_DISABLED
NETWORK_FAILED
RATE_LIMITED
CONFIRMATION_REQUIRED
CONFIRMATION_EXPIRED
CONFIRMATION_MISMATCH
GITHUB_HEAD_CHANGED
GITHUB_TARGET_INVALID
GITHUB_PARTIAL_FAILURE
ARTIFACT_WRITE_FAILED
```

Provenance must identify the action/handler and schema versions, tool/executable and parser versions, fixed argv with sensitive values removed, workspace/revision fingerprints, relevant input artifacts and freshness, network/AI use, demo state, start/end times, truncation, and completeness.

Never make a strong safety, coverage, or readiness claim from incomplete evidence. Prefer `unknown` with a useful next step.

---

## 13. Persistence, retention, and artifacts

Use the builder's SQLite schema and migration system. Add migrations—never destructive ad hoc schema edits—for missing fields.

- Keep normalized metadata and bounded evidence in SQLite.
- Store larger logs/reports in the contained artifact root.
- Write artifacts atomically and record checksum, media type, byte size, schema version, and provenance.
- Enforce configured retention without deleting repository files.
- Make data export/import versioned and validate imported content before persistence.
- Keep secret fingerprints and redacted context only; never detected values.
- Keep submitted GitHub IDs and sanitized status for audit and deduplication.
- Make report content safe against script execution when opened locally.

History queries must stay bounded and indexed. Document tested limits for files, diff size, events, findings, graph nodes/edges, imported logs, and artifact size.

---

## 14. Testing requirements

Add focused automated coverage proportional to risk. Use temporary repositories and fake executables/adapters. Do not rely on the developer's real GitHub account, network, home configuration, or global tools.

### Unit tests

- action registration, aliases, option validation, and unknown-ID rejection;
- canonical path containment and symlink escape rejection;
- fixed argv generation and proof that `shell=True` is never used;
- environment sanitization, redaction, output bounds, timeout, and cancellation;
- Git status/diff parsers, revision selection, rename/binary handling, and worktree fingerprints;
- supported coverage, lint, test, dependency, security, and runtime-log parsers;
- finding fingerprints, severity mapping, confidence, and verification states;
- visualization schemas, stable links, truncation, and accessible table data;
- report rendering and artifact containment;
- freshness and release-policy evaluation;
- GitHub target validation, preview expiry, idempotency, and partial-failure reconciliation.

### Integration tests

- launch Review Studio against temporary Git and non-Git folders;
- run internal and subprocess handlers through the real registry/job engine;
- verify SSE ordering, reconnect/replay, heartbeat, cancellation, and terminal state;
- parse fake repository-tool outputs into normalized results;
- persist/reload jobs, results, visuals, artifacts, and history;
- restart with an interrupted job and recover truthfully;
- execute GitHub read/write flows against a fake adapter or local mock server only;
- generate and download valid JSON, Markdown, and self-contained HTML reports;
- detect a repository change and mark prior evidence stale.

### Frontend and end-to-end tests

- every visible action button resolves to the intended action ID;
- every registered action has a visible entry point or a documented internal-only reason;
- integration changes do not introduce raw palette values, duplicate semantic tokens, or a parallel component path;
- the five-lane Review Runway still exposes all nine packs without regressing to a repetitive card grid;
- option validation and capability messages are displayed;
- running output, progress, exit code, errors, findings, visuals, artifacts, and history render correctly;
- visualization selection focuses matching source evidence;
- representative results preserve Evidence Ribbon links from source through finding to decision, draft, or artifact;
- missing prerequisites never display success;
- demo results remain visibly labeled after navigation, reload, history, and export;
- PR summary generation and comment-draft editing work;
- GitHub submission cannot happen without credentials, fresh preview, exact confirmation, and matching head SHA;
- partial submission results are recoverable without duplicate comments;
- primary workflows are keyboard-operable and pass the project's accessibility checks;
- Overview, one pack, PR Workspace, running Job Detail, and completed Job Detail pass the existing visual-regression suite in light and dark themes at 320px, 768px, 1200px, and 1440px;
- pane resizing/collapse, drawer/tab transformations, Job Dock behavior, long content, and chart/table alternatives remain functional without inaccessible overflow.

### Security regression tests

- command/argument injection attempts;
- unknown action and forged handler identifiers;
- traversal, symlink escape, malicious filenames, oversized imports, and unsafe HTML content;
- token, URL credential, environment, and detected-secret redaction;
- Host/Origin/CSRF/session protections for local mutations;
- replayed or modified confirmation payloads;
- attempts to use demo mode for external writes;
- attempts to run unapproved verification commands.

Run targeted tests while developing. Before completion, run the repository's relevant formatter, lint, typecheck, backend tests, frontend tests, end-to-end tests, and build. If a check cannot run, report the exact command, reason, and resulting uncertainty.

---

## 15. Documentation and handoff

Update documentation alongside code:

1. Root README quick start from installation through `review-studio`, first action, history, and report export.
2. Architecture and trust-boundary overview.
3. Action registry and handler-authoring guide.
4. Supported repositories, languages, tools, parser formats, and tested versions.
5. Capability and fallback behavior, including no-tool and offline states.
6. GitHub read/write configuration, credential handling, preview/confirmation, and troubleshooting.
7. AI privacy and opt-in behavior.
8. Report, artifact, retention, and local-data deletion behavior.
9. Security model and explicit non-goals.
10. Test and verification commands.
11. Known limitations and extension points.
12. Design-system integration status: any added result pattern, semantic token, component state, responsive behavior, or accepted visual-baseline change and its rationale.

If the builder created `CODEX-INTEGRATION-HANDOFF.md`, update its status matrix rather than creating a competing document. Record implemented, degraded, unavailable, and fixture-backed actions with reasons. Keep `docs/design-system/MASTER.md`, `DESIGN-DECISIONS.md`, component/state inventory, and visual-QA evidence synchronized with any justified shared UI extension; do not rewrite source notes to make a later choice appear inherited from the supplied design reference.

---

## 16. Implementation sequence

Use this order unless repository evidence makes a different order safer:

1. Inspect rules, status, stack, handoff, action contracts, design-system source of truth, accepted composition, component inventory, and functional/visual baselines.
2. Lock action IDs, normalized UI result contracts, and accepted design invariants with focused contract tests before broad edits.
3. Complete path policy, redaction, capability detection, safe runner, event/result models, artifact writer, and provenance.
4. Complete `workspace.inspect` and `workspace.git_status` as reference handlers.
5. Implement Git adapter and local PR analysis end to end.
6. Connect PR visuals, summary, drafts, and exports to the existing UI.
7. Implement test, lint, complexity, dependency/dead-code, security, type/docs, runtime, and verification handlers in small vertical slices.
8. Implement GitHub read integration, then the separately gated write/confirmation flow.
9. Complete capability diagnostics, unavailable/unknown states, history, freshness, and report exports.
10. Run security-focused tests and inspect for leaked secrets or command-construction paths.
11. Run the full relevant verification suite and production build.
12. Update documentation and the action-contract status matrix.

Keep diffs scoped. Reuse existing components and abstractions. Do not refactor unrelated code merely because it could be cleaner.

---

## 17. Definition of done

The integration is complete only when all applicable statements are true:

- [ ] `review-studio` launches from an arbitrary accessible folder and preserves existing CLI behavior.
- [ ] Every stable action ID is registered, typed, capability-aware, and contract-tested.
- [ ] Every required dashboard button maps to the correct action and produces a visible outcome.
- [ ] The five-lane Review Runway, all nine pack entry points, shell regions, Job Dock, pack-page grammar, Evidence Ribbon, and PR Workspace composition remain intact.
- [ ] Production results use the accepted shared evidence components and do not create a parallel UI or design system.
- [ ] No integration change introduces raw palette values, duplicate token sources, runtime font fetching, lane/status color confusion, or unrecorded material visual changes.
- [ ] The browser never supplies arbitrary executable text.
- [ ] All subprocesses use fixed argument arrays, canonical working directories, sanitized environments, bounds, cancellation, timeouts, redaction, and `shell=False`.
- [ ] Missing tools, evidence, credentials, or network access produce truthful unavailable/unknown states.
- [ ] Jobs persist before execution and stream ordered, replayable SSE events.
- [ ] Results survive reload and include exit status, metrics, findings, visuals, artifacts, errors, and provenance as applicable.
- [ ] Results become stale when their bound repository evidence changes.
- [ ] All nine packs have usable production integrations or precise, documented capability fallbacks.
- [ ] PR analysis renders navigable diff, heatmap, dependency graph, related-code graph, coverage impact, complexity treemap, security map, and timeline data.
- [ ] PR summary generation is editable and evidence-based.
- [ ] Findings can become editable targeted comment drafts.
- [ ] GitHub comments/reviews require a real configured adapter, immutable target data, a fresh exact preview, and explicit confirmation.
- [ ] GitHub submission handles changed heads, invalid anchors, rate limits, partial failures, and retries without silent duplication.
- [ ] Review Studio never auto-approves, merges, pushes, commits, tags, deploys, installs tools, or applies generated code changes.
- [ ] Security findings and exported reports contain no raw detected secrets or credential values.
- [ ] Visualizations use typed bounded schemas and retain accessible table alternatives.
- [ ] Light/dark and 320px/768px/1200px/1440px visual-regression baselines pass for Overview, a pack, PR Workspace, and running/completed Job Detail, or an explicitly approved and documented baseline update explains each change.
- [ ] Keyboard, focus, pane, drawer/tab, reduced-motion, long-content, and chart/table-alternative behavior remain verified after integration.
- [ ] JSON, Markdown, and self-contained HTML reports download with checksums and provenance.
- [ ] Automated tests cover action wiring, safe execution, parsing, streaming, persistence, visuals, GitHub confirmation, security boundaries, and critical UI journeys.
- [ ] Relevant format, lint, typecheck, test, end-to-end, and build commands pass, or unavoidable gaps are explicitly reported.
- [ ] README, architecture, handler guide, support matrix, security guidance, design-system records, visual-QA evidence, and handoff status match the implementation.
- [ ] No unrelated user changes were overwritten, staged, committed, or pushed.

---

## 18. Final response contract

After implementation and verification, report concisely:

1. What was implemented, grouped by shared infrastructure and the nine packs.
2. Any deliberate contract changes and why they were required.
3. Which actions are fully ready, degraded, unavailable, or fixture-backed in the current environment.
4. GitHub and AI configuration status without revealing secret values.
5. Exact verification commands run and their results.
6. Pre-existing or remaining limitations and their impact.
7. Important files changed, using clickable paths when supported.

Do not claim completion if a required button is dead, a handler fabricates success, external writes bypass confirmation, or relevant checks have not been run.

Start now: inspect the existing Review Studio repository, print the integration preflight, and continue through implementation, testing, documentation, and final verification.
