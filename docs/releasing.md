# Releasing Review Studio

This is the human- and model-readable release procedure for the `review-studio` package.

## Release rules

- The release source of truth is `[project].version` in `pyproject.toml`.
- `uv.lock` is generated from the project manifest and must be committed with a version bump.
- `package.json` is the private frontend workspace manifest; its `0.0.0` version is not the package release version.
- PyPI versions are immutable. A published version cannot be replaced with corrected files; publish a higher version instead.
- Merges to `main` do not publish. The package workflow is manual and accepts either TestPyPI or PyPI as its target.
- The release helper does not commit, tag, push, approve, or publish.

## 1. Choose and preview a version

Run from the repository root. The normal first release after `0.1.0` is a patch release:

```sh
uv run scripts/release_version.py patch --dry-run
```

The helper also accepts `minor`, `major`, or an explicit version:

```sh
uv run scripts/release_version.py minor
uv run scripts/release_version.py 0.2.0
```

The helper updates `pyproject.toml` and regenerates `uv.lock`. It only supports numeric `MAJOR.MINOR.PATCH` versions; coordinate pre-releases manually if that policy is introduced later.

## 2. Update notes and verify locally

Add the user-facing changes under the new version in [`CHANGELOG.md`](../CHANGELOG.md), then run:

```sh
bun install --frozen-lockfile
bun run build
uv lock --check
uv sync --frozen
bun run check
uv build --no-sources
git diff --check
git status --short
```

The dashboard must be built before `uv sync` because the Python package embeds the built dashboard.

Inspect the version and distribution contents before committing:

```sh
uv run python -c "import importlib.metadata; print(importlib.metadata.version('review-studio'))"
unzip -l dist/review_studio-*.whl | grep 'review_studio/static/'
```

## 3. Commit and optionally tag

Review the diff, then perform Git operations deliberately:

```sh
git add pyproject.toml uv.lock review_studio/__init__.py review_studio/api.py CHANGELOG.md
git commit -m "release: 0.2.0"
git tag -a v0.2.0 -m "Review Studio 0.2.0"
git push origin main v0.2.0
```

Replace `0.2.0` with the version actually selected. A tag is recommended for traceability, but the workflow publishes the checked-out commit and does not require a tag.

If branch protection requires pull requests, push the release branch instead, open a PR into `main`, wait for the required checks, and merge it before dispatching the publish workflow. Keep the release tag on the verified release commit used by the workflow.

## 4. Publish to TestPyPI first

In GitHub, open **Actions → Publish Review Studio → Run workflow**, choose `testpypi`, and run it from the release commit. The workflow builds the dashboard, checks the lockfile, runs the full check command, builds the wheel and source distribution, and publishes through the configured Trusted Publisher.

After the workflow succeeds, inspect [the TestPyPI project](https://test.pypi.org/project/review-studio/) and smoke-test the exact version. TestPyPI is not a complete mirror of PyPI, so install runtime dependencies from production PyPI and install the package itself from TestPyPI. This keeps the package-under-test exact without allowing stale TestPyPI dependency artifacts to win resolution:

```sh
uv venv /tmp/review-studio-testpypi-0.2.0
uv pip install \
  --python /tmp/review-studio-testpypi-0.2.0/bin/python \
  --index-url https://pypi.org/simple \
  "aiosqlite>=0.21" "defusedxml>=0.7.1" "fastapi>=0.116" \
  "keyring>=25.6" "orjson>=3.11" "platformdirs>=4.4" \
  "pydantic-settings>=2.10" "sqlalchemy[asyncio]>=2.0" \
  "typer>=0.16" "uvicorn[standard]>=0.35"
uv pip install \
  --python /tmp/review-studio-testpypi-0.2.0/bin/python \
  --no-deps \
  --index-url https://test.pypi.org/simple \
  review-studio==0.2.0
/tmp/review-studio-testpypi-0.2.0/bin/review-studio --no-open --port 3999
```

In a second terminal, confirm the packaged dashboard responds:

```sh
curl -fsS http://127.0.0.1:3999/overview | head -c 200
```

Stop the first terminal with `Ctrl-C` after the check. This verifies the installed entry point, loopback server, and bundled dashboard rather than only checking command-line help text.

Replace `0.2.0` in the temporary environment path and package requirement with the release being tested. Do not use `--index-strategy unsafe-best-match` for this check; it can select unrelated or stale packages from TestPyPI.

## 5. Publish to PyPI

Only after the TestPyPI package and smoke test are correct, run the same workflow with target `pypi`. Confirm the exact version at [PyPI](https://pypi.org/project/review-studio/), then smoke-test it from a clean working directory:

Start the installed package on a temporary loopback port and request `/overview` as above, replacing the TestPyPI environment path with the production install or using a fresh environment from PyPI. Refresh the package index when checking immediately after publication:

```sh
uv tool run --refresh --from review-studio==0.2.0 review-studio --no-open --port 3999
```

The workflow uses short-lived GitHub OIDC credentials through the PyPI/TestPyPI Trusted Publisher configuration; no long-lived PyPI token is stored in the repository.

## If something goes wrong

If a version is already published, do not retry with the same version. Fix the source, bump to the next version, update `CHANGELOG.md`, and repeat the TestPyPI-first procedure. Keep failed build artifacts and workflow logs available for diagnosis; do not manually delete project files from the repository to recover.
