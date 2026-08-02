# Review Studio Project Audit — 2026-08-02

## Scope

This audit covered the loopback dashboard and API, the 30-action registry, frontend/backend contracts, private-dashboard search posture, automated verification, contributor-facing documentation, and the first PyPI/TestPyPI publication. It also reviewed the pending BaseDash light/dark theme implementation.

## Resolved findings

| Impact | Finding | Resolution | Verification |
| --- | --- | --- | --- |
| High | The private SPA had no explicit indexing policy, and `/robots.txt` fell through to the dashboard HTML. | Added document-level `noindex`, a deny-all plain-text `robots.txt`, and an `X-Robots-Tag` on all non-API responses. | API regression tests assert the policy and response headers. |
| Medium | Every client route inherited one generic document title and unknown routes silently rendered Overview. | Added deterministic route metadata and an honest not-found state. | Frontend route tests cover root, trailing slash, pack, job, and unknown routes. |
| Medium | `.env.example` and `metadata.json` still claimed Gemini/AI Studio integration that Review Studio does not provide. | Replaced the environment template with supported local options and removed the false Gemini capability. | Repository search confirms no active Gemini/AI Studio claim remains. |
| Medium | The integration handoff and frontend client retained a dead GitHub-review submission surface after the product moved to local review files. | Removed the throwing client methods and legacy submission types; documented `pr.create_review_file` as the supported path. | TypeScript compilation and action-contract tests pass. |
| Low | Design-system notes still described Geist Sans after the approved BaseDash implementation switched interface typography to Inter. | Updated the active and historical design notes and removed the unused Geist Sans package. | Frozen lockfile installation and production build pass. |
| Low | Vite configuration contained an obsolete AI Studio comment and malformed punctuation. | Replaced it with a factual local automation comment. | TypeScript compilation and production build pass. |
| Medium | The release process had no version-bump helper, lockfile guard, or TestPyPI-first reference procedure. | Added `scripts/release_version.py`, a manual CI check, `docs/releasing.md`, a changelog, and a security-reporting path. | Release-helper tests pass; the publication workflow checks `uv.lock`; the release procedure documents the exact manual gates. |
| Medium | A clean source checkout could run `uv sync` before the embedded dashboard existed, and the API health response hard-coded the first package version. | Documented and automated dashboard build-before-sync ordering; runtime health now reads installed package metadata. | Targeted API and release-helper tests pass. |

## Search and privacy decision

Review Studio is a loopback-only private application. Public-site recommendations such as canonical URLs, sitemaps, social cards, public JSON-LD, analytics identities, and `llms.txt` are intentionally not applicable. Adding them would create a false public identity and conflict with the product boundary. Rendered routes retain semantic headings and a `main` landmark, while crawler-facing responses are explicitly non-indexable.

## Trust review

- Capability truth remains backend-derived: 30 registered actions, all backed by local handlers.
- AI remains optional and cannot turn missing deterministic evidence into a pass.
- Provider credentials remain write-only in the dashboard and machine-local in macOS Keychain.
- The dashboard still exposes unknown, unavailable, blocked, failed, and stale states without demo substitution.
- No automatic source fixes, Git mutations, approvals, pushes, or GitHub review writes were introduced.

## Verification record

The final gate uses the committed lockfiles and runs:

```sh
bun install --frozen-lockfile
bun run build
uv lock --check
uv sync --frozen
bun run check
```

The package release workflow repeats the lockfile check and builds the distribution after verification. Version `0.1.0` was published successfully to both TestPyPI and PyPI through Trusted Publisher OIDC.

Browser verification covers the Overview, PR Review, job history, Settings, and unknown-route states; both light and dark themes; desktop and mobile layouts; console errors; and horizontal overflow. API end-to-end verification covers workspace refresh, Git-status job creation, persisted terminal state, and SSE evidence replay.

## Residual risk

- Provider availability cannot be guaranteed after a successful connection test; keys, quotas, endpoints, and models may change externally.
- GitHub PR import remains deliberately network-gated and depends on authenticated `gh`.
- Public search performance was not measured because the application is intentionally non-indexable and loopback-only.
- GitHub environment approval rules and branch-protection settings remain repository-owner decisions outside the committed workflow files.
