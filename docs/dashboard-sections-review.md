# Dashboard Sections Review

**Review date:** 2026-08-05  
**Scope:** Dashboard sections outside the PR Review workspace: Overview, action packs, quick action search, job detail, History, Settings, Help, and shared shell behavior.  
**Target:** A private, loopback-only, evidence-first repository review control plane for developers and reviewers.  
**Review lenses:** Design, functionality, reliability, effectiveness, target fit, and AI integration where relevant.

## Executive summary

The dashboard has a coherent visual system and a useful five-lane information architecture. The most important work is not a visual refresh; it is restoring trust in capability and evidence state before expanding the number of actions.

The highest-priority issues are:

1. The registry reports every action as `ready`, so the Overview claims `30 ready · 0 gated` even when actions require missing scripts, confirmation, GitHub access, or an AI provider.
2. Job history and job detail endpoints are not scoped to the selected workspace, so a shared local database can expose another repository's history and evidence.
3. Global action search runs actions without their required inputs or confirmation flow. This was reproduced by starting `verification.run_checks` from search; it created a blocked job with `EXECUTION_CONFIRMATION_REQUIRED`.
4. `verification.discover_checks` requires confirmation in the backend but is not included in the pack's confirmation UI, so its normal path becomes a blocked job.
5. Overview and pack actions use inconsistent base-branch handling; Overview hardcodes `main`, which is unreliable for repositories using `master`, `trunk`, or another configured base.

These are trust, correctness, and workflow issues. They should be addressed before treating the dashboard as a reliable review starting point. The current visual layout, responsive stacking, evidence panels, and explicit blocked-job presentation are directionally strong.

## Evidence and validation

### Sources inspected

- `README.md`, `PRODUCT.md`, and `DESIGN.md` for product truth, trust boundaries, target users, states, and responsive/accessibility requirements.
- `review_studio/registry.py`, API/database routes, readiness/quality handlers, and frontend API/types for capability and contract behavior.
- Overview, pack, shell, job detail, History, Settings, and Help implementations.

### Runtime checks

- `bun run build` — passed.
- `bun run check` — passed: TypeScript, Node tests, Ruff, basedpyright, and pytest (`65` tests passed).
- `uv lock --check` — passed.
- Running dashboard inspected at desktop and 420px mobile widths in both Overview and representative pack/settings routes.
- Quick Action search was used to run `verification.run_checks` without pack context. The job correctly stopped before executing because confirmation was absent, but the search flow exposed the invalid path instead of collecting the required confirmation.

### Severity

- **P1 — Trust or correctness blocker:** Can show false capability/evidence, cross workspace data, or an unsafe/invalid action path.
- **P2 — Important workflow/reliability issue:** Meaningfully reduces successful use or makes a safe state hard to understand.
- **P3 — Quality/polish issue:** Limited impact, but worth fixing as the surface matures.

## Findings

### P1 — Capability registry falsely reports every action as ready

**Lenses:** Reliability, target fit, effectiveness, trust  
**Evidence:** `review_studio/registry.py:207-217` returns `"ready"` from `action_status` for every action; the live Overview then renders `readyActions.length` and `gatedActions` in `src/features/Overview.tsx:129-131`. The running dashboard showed `30 ready · 0 gated`, and pack rows showed `Ready` for all actions.

**Why it matters:** The product contract explicitly distinguishes `ready`, `missing_prereq`, and `unconfigured_live`. A developer cannot tell whether an action is runnable, merely registered, or dependent on missing repository/provider/network evidence. This makes the central capability summary misleading and weakens the product's core promise of visible capability truth.

**Suggested fix:**

- Compute capability status per action from the current workspace, discovered scripts/checks, provider state, network policy, required inputs, and any other declared prerequisite.
- Return a structured reason/code and human-readable explanation with the action status.
- Keep “registered” separate from “ready”; count only genuinely executable actions in the Overview.
- Make the same status contract drive the Overview, pack rows, Help glossary, and Quick Action search.
- Add tests covering at least: missing script, missing provider, network-disabled GitHub action, required confirmation, and a genuinely ready local action.

### P1 — Jobs and history are not scoped to the current workspace

**Lenses:** Reliability, privacy, target fit  
**Evidence:** `review_studio/api.py:134-145` lists and loads jobs without a workspace filter. `review_studio/database.py:104-108` selects all jobs newest-first. The frontend calls `/api/jobs` in `src/api/client.ts:89-91`, while `src/features/HistoryView.tsx:22-24` tells users the list is “actions run in this workspace.”

**Why it matters:** The database is persistent and the app can be pointed at different repositories. A user can see or open another repository's job history, revision, findings, artifacts, or event stream. This conflicts with the product statement that history is local evidence for the selected workspace and creates a serious trust/privacy boundary failure.

**Suggested fix:**

- Resolve the current workspace identity from the selected root and pass it through list, get, event, retry, and cancel operations.
- Filter `list_jobs` by `workspace_id`; add a database index if needed.
- Reject or return `404` for a job whose `workspace_id` does not match the current workspace on every job route, not only the list route.
- Apply the same check to review-session lookup, findings, and artifact download if those identifiers can be reached from another workspace.
- Add an integration test that creates jobs for two roots and proves each app instance sees only its own jobs.

### P1 — Quick Action search bypasses required inputs and confirmations

**Lenses:** Functionality, effectiveness, reliability  
**Evidence:** `src/shell/QuickActionDialog.tsx:6-11,47-54` exposes only `onRun(actionId)` and runs the action with no input. The dialog does not collect a PR number, base branch, confirmation, or AI preview digest. The pack flow in `src/features/PackView.tsx:64-70,124-148` contains action-specific input logic, but Quick Action search bypasses it.

**Runtime evidence:** Running `verification.run_checks` from Quick Action search created a job that stopped with `EXECUTION_CONFIRMATION_REQUIRED` and a command preview. The guard prevented execution, but the user was placed into an invalid job flow instead of being guided to the required confirmation.

**Why it matters:** Search looks like a global command palette and presents actions as runnable. It can start jobs that are guaranteed to block or, for future actions, could omit important inputs. It also makes the same action behave differently depending on entry point.

**Suggested fix:**

- Prefer making search a navigation entry point: select the action and open its owning pack with the correct context.
- If direct execution is required, use the action contract to render an action-specific input/confirmation form before creating a job.
- Carry `optionsSchema`, defaults, and prerequisite metadata through the backend and frontend typed contracts.
- Do not enable the Run control until required inputs and any AI preview/confirmation are satisfied.
- Add coverage for `pr.analyze_github`, `review.run_full`, `verification.run_checks`, and an input-free local action.

### P1 — `verification.discover_checks` requires confirmation but has no confirmation control

**Lenses:** Functionality, safety, effectiveness  
**Evidence:** `review_studio/handlers/readiness.py:29-45` requires `confirmed is True` for `discover_checks`, but `src/features/PackView.tsx:55-57` includes only `lint.run`, `lint.evaluate_gate`, and `verification.run_checks` in `requiresExecutionConfirmation`.

**Why it matters:** The pack's “Discover Approved Checks” path presents a normal Run action, then the backend blocks it because the UI never supplies the required field. This is a broken contract at a primary verification workflow step.

**Suggested fix:**

- Add `verification.discover_checks` to the confirmation flow immediately.
- Prefer deriving this behavior from the backend action definition rather than maintaining a frontend list of action IDs.
- Show the exact fixed argv preview and the possible normal tool-cache side effect before asking for confirmation.
- Add a component/contract test that asserts every backend-required confirmation is represented in the pack UI.

### P1 — Dismissing a finding can proceed when the user cancels the reason prompt

**Lenses:** Functionality, reliability, trust  
**Evidence:** `src/features/JobDetail.tsx:75-84` uses `window.prompt(...) ?? undefined`, then always calls `api.updateFinding`. Cancel returns `null`, which is converted to `undefined`, so the finding is still dismissed.

**Why it matters:** A cancel action should not silently commit a local triage decision. This is particularly harmful in a review tool where dismissal reasons are part of the audit trail.

**Suggested fix:**

- Return early when the prompt result is `null`.
- Prefer an in-app accessible dialog with explicit Cancel and Dismiss actions, required reason validation, focus management, and keyboard handling.
- Add a test for cancel, empty reason, successful dismissal, and reopen.

### P1 — Job detail mutation failures are unhandled

**Lenses:** Reliability, effectiveness  
**Evidence:** `src/features/JobDetail.tsx:68-85` calls `createReviewFile` and `updateFinding` without `try/catch`, busy state, or an error state. Buttons invoke these functions with `void` at `:177-191`.

**Why it matters:** Database contention, stale review state, artifact path validation, or a transient server failure can produce an unhandled rejection with no recovery message. The user cannot tell whether the review file was created or the triage change persisted.

**Suggested fix:**

- Add separate busy/error state for artifact creation and finding triage.
- Disable only the affected control while its request is pending.
- Preserve the draft/reason and show the server error with Retry.
- Refresh or reconcile the persisted review after a successful mutation.
- Add failure-path tests for both operations.

### P2 — Overview hardcodes `main` while pack actions accept a base branch

**Lenses:** Reliability, AI integration, target fit  
**Evidence:** `src/features/Overview.tsx:93-97` sends `baseBranch: 'main'`, and the AI preview path uses the same hardcoded input. In contrast, `src/features/PackView.tsx:44,152-164` exposes an editable base branch, also defaulting to `main`.

**Why it matters:** Repositories using `master`, `trunk`, a release branch, or a configured repository default can be blocked or analyzed against the wrong merge base from the main entry point. AI context digests are also bound to the wrong input, so preview and user expectation can diverge.

**Suggested fix:**

- Derive the default from repository metadata/configuration when available.
- Expose the same base-branch control in Overview, or make Overview navigate to the pack flow before execution.
- Include the selected branch in the preview summary and digest inputs.
- Add tests for non-`main` base branches and missing/unknown base-branch metadata.

### P2 — Confirmation is not informed by the command preview

**Lenses:** Design, safety, effectiveness  
**Evidence:** `src/features/PackView.tsx:152-164` shows a generic confirmation description. The exact command is only returned by the backend after an unconfirmed request, for example in `review_studio/handlers/readiness.py:39-45` and `review_studio/handlers/quality.py:118-125`.

**Why it matters:** The user is asked to consent to execution without seeing the exact fixed argv, source manifest, timeout, or cache side effect. The product's trust model calls for an evidence-first preview.

**Suggested fix:**

- Add a discovery/preview contract that returns the exact command array, source manifest, timeout, and known side effects before execution.
- Render that preview next to the confirmation checkbox.
- Keep the backend confirmation gate authoritative; the UI should improve informed consent, not replace the server check.

### P2 — AI action label suggests a runnable action while the control is disabled

**Lenses:** Design, AI integration, effectiveness  
**Evidence:** `src/features/PackView.tsx:124-148` disables the primary button when AI is enabled without a matching preview, but labels it “Preview AI context.” A separate preview control is rendered lower in the form.

**Why it matters:** A disabled button cannot perform the action its label describes. The user may not understand that the lower control is the required next step.

**Suggested fix:**

- Make the primary control either perform the preview or say “Preview required below” while disabled.
- Prefer one clear two-step flow: Preview context → Review manifest → Run with digest.
- Keep the selected action, inputs, file count, byte count, provider/model, and digest visible after preview.

### P2 — History has no workspace-aware pagination or bounded query

**Lenses:** Reliability, effectiveness  
**Evidence:** `review_studio/database.py:104-108` returns every job; `src/api/client.ts:89-91` fetches the full array; `src/features/HistoryView.tsx:36-59` renders every filtered job. Overview limits only its local display, not the query.

**Why it matters:** A persistent local review database grows with every action. Fetching and rendering the complete history will eventually make startup and navigation slower and increases the impact of the workspace-scoping defect.

**Suggested fix:**

- Add workspace-scoped pagination with a stable cursor or `limit/offset` contract.
- Default to a bounded recent window and offer “Load more.”
- Add server-side action/status/date filters where useful.
- Preserve the current search behavior over the loaded or server-filtered set and show the result scope.

### P2 — Settings can leave provider model/default state ambiguous

**Lenses:** Design, functionality, AI integration  
**Evidence:** `src/features/SettingsView.tsx:6-16,112-116` changes endpoint when provider kind changes but retains the current model (`gpt-5-mini`). `saveAndTest` always sends `isDefault: true` at `:38-46`. There is no explicit “set as default” control or provider-specific model guidance.

**Why it matters:** Switching from OpenAI to Anthropic can retain an invalid or misleading model ID. Saving a second provider silently changes the default provider, which makes fallback behavior difficult to reason about.

**Suggested fix:**

- Reset or suggest a provider-specific model when provider kind changes, while preserving user input only when explicitly intended.
- Add a clear “Set as default” control and show the current default/fallback order.
- Explain that Save & test performs a real provider request and what “connected” means.
- Clarify whether keyless local OpenAI-compatible endpoints are supported. The current default endpoint points to `127.0.0.1:11434`, while runtime provider validation appears to require a connected credential; align the UI, contract, and runtime policy.

### P2 — Help does not explain the states users must interpret

**Lenses:** Design, effectiveness, target fit  
**Evidence:** `src/features/HelpView.tsx:11-16,18-63` covers the trust boundary, keyboard shortcuts, and action glossary, but not `ready` vs `missing_prereq` vs `unconfigured_live`, stale revisions, AI preview/privacy, or the distinction between `Blocked`, `Failed`, `Cancelled`, and `Unknown`.

**Why it matters:** Help is the natural place for a new developer or reviewer to learn what the dashboard can safely claim. Without state explanations, users may interpret a blocked action as a product failure or a missing capability as a successful no-op.

**Suggested fix:**

- Add a concise state glossary with “what it means,” “what evidence is missing,” and “what to do next.”
- Explain revision/worktree binding and how to recognize stale evidence.
- Explain AI preview contents, redaction boundary, provider/model disclosure, digest binding, and the fact that AI is optional.
- Add contextual links such as “Open verification pack” or “Configure provider.”

### P2 — Overview does not provide a decision-oriented next action

**Lenses:** Design, effectiveness, target fit  
**Evidence:** `src/features/Overview.tsx:135-141` presents a five-lane runway and counts, while the hero provides generic actions. There is no evidence-backed “next best action” based on the current repository state, recent jobs, or verification gaps.

**Why it matters:** The runway is a good information model, but a developer opening the dashboard still has to choose among many actions without guidance. The product target is an operational control plane, so the first screen should reduce decision time while preserving uncertainty.

**Suggested fix:**

- After workspace inspection, show a compact revision-bound status summary: changed files, current verification state, latest review freshness, open high-risk findings, and unknowns.
- Recommend one next action only when its prerequisite evidence supports the recommendation.
- Use explicit empty/unknown states; never infer findings or health from absent jobs.
- Keep the five-lane runway as the navigation model, but make the top area outcome-oriented.

### P3 — History search is case-sensitive for action IDs

**Lenses:** Functionality, polish  
**Evidence:** `src/features/HistoryView.tsx:13-16` lowercases the query and job ID but not `job.actionId`.

**Suggested fix:** Change the action comparison to `job.actionId.toLowerCase().includes(search)` and add a focused test.

### P3 — AI usage ledger truncation is not disclosed

**Lenses:** Effectiveness, transparency  
**Evidence:** `src/features/SettingsView.tsx:149-156` renders `usage.slice(0, 20)` while the header displays the total call count.

**Why it matters:** A user may see “200 calls” and only 20 rows without knowing that the table is intentionally partial.

**Suggested fix:** Label the table “Latest 20 calls,” add pagination/load-more, or provide a clear empty/limit explanation.

## Design assessment

### What is working

- The five-lane runway maps cleanly to the product's review model and creates a useful orientation layer.
- Desktop hierarchy is clear: workspace identity, primary actions, repository facts, then packs.
- The 420px mobile layout remained usable in the inspected Overview, verification pack, and Settings routes; content stacked rather than disappearing.
- Status badges, evidence panels, provenance, event stream, and explicit error banners support the evidence-first direction.
- The visual language in the inspected routes is consistent with `DESIGN.md`; no confirmed layout or theme defect was found in this pass.

### Design principle for the next pass

Prioritize “truthful affordance” over additional decoration: a control should communicate whether it can run, what it requires, what evidence it will use, and what the user should do next. This single principle addresses the registry, Quick Action, confirmation, AI, Help, and Overview findings together.

## Recommended implementation order

### Gate 1 — Restore capability and workspace truth

1. Implement real action capability statuses and reasons.
2. Scope all jobs, events, reviews, findings, and artifacts to the current workspace.
3. Add contract/integration tests for capability state and cross-workspace access.

### Gate 2 — Make every entry point safe and complete

1. Replace Quick Action direct execution with pack navigation or schema-driven input collection.
2. Fix the missing `verification.discover_checks` confirmation path.
3. Surface exact command previews before confirmation.
4. Fix JobDetail mutation cancellation/error handling.

### Gate 3 — Improve task completion and AI clarity

1. Unify base-branch selection and AI preview inputs.
2. Clarify the AI two-step flow and provider default/model behavior.
3. Add evidence-backed Overview next-action guidance.
4. Expand Help and bound/paginate History and the AI usage ledger.

## Suggested acceptance criteria

- The Overview never displays an action as `ready` unless its declared prerequisites are currently satisfied.
- A job, event, review, finding, or artifact from another workspace cannot be listed, opened, mutated, or downloaded.
- Every action entry point either collects its required inputs or navigates to the context that does.
- Every backend confirmation requirement has a visible, informed UI flow and remains enforced server-side.
- Review-file creation and finding triage show pending, success, and failure states without unhandled rejections.
- Non-`main` repositories can run local/AI review from the main workflow with the selected base branch preserved in the evidence digest.
- Help explains capability and terminal states in user language.
- History and usage queries remain bounded as the local database grows.

