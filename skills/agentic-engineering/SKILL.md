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

Scale down when ceremony costs more than the decision it protects. A small change must not inherit a system-design process merely because this skill is active.

## Start

1. Inspect the repository, tests, architecture, operational constraints, and applicable instructions.
2. Restate the human-authored outcome, success measures, constraints, non-goals, unknowns, and current authorization.
3. Select the risk mode and identify which decisions could materially change behavior or operations.
4. Use the existing documentation convention. Ask before adding durable process files to an established repository unless requested. For a new project, optionally scaffold `.engineering/` with `scripts/scaffold_engineering.py`; read [artifact-guide.md](references/artifact-guide.md) before filling it.

## Execute

### 1. Establish the outcome contract

Turn vague goals such as “highly available” or “exactly once” into observable guarantees. Resolve load, sensitivity, availability, durability, recovery, compatibility, tenancy, compliance, deployment, and cost only to the degree that they can change the solution. Investigate safe sources first; ask the owner when a material choice lacks a safe reversible default.

### 2. Research decision-changing facts

Research across product, code, data, dependency, infrastructure, security, and operations layers. Prefer authoritative sources, repository evidence, prototypes, tests, benchmarks, and fault injection over taste. Record assumptions whose reversal would change the design.

### 3. Specify behavior before structure

Define invariants, state transitions, boundaries, error behavior, idempotency, concurrency semantics, compatibility, observability, recovery, and rollback. Trace goals to evidence that could falsify them.

Complete these steps before changing implementation.

1. Define or update the state machine for the affected behavior. Include inputs, states, events, guards, outcomes, and failure paths. For stateless code, model input, execution, and output. Reuse existing models and proofs when they cover the changed boundary. Record that coverage for behavior-preserving refactors.
2. Model the transitions and guarantees in TLA+. Run TLC with explicit bounds and a meaningful negative control that violates the intended invariant. Preserve the counterexample.
3. Prove a property of the changed state machine or boundary in Lean 4. Use the repository's pinned toolchain when available. Check the proof, make its assumptions explicit, reject placeholders and unreviewed axioms, and verify that a relevant broken rule fails the check.
4. Map the transitions and properties to observable implementation tests. For a bug fix, reproduce the defect with a failing behavior test on the unchanged implementation.

Use the repository's conventions for storing the models, proofs, and evidence. Stop the affected implementation change and report the blocker if its state machine, TLC check, Lean proof, or required behavior test cannot be completed. Documentation-only work, evidence collection, and verification artifacts themselves do not require separate models.

For implementation changes and project contract assessments, follow [Conformance checks](references/conformance.md). Use installed components and recommend any missing ones without blocking direct checks.

[Challenge the specification](references/conformance.md#challenge-the-specification) before coding. Plan independent review for high-assurance changes.

### 4. Create useful alternatives

For `standard` and `high-assurance` work, create alternatives that differ on consequential decisions rather than naming or framework preference. Keep the outcome contract fixed. Use independent agents only when their expected information gain justifies the cost.

### 5. Perform differential analysis

For underspecified or consequential alternatives, read [differential-analysis.md](references/differential-analysis.md). Compare observable behavior first: accepted input, state, output, failure, recovery, operations, and cost. Convert unexplained divergences into requirements, experiments, or owner decisions.

### 6. Build the keeper

Build cleanly from the matured contract rather than gradually renaming a prototype. Make the minimum effective change, preserve repository vocabulary and compatibility, implement reviewable increments, and validate each increment.

When application code, refactoring, test design, or local architecture needs added scrutiny, invoke `$implementation-quality` when installed. Its heuristics remain subordinate to explicit behavior, safety, repository rules, language idioms, compatibility, and measured evidence.

### 7. Validate adversarially

Select tests and experiments proportional to the risks: unit, integration, contract, end-to-end, migration, property, fuzz, concurrency, soak, security, performance, restart, rollback, recovery, or degraded mode. Try to falsify the design. Fix critical findings or record the accepted residual risk and owner.

Before handoff, reconcile the state machine with the final implementation. Rerun TLC, the Lean proof, the negative controls, and the mapped behavior tests. Record the revision, commands, tool versions, model bounds, assumptions, and results. Use runtime tests to verify implementation, provider, and deployment behavior. The formal checks establish properties of the model.

Read [human-craft-and-anti-slop.md](references/human-craft-and-anti-slop.md) only when evaluating or repairing generated-code quality, repository voice, unsupported claims, reviewer burden, or needless abstraction.

### 8. Close and hand off

For PR feedback or delivery, read [pr-feedback-closure.md](references/pr-feedback-closure.md) or invoke `$pr-feedback-closure`. Keep readiness read-only, obtain approval for feedback dispositions before edits, and require separate merge authorization.

Stage rollout to limit blast radius. Define monitoring, abort signals, rollback, and ownership. Ensure a responsible human can explain the invariants, major tradeoffs, failure behavior, evidence, and residual risk.

## Completion

Before calling work complete, confirm:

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
