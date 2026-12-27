# Pull-Request Feedback Closure

## Purpose

Turn pull-request feedback into an auditable closure loop. Do not treat a passing patch or a reply count as completion. A review cycle is closed only when every material thread has a disposition, the applicable changes and checks have evidence, replies remain attached to the original discussions, and current merge readiness has been verified.

Use this reference when checking PR status, addressing review feedback, preparing a merge-readiness report, or closing an agent-assisted review cycle.

## Choose the operating mode

### Status mode

Use status mode for read-only requests. Do not edit code, reply, resolve threads, request reviews, or merge.

Report:

- repository and pull-request identity;
- title, author, state, base and head branches, draft state, and URL;
- mergeability or conflicts;
- required and observed checks, including failures and pending work;
- approvals, changes requested, and relevant reviewer state;
- total and unresolved review threads;
- suppressed review material, including resolved, outdated, minimized, collapsed, or
  hidden-by-default comments, with any access gap stated explicitly;
- a concise summary of every unresolved thread;
- a verdict from the [merge readiness policy](merge-readiness.md).

Never infer readiness from a green subset of checks or from the absence of visible comments when thread coverage is incomplete.

### Address-feedback mode

Use address-feedback mode only when the user has authorized changes. Separate the read-only triage from mutation so the responsible human can inspect the proposed dispositions before implementation.

Do not merge as part of this mode unless the user separately and explicitly authorizes the merge.

## Preserve the three identities

GitHub review workflows use different identifiers for different operations. Keep them attached to each tracked item:

| Identity | Purpose |
| --- | --- |
| **Thread ID** | Resolve or re-query the review thread. |
| **Comment database ID** | Reply to the original inline comment when the API requires it. |
| **Commit SHA or evidence reference** | Identify the change, test result, decision, or explanation that addresses the concern. |

Do not use a comment ID where a thread ID is required. Do not create a new top-level thread when an in-thread reply is possible.

## Lifecycle

### 1. Resolve the exact target and authority

Confirm the repository, pull-request number, current branch or head SHA, and granted authority. Prefer structured GitHub connector reads. Use local GitHub CLI or GraphQL only when connector coverage is insufficient, particularly for unresolved-thread state, resolution mutations, or Actions logs.

Capture the initial PR status before changing anything.

Always retrieve and read suppressed review material when the host exposes it. This includes
resolved threads, outdated diff comments, minimized comments, collapsed discussions, and other
review content hidden by the default view. Use suppressed material to understand prior decisions,
repeated concerns, rejected approaches, and stale context. Do not automatically reopen it or count
it as currently unresolved.

If the available connector, CLI, or API cannot expose suppressed material, record the coverage gap
and use Unknown for any conclusion that depends on complete comment history.

### 2. Triage every unresolved thread

For each unresolved thread:

1. Record the author, URL, thread ID, comment ID, and a concise summary.
2. Read the referenced diff and surrounding code.
3. State the actual concern rather than copying the comment.
4. Classify it:
   - **ACCEPT**: change code, tests, documentation, or configuration.
   - **REJECT**: retain the current behavior and answer with concrete rationale or evidence.
   - **OWNER DECISION**: escalate a consequential product, architecture, security, compatibility, cost, or scope choice.
5. Propose the smallest complete action and the evidence that will close it.

Present the dispositions and stop for human approval before editing. Do not hide ambiguous items inside an ACCEPT bucket.

### 3. Implement approved dispositions

For approved ACCEPT items:

- make the minimum effective change;
- preserve the repository's conventions and unrelated work;
- add or update the smallest tests that demonstrate the behavior;
- run repository-defined lint, tests, type checks, builds, or other applicable checks;
- keep review-driven changes in one coherent commit when repository policy and granted authority call for a commit.

For fixes that change behavior, invariants, transitions or implementation correspondence, reproduce the failure first. Update applicable Conformance contracts, matrices, expected cases, adapters, checker sources, regression tests, TLA+ specifications and Lean 4 proofs in the same PR. For reuse, identify the rules and cases that still cover the change and explain why.

After the last edit to implementation or verification sources, inspect the complete diff again, then rerun affected checks on the final head. Cite the fixing commit and fresh results in the original thread. If required coverage is missing, stale or outside your authority, report the gap and keep the thread open. Only an explicit owner decision can defer coverage within repository policy. Record scope, rationale, risk and follow-up. Never treat a deferral as a passing check.

For approved REJECT items:

- do not change correct code merely to appease a reviewer;
- add an inline comment only when the rationale is durable, non-obvious, and useful outside the review discussion;
- otherwise keep the explanation in the thread or decision record to avoid comment noise.

For OWNER DECISION items, wait for the decision and record it before continuing.

When a repair changes behavior, revisit its allowed and forbidden examples,
challenge the rule and refresh proofs and mapped tests. Reassess evidence
origin and required reviews on the repaired head before claiming readiness.

### 4. Reply in the original threads

Reply to every disposition in its original thread. Include:

- what changed or why no change was made;
- the relevant commit SHA, test result, decision record, or other checkable evidence;
- any remaining limitation or follow-up.

Do not claim “fixed” when the response is only an explanation. Do not start duplicate conversations for the same concern.

### 5. Resolve only after closure

Resolve a thread only after its approved action or explanation is present and repository policy permits resolution. Use the thread ID for resolution. After a further implementation or verification edit to the fix, inspect the diff, verify the new head and update the reply before resolving. A failed or unavailable recheck leaves the thread open.

Do not resolve an OWNER DECISION item, a failing fix, or a concern awaiting reviewer confirmation merely to reach zero.

### 6. Re-query and verify

Fetch current thread state after replies and resolutions. Confirm zero unresolved threads or list each remaining blocker. Re-run affected checks when the final change can invalidate earlier evidence.

Follow the repository's review method. When it selects a subagent, run one
independent read-only reviewer on the exact base and head alongside verification.
For behavior changes, require the reviewer to challenge the acceptance criteria
and added complexity. Could the tests pass while the actual path loses, duplicates
or adds a business effect? Have the reviewer check observed counts under relevant
failure, retry, concurrency and restart conditions.
Record the verdict and evidence gaps and repeat after substantive changes. Do not request a hosted
AI review or wait on a timer. If unavailable, report the gap. Check existing
discussions, required approvals and CI separately.

### 7. Report merge readiness

Apply the [merge readiness policy](merge-readiness.md) to the current PR revision.

## Closure gate

Before declaring the review cycle complete, verify:

1. The exact repository, PR, and head revision were checked.
2. Initial status and unresolved threads were captured before mutation.
3. Every material thread has an approved disposition.
4. ACCEPT changes have relevant validation evidence.
5. REJECT explanations are concrete and did not create unnecessary code comments.
6. Replies remain in the original threads and reference checkable evidence.
7. Thread and comment IDs were used for their correct purposes.
8. Current unresolved-thread count was re-queried after mutations.
9. Required independent review was completed for the applicable revision.
10. The readiness verdict reflects current checks, approvals, conflicts, draft state, threads, and repository policy.
11. No merge occurred without separate authorization.

## Handoff after merge

A review ends with the verdict. If delivery was separately authorized and the host confirms
the merge, continue the owning workflow's local cleanup. Confirm required checks and
exclusive use, preserve verification evidence outside the checkout and verify the copies
before retiring the matching worktree and local branch. Keep ambiguous or unpublished
work. Report the retained evidence and any outstanding cleanup. Status and feedback
requests alone never trigger cleanup.

## Relationship to the other perspectives

- The `agentic-engineering` workflow determines whether feedback exposes a missing requirement, invariant, or architectural decision.
- The implementation-quality perspective helps evaluate implementation-level concerns and the quality of accepted repairs.
- The human-craft lens prevents mechanical reviewer appeasement, unsupported closure claims, unnecessary comments, and bloated fixes.
- This lifecycle ensures the resulting decisions and evidence are carried through the social and operational mechanics of a pull request.

## Source and adaptation

This lifecycle was independently authored by Luis Lobo.

The source contributes the two-mode status/review distinction, unresolved-thread triage, ACCEPT/REJECT classification, approval before edits, coherent review-driven changes, original-thread replies, separate thread and comment identifiers, verified zero-unresolved state, merge-readiness reporting, and optional fresh agent review. This adaptation adds owner-decision escalation, connector-first tool routing, authorization boundaries, an Unknown verdict for incomplete evidence, and conflict resolution with the anti-slop rules.

Luis Lobo distributes this lifecycle under the repository MIT License. See
[attribution.md](attribution.md).
