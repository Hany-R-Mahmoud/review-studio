# Open-PR Integration Handoff

## Current control plane

Open-PR is one loopback-only FastAPI process. It serves the built React dashboard, inspects the selected repository, persists jobs and event replay in SQLite, and exposes the stable action registry.

- Command: `open-pr --workspace <path> --port <port>`
- HTTP boundary: `open_pr/api.py`
- Action registry and capability truth: `open_pr/registry.py`
- Bounded Git and workspace inspection: `open_pr/repository.py`
- Job execution and persisted events: `open_pr/jobs.py` and `open_pr/database.py`
- Frontend boundary validation: `src/api/schemas.ts`

All 30 registered local actions have live handlers. GitHub review submission is intentionally absent; `pr.create_review_file` creates an audited local Markdown artifact and can save an explicitly requested workspace copy. The dashboard derives capability states from the backend response.

## Adding a real helper

1. Keep the existing action ID in `open_pr/registry.py` and change its capability only when a real handler and its prerequisites exist.
2. Add a bounded implementation in `open_pr/jobs.py` or a small dedicated module. Use argument arrays, never shell interpolation, and keep paths inside the selected workspace.
3. Persist job state and events through `Database`; do not invent frontend-only progress.
4. Return typed Pydantic contracts and add the corresponding Zod boundary schema before rendering new fields.
5. Add a failing API test first, then verify both the job record and its SSE replay.

Mutating Git operations and external review submission remain out of scope. The only repository write is an explicitly confirmed review-file copy under `.open-pr/reviews/`.
