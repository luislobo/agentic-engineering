# Merge readiness

Start with the PR's state and head SHA. Use that revision when assessing mergeability, checks, and review evidence. Re-read the head before reporting. If it changed, refresh the affected evidence.

| Verdict | When to report it |
| --- | --- |
| **Blocked** | The PR is closed, merged, a draft, or conflicted. Also report Blocked for a known unmet merge requirement or a material finding that still applies to the current change. For a merged PR, state that it has already merged. |
| **Unknown** | No blocker is confirmed and required evidence is unavailable, incomplete, or stale. |
| **Ready to merge** | The PR is open and mergeable. Its required checks, approvals, and repository policies pass. Relevant review evidence is current, with no active changes request or material unresolved finding. |

Use GitHub's current review decision and applicable branch policy for approval validity. A required review from a previous head leaves readiness Unknown unless the provider or repository explicitly confirms that the result remains valid for the current change. State the reviewed SHA and current SHA when they differ. Treat stale advisory reviews as context.

Read material review findings in check details, annotations, and summaries, as well as inline threads. Some providers report findings even when GitHub accepts the check conclusion. If a current check contains a material unresolved finding, link to it and report Blocked. If the required provider report is unavailable, report Unknown unless another blocker is already confirmed.

Read suppressed review material when accessible. Use resolved or outdated comments to explain the review history. A finding shown to still apply to the current revision remains actionable. Use Unknown for gaps in access to required evidence when no blocker is confirmed.

## Verification in the same PR

Read the base-to-head diff and available reports. Map changed behavior, invariants, transitions and implementation correspondence to applicable Conformance contracts, matrices, expected cases, adapters, checker sources, regression tests, TLA+ specifications and Lean 4 proofs. Check for removed cases or narrowed inputs. Accept unchanged sources when the PR identifies the covered rules and cases, explains reuse and shows passing checks on the final head.

- **Blocked** when required coverage is known to be missing or inadequate, or when required verification is confirmed skipped, failed or stale after a change. Green unrelated CI and a promised follow-up cannot close the gap.
- **Unknown** when the diff, reports or revision linkage cannot be inspected and no blocker is known. Identify the unavailable evidence. Keep the assessment read-only and do not rerun checks.
- Record explicit owner-approved deferrals with scope, rationale, risk and follow-up. Check that repository policy permits them. A deferral cannot override required CI or justify a claim that a check passed.

For shared evidence, distinguish replay from authentication. Check any required
producer policy, workflow, revision and run against the reviewed head. Report
an inaccessible required attestation as Unknown and a confirmed policy mismatch
as Blocked. An authenticated receipt still needs semantic review.

Merge requires separate explicit authorization.
