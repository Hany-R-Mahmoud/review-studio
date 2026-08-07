# Changelog

Release notes for Review Studio are recorded here. The package version is maintained in `pyproject.toml`.

## 0.2.5 — 2026-08-07

- Fixed persisted review-file results with nullable session and AI provenance fields so readable Markdown previews and download/copy controls are restored.

## 0.2.4 — 2026-08-07

- Added readable Markdown report templates for every dashboard action, including terminal-state reports for blocked, failed, and cancelled jobs.
- Added human-readable report preview, copy, and download controls with technical evidence kept as a separate supplemental export.
- Standardized PR review issues as code snippet, reason, and suggested fix, with supporting regression coverage.

## 0.2.3 — 2026-08-07

- Added concise human-readable PR review exports with prioritized findings, verification, checklist, and local draft content.
- Added clipboard copy, review download, and full-evidence download actions to the PR workspace and job evidence view.

## 0.2.2 — 2026-08-07

- Fixed dashboard action-catalog serialization so optional fields match the frontend contract and all sidebar workspaces load correctly.
- Added regression coverage for the published API response shape.

## 0.2.1 — 2026-08-05

- Added the evidence-backed PR Review & Visuals workspace with changed-file navigation, diff hunks, topology, findings, provenance, and local review drafts.
- Added persisted review history, finding triage, optimistic draft autosave, and bounded internal dependency and coverage evidence.
- Expanded action previews, job state, provider handling, API contracts, and automated coverage for dependable review workflows.

## 0.2.0 — 2026-08-04

- Added evidence-backed review artifacts with file and line references, confidence, verification state, provenance, and known unknowns.
- Added deterministic change-topology graph data and a responsive dashboard visualization.
- Added explicit AI context preview, digest matching, and separate AI-enriched summary artifacts that remain marked unverified.
- Improved GitHub read actions, repository/worktree fingerprinting, job persistence, and review navigation.
- Expanded automated coverage for live actions, API contracts, dependable review behavior, and AI refinements.

## 0.1.0 — 2026-08-02

- Initial public release of the local-first Review Studio repository review dashboard.
- Published the bundled dashboard and `review-studio` command to PyPI.
- Added manual Trusted Publisher workflows for TestPyPI-first releases.
