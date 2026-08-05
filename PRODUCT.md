# Review Studio Product Contract

Review Studio is a local-first repository review control center for developers who need a truthful view of code-change evidence before opening or updating a pull request.

## Core job

Open one local repository, understand its current Git state, run bounded review actions, follow live job evidence, and compose review-ready outputs without allowing the dashboard to mutate source code by default.

## Product truths

- The canonical product and command name is **Review Studio** / `review-studio`.
- The control plane binds to loopback only and stores local state in SQLite.
- Every action reports a real capability state: `ready`, `missing_prereq`, or `unconfigured_live`.
- Demo or unavailable work never masquerades as a successful live analysis.
- `workspace.inspect` and `workspace.git_status` are real local actions.
- `pr.analyze_github` is an opt-in, read-only adapter for PR metadata and a bounded remote patch; it never posts, approves, or changes GitHub state.
- Jobs expose persisted state and ordered server-sent events.
- Repository commands use argument arrays with no shell interpolation.
- Repository policy is optional, bounded TOML at `.review-studio/config.toml`; invalid policy fails closed to built-in defaults.
- Repeated local reviews keep revision-stable finding threads and reopen stale statuses when the worktree changes.
- The PR Review pack opens a dedicated three-pane workspace with revision context, parsed changed-file hunks, evidence-backed lenses, finding triage, provenance, and local-only review authoring.
- Review summaries, checklists, and anchored comment drafts autosave to SQLite with optimistic versions; conflicts are surfaced instead of overwriting local work.
- Review history exposes new, fixed, persistent, and reopened finding IDs. The workspace renders typed internal Python/JavaScript/TypeScript dependency edges and per-line coverage when those bounded analyzers have evidence; missing or remote-only evidence remains explicitly unavailable.
- External writes require explicit configuration and confirmation; telemetry is off by default.

## Distribution boundary

- The published package version is sourced from `[project].version` in `pyproject.toml`; `uv.lock` must remain synchronized.
- Merging to `main` does not publish a release. Publication is a deliberate TestPyPI-first workflow action.
- Release tooling may update version metadata and the lockfile, but never commits, tags, pushes, publishes, or writes to GitHub automatically.

## Information model

Five lanes organize nine review packs: Change Intelligence, Quality Evidence, Maintainability, Protection & Operations, and Readiness. The Evidence Ribbon connects source, observation, finding, confidence, and decision artifacts across those packs.

## Success criteria

The dashboard starts with one documented command, identifies the current workspace, refreshes Git status to a terminal job state, keeps the jobs list synchronized from SSE, explains unavailable actions, and remains usable by keyboard at desktop and mobile widths.

## Guardrails

Preserve the Evidence Studio structure, the five lane colors, and the review workflow. Do not invent repository facts, system metrics, configured providers, review findings, or successful capabilities.
