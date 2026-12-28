---
name: agentic-engineering
description: Design and deliver nontrivial software systems with coding agents through risk-scaled research, explicit decisions, independent alternatives, differential analysis, keeper implementation, adversarial validation, and staged rollout. Use for greenfield systems, major subsystems, consequential architecture or failure-semantics choices, or underspecified product goals, especially when work is distributed, concurrent, security-sensitive, data-critical, or operationally risky. Use reliable-ai-coding instead for ordinary features, bugs, bounded refactors, prompt or context work, and local automation unless this workflow is explicitly requested.
---

# Agentic Engineering

Work vertically from outcomes through behavior, architecture, code, validation, and operations. Keep the responsible human as the author of intent and acceptor of residual risk.

## Non-negotiable gates

1. **Authorization:** Do not deploy, mutate production, publish, merge, or make irreversible changes without explicit permission for that action. Treat assessment-only requests as read-only.
2. **Outcome:** Do not recommend a keeper architecture until success measures, non-goals, load-bearing guarantees, constraints, and unresolved owner decisions are explicit enough to reject at least one plausible design.
3. **Evidence:** Do not claim completion, safety, performance, reliability, or readiness beyond the evidence produced. Use **Unknown** when access or coverage is insufficient.
4. **Formal verification.** Every implementation change under this skill requires a state machine, a TLA+ model checked with TLC, and a property checked in Lean 4. Scale their scope to the changed behavior in every risk mode.
5. **Same PR.** Include applicable Conformance contracts, matrices, cases, adapters, regression tests, TLA+ specifications and Lean 4 proofs with the behavior they verify in the same PR. Justify reuse and rerun on the final head. Missing or stale required coverage blocks completion. Deferral requires explicit owner approval.

Preserve repository instructions and unrelated user changes. Surface consequential decisions; make reversible local choices without ceremony. Never silently strengthen or weaken a requirement.

## Select the risk mode

Read [risk-modes.md](references/risk-modes.md), then choose:

| Mode | Use when | Expected ceremony |
| --- | --- | --- |
| `lean` | Narrow, reversible, well-understood change | Brief contract, one approach, focused tests; keep artifacts in the task unless requested |
| `standard` | Meaningful feature or subsystem with real tradeoffs | Explicit invariants, alternatives, decision record, keeper plan, adversarial review |
| `high-assurance` | Security-, data-, concurrency-, migration-, or operations-critical work | Independent alternatives, failure matrix, fault-oriented validation, rollback and operational rehearsal |

Keep the process proportional to the decision.

## Start

1. Inspect instructions, architecture, tests and operating constraints. Record each checkout’s starting revision and existing changes.
2. Restate the human-authored outcome, success measures, constraints, non-goals, unknowns, and current authorization.
3. Select the risk mode and identify which decisions could materially change behavior or operations.
4. Use the existing documentation convention. Ask before adding durable process files to an established repository unless requested. For a new project, optionally scaffold `.engineering/` with `scripts/scaffold_engineering.py`; read [artifact-guide.md](references/artifact-guide.md) before filling it.

## Execute one behavior change

Follow dependencies, revisit decisions as evidence changes and scope checks to the affected boundary. Documentation, evidence collection and verification artifacts themselves need no recursive models.

### 1. Define the outcome

Identify the owner, measurable success, constraints, unacceptable failures and non-goals. Research only facts that could change a decision. Capture uncertainty around scale, costs, recovery, compatibility or operations when consequential.

### 2. Specify distinguishing examples

Before coding, assign a rule ID. For acceptance, describe a success and nearby forbidden case from the owner's perspective. Specify triggers, observable effects and counts, evidence sources and assumption owners. Compare designs against these fixed examples. Clarify intent changes with the owner.

### 3. Model the behavior

Use the [modeling guide](references/modeling.md) or the equivalent `$formal-verification` skill. Record initial state, events, identity, guards, effects, failure and recovery. For a stateless boundary model input, execution and output. Separate safety, required effects and progress. Record coverage when reusing a model.

Choose the simplest adequate design. Justify complexity by specific risks or constraints. In standard and high assurance, use [differential analysis](references/differential-analysis.md) to compare outcomes, costs and unknowns on the same examples. Plan independent review of intent and implementation for high assurance.

### 4. Challenge the specification

Translate the transitions to TLA+ and run TLC with explicit bounds. Keep the passing witness and the counterexample for a deliberate fault. [Challenge the specification](references/conformance.md#challenge-the-specification) by weakening one clause in isolation and checking that the forbidden outcome can escape. Restore it before proceeding. Check for vacuous success.

### 5. Prove the critical property

Use the pinned Lean 4 toolchain. State the assumptions, check the theorem and audit its axioms. Reject placeholders. Require the unchanged theorem to fail against a relevant broken rule. Explain which model behaviors remain outside the theorem.

### 6. Connect the rule to executable checks

Follow [Conformance checks](references/conformance.md) for contract assessments and implementation. Map the rule to its matrix, inputs, adapters, actual entry point, expected observations and regression. Prefer existing tools. Recommend missing helpers and run the underlying checks directly when possible.

Stop the affected implementation change if its state machine, TLC check, specification challenge, Lean proof or required behavior test cannot be completed. Report the specific blocker.

### 7. Implement with a failing example

Require a failing regression on unchanged code for bugs. If exact reproduction is infeasible, test the closest case and explain the gap. For new behavior first exercise the missing effect. Make the smallest compatible change, run focused tests and use `$implementation-quality` to check design and tests against the contract.

### 8. Verify the final revision

Compare the complete diff with the model. Rerun TLC, Lean, specification and code mutations, Conformance and mapped tests after the last edit. Include commands, versions, bounds, assumptions and counterexamples.

Test the complete path from actual entry point to observable outcome under realistic, authorized conditions. Keep narrow checks focused. Replay ordered traces and test failure, retry, concurrency, restart, recovery and rollback as risk warrants. Compare expected and observed business effect counts per operation, including duplicates and unwanted effects. Identify assumptions, simulations and gaps.

Consult [craft checks](references/human-craft-and-anti-slop.md) when assessing generated work, review burden or unsupported claims.

### 9. Authenticate shared evidence

Identify the producer, exact revision, scope and run. Distinguish a local run, replayed unsigned evidence and a verified attestation. When policy requires authentication, independently verify identity, expected revision and run, artifact contents and strict replay. Missing required evidence blocks acceptance. Local reproduction remains useful without signing.

### 10. Review and deliver

For high assurance seek independent review of intent and implementation on the final head. Require any selected subagent reviewer to challenge acceptance, complexity and evidence for the complete path. Report missing review. Use [PR feedback closure](references/pr-feedback-closure.md) for delivery. Keep readiness read-only and obtain approval for feedback dispositions. After edits repeat affected checks, origin assessment and review. Merge and rollout each require authority.

Define monitoring, abort signals, rollback and ownership. Ensure the owner can explain the invariants, tradeoffs, failure behavior, evidence and residual risk.

Run the [post-merge cleanup](references/post-merge.md) automatically after each confirmed merge in authorized delivery. Verify evidence first. Retire only eligible task worktrees and branches. Report holds and archive paths. Status and readiness checks stay read-only.

## Completion

[Verify task delivery](references/post-merge.md) across all checkouts before cleanup and after the last write. Check uncommitted files and unpushed commits. Report gaps instead of claiming completion.

Confirm:

- the outcome gate passed and unresolved owner decisions are visible;
- consequential choices have evidence or an explicit rationale;
- the keeper matches the matured behavior rather than a favored prototype;
- relevant validation passed and unsupported claims are absent;
- the final implementation matches the state machine, and the PR records current TLC, Lean 4, applicable Conformance and mapped test results, including after review fixes.
- rollout, rollback, observability, and ownership match the selected risk mode;
- no mutation exceeded current authorization.

Communicate decisions, rejected alternatives, evidence, unknowns, and residual risk concisely. Do not narrate routine work as ceremony.

## Attribution

This workflow integrates independently developed and adapted perspectives. See [attribution.md](references/attribution.md) and the repository third-party notices.
