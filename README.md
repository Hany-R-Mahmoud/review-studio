# Open-PR

Open-PR is a local repository evidence dashboard backed by a loopback-only Python control plane. Its workspace controls and 30 actions run through bounded local handlers and persist revision-bound evidence in SQLite. GitHub review submission is intentionally replaced by audited local Markdown review files.

Open-PR is not a public website. The dashboard publishes `noindex` metadata, an `X-Robots-Tag`, and a deny-all `robots.txt`; no canonical URL, sitemap, social preview, or analytics identity is emitted for the loopback-only interface.

## Run locally

Requirements: Bun, Python 3.13+, and `uv`.

```sh
bun install --frozen-lockfile
uv sync --frozen
bun run dev
```

The command builds the dashboard, starts the loopback-only backend, and opens `http://127.0.0.1:3000`. Use `bun run dev -- --no-open --port 3012` when a different local port is needed.

For a unique command available from any repository, install the local launcher once:

```sh
bun run build
uv tool install --editable .
run-open-pr
```

`run-open-pr` reviews the current terminal directory by default, accepts an optional repository path,
rebuilds a stale editable-checkout dashboard automatically, and selects the next loopback port when
the requested port is busy. Packaged installs use the embedded dashboard.

Provider credentials are optional. Configure OpenAI, Anthropic, or an OpenAI-compatible endpoint from **Settings**; credentials are stored only in this machine's macOS Keychain and never returned to the browser or written to SQLite. **Connected** is the result of the latest validation request, not a permanent availability guarantee; keys can expire, be revoked, rate-limited, or encounter provider downtime. Settings includes an explicit **Revoke key** action that removes the credential from the local Keychain. OpenAI-compatible endpoints may be either a base URL such as `https://host/v1` or the complete chat-completions URL. A full deterministic review continues when no provider is configured.

AI is an explicit per-action enhancement, not a prerequisite. The dashboard can add one bounded,
redacted provider pass to local PR analysis, the full review, focused-test proposals, failure
diagnosis, refactor plans, security review/remediation, runtime explanations, dependency plans,
documentation scans, and type scans. Deterministic handlers run first and remain authoritative;
provider failure, rate limiting, malformed output, or missing evidence leaves the local result
available and marked partial/unavailable. Repeated identical requests reuse only validated finding
data in memory; prompts, repository context, and credentials are never cached.

Each supported action now builds a different evidence package: changed hunks and callers for PR and
refactor work, tests and coverage for test work, clustered logs for runtime diagnosis, and manifests
plus lockfiles for dependency planning. Before a request, **Preview remote context** shows the exact
eligible files, evidence classes, byte count, estimated tokens, destination host, redaction count,
truncation state, and digest. If the workspace changes after preview, Open-PR skips the remote call
and keeps the deterministic result. Settings provides a local daily attempt limit, optional fallback
through other already-connected providers, and a credential-free per-attempt usage ledger. Token
counts are marked as estimates and monetary cost remains unknown without a trusted price source.

AI output is accepted only after local schema and evidence validation. Unknown paths, unsupported
severities, malformed required fields, and fabricated verification claims are rejected; a line claim
outside the changed hunk is retained only as an unverified general finding. TypeScript/JavaScript
complexity, exports, references, and documentation use Open-PR's pinned TypeScript compiler AST;
Python structure uses the standard `ast` parser. Neither analyzer executes reviewed repository code.

## Action prerequisites

Most actions inspect the selected repository immediately. Actions that depend on evidence not present in the workspace stop as `Blocked` with a specific code instead of inventing a result:

- `pr.analyze_local` accepts an optional local `baseBranch`. The dashboard defaults it to `main`; the handler compares from the Git merge base so committed branch changes and current local edits are included without network access.
- `pr.analyze_github` requires an integer `prNumber`, authenticated `gh`, and `OPEN_PR_ENABLE_NETWORK=1`.
- `test.analyze_coverage` requires `coverage/lcov.info`, `coverage.xml`, or `cobertura.xml`.
- `test.diagnose_failure` requires a bounded local test/failure log.
- `runtime.import_logs` and `runtime.explain_cluster` require a bounded local `.log` or `.txt` runtime source.

`pr.export_report` produces persisted revision-bound evidence with JSON, Markdown, and self-contained HTML downloads on the job detail page. Repository source files are not changed by analysis actions.

`review.run_full` reuses one fingerprinted evidence snapshot across the packs. Checks that can create caches require an explicit preview confirmation. `pr.create_review_file` always stores an editable Markdown artifact; the optional workspace copy is an audited write to `.open-pr/reviews/` and is deliberately visible in Git status.

## Verify

```sh
bun run check
bun run build
```

The API, 30 action contracts, built dashboard, client-side deep links, workspace refresh, persisted job/review state, SSE event replay, provider-secret isolation, staleness, artifact containment, pack-specific context, preview invalidation, provider fallback, daily budgets, AI output rejection, compiler-AST analysis, redaction, and optional-input paths are covered by the test suite.
