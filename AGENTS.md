# Review Studio Contributor Guide

## Source of truth

- Read `README.md` for setup and verification commands.
- Read `PRODUCT.md` for trust, safety, and scope constraints.
- Read `DESIGN.md` before changing the dashboard interface.
- Treat `review_studio/registry.py` and the typed Pydantic/Zod contracts as capability truth.

## Working rules

- Keep the service loopback-only and provider credentials in the local macOS Keychain.
- Never fabricate evidence, pass missing capabilities, execute AI-generated commands, or add automatic fixes, commits, pushes, approvals, or GitHub writes.
- Use fixed command argument arrays, contain paths inside the selected workspace, and preserve deterministic results when AI is unavailable.
- Keep the dashboard intentionally non-indexable; it is a private local tool, not a public site.
- Update documentation and both backend/frontend contracts when behavior changes.

## Verification

Install from the committed lockfiles, then run:

```sh
bun install --frozen-lockfile
bun run build
uv lock --check
uv sync --frozen
bun run check
```

For UI changes, also verify the affected routes in both themes and at desktop and mobile widths.
