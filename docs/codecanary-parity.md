# CodeCanary parity assessment

Review Studio adopts patterns from the public [CodeCanary repository](https://github.com/alansikora/codecanary). CodeCanary is a workflow and CLI around configurable LLM providers, not a single review model. Its published design includes local diff review, provider selection, incremental thread triage, conversational replies, inline GitHub comments, status checks, and an optional human-confirmed fix loop.

Review Studio does not copy CodeCanary’s external writes or automatic fix behavior. Its safety contract remains local-first: no automatic source edits, commands, commits, pushes, approvals, comments, or merge decisions.

## Before and after

Percentages measure relevant capability coverage, not review accuracy. They are directional estimates based on the published CodeCanary capability surface and Review Studio’s implemented contracts and tests.

| Capability area | Before | After | Evidence after change |
| --- | ---: | ---: | --- |
| Local diff and uncommitted-change review | 80% | 85% | Bounded local Git evidence remains deterministic. |
| Full PR read path | 10% | 55% | GitHub metadata plus bounded remote patch and changed-line parsing. |
| Evidence and anti-hallucination controls | 60% | 75% | Allowlisted paths, redaction, schema validation, changed-line proximity, bounded patch, generated-output exclusion, rule IDs, and bounded code snippets. |
| Repository review rules | 25–35% | 65% | Optional `.review-studio/config.toml` with context, ignore globs, rules, and severity. |
| Incremental review and stale handling | 25–35% | 65% | Persisted revision-stable threads, status carry-forward, changed-revision reopening, same-revision AI skip. |
| AI review model separation | 0% | 35% | Configurable review and triage model identities; deterministic triage is active. |
| Local artifacts and provenance | 70% | 85% | Full Review automatically emits Markdown with digest, provider/model, rule IDs, code evidence, validation hints, and triage metadata. |
| GitHub inline comments and PR posting | 0–10% | 0–10% | Still intentionally absent. |
| GitHub status checks and merge gating | 0–10% | 0–10% | Still intentionally absent. |
| Agentic fix loop | 0% | 0% | Excluded by safety contract. |

## Honest result

- Relevant local review foundation: approximately **65–75%**.
- CodeCanary-style end-to-end PR review: approximately **45–55%**.
- GitHub conversation, status, and merge lifecycle: below **20%**.
- Review accuracy: **not yet measured**. Functional tests prove contracts and state transitions, not precision or recall.

The largest improvement is now present: Review Studio can read a bounded remote PR patch and preserve finding state across repeated local revisions. Remaining high-value gaps are GitHub conversation/status integration and a real benchmark corpus.

## Remaining gaps

1. Use a cheaper configured triage provider/model for ambiguous thread classification. Current triage is deterministic and safe; `triage_model` is recorded as policy but no remote triage request is made yet.
2. Add opt-in GitHub inline comments behind explicit confirmation and a dry-run preview.
3. Add commit-SHA-bound status checks only after comment and evidence safeguards are complete.
4. Keep automatic fixes out of default scope. If added later, require human confirmation and never allow automatic commit or push.

Formal precision/recall benchmarking starts after these core review-state and patch-read paths stabilize.
