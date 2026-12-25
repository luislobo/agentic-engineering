# Conformance checks

## Keep the rule and its verification together

For changes to behavior, invariants, transitions or how a model maps to code, include the applicable Conformance contracts, matrices, expected cases, adapters, checker sources, regression tests, TLA+ specifications and Lean 4 proofs in the same PR as the implementation. Keep generated logs and results in CI artifacts.

1. Inspect the base-to-head diff. Map each affected rule to its contract ID, inputs, assumptions and distinguishing cases. Check shared dependencies and removals. Derive expectations independently of the implementation. For a fix, reproduce the failure before editing the code.
2. When coverage is missing, add the project-owned contract, matrix and adapters during authorized implementation. In a read-only assessment, report the gap and suggest the missing cases without editing files. Never substitute a sample contract.
3. Reuse unchanged sources only when they still cover the affected domain. Explain why in the PR with the ID and relevant cases. After the last implementation or verification edit, inspect the complete diff again and rerun the checks on the final head. Repeat after review fixes. Missing or stale required coverage blocks completion. A deferral needs explicit owner approval recording scope, rationale, risk and follow-up. It cannot bypass a required check.

## Challenge the specification

1. Choose an allowed outcome and a nearby forbidden one from the owner's requirement. Hold those expectations fixed. Check that the specification admits the success and excludes the fault even without the implementation. Reject impossible preconditions and rules that reject every input.
2. Weaken a decisive clause in an isolated copy. Require the named forbidden outcome to become possible and the independent example to fail. Then restore the clause and repeat with an implementation fault. Keep spec, model and implementation results separate. A timeout, parser error or unrelated failure leaves the check open. If the agreed intent must change, return to the owner before proving the revised rule.
3. List each material assumption, the caller or dependency responsible, and evidence or an explicit gap. Exercise the registered entry point. For example, a correct lease check cannot compensate for a caller that supplies yesterday's owner. Label each claim with its actual basis (example, bounded exploration, theorem, conditional correspondence or trust).
4. For high-assurance changes, plan independent review of both intent and implementation on the same final revision. Follow authorization rules. Record reviewer independence, commands, counterexamples and outstanding limits. After repairs refresh both reviews. If unavailable, mark independent review incomplete and identify the unreviewed risk. Never count a checker run as human acceptance.

Use the project's pinned tools first. When a project elects PDD Kit, use a supported backend only for its declared scope. For protocols, replay a real trace against the TLA+ model. Keep the required TLC, Lean and behavior checks. Report unsupported code as a tested or unverified boundary. Never install tools or configure other clients as part of assessment.

## Select and run checks

Look for the `$conformance` skill and `conformance` CLI separately. Use the skill when available. Recommend installing any missing component once from a trusted source. Leave installation to an authorized task. If the CLI is unavailable, run the required checks directly when authorized and report any remaining gaps.

- If the skill includes helpers, start with `python3 -B "$SKILL/scripts/preflight.py"` from the project root. Set `SKILL` to the Conformance skill directory. During read-only review, omit `--doctor` and inspect evidence without running project commands.
- From the project root, run `conformance discover --json`. When supported, preview `conformance affected --base BASE --json` with the PR base SHA and full history. Review unmapped paths, excluded files and removed coverage. With an older CLI, map the diff to contracts manually.
- Inspect `conformance plan --rule ID --json` and the command sources for each affected ID. Isolate untrusted code. Only with authorization and safe execution, run `conformance doctor --rule ID`, then `conformance verify --rule ID` if prerequisites pass.
- When the project requires strict engine details, check CLI support and inspect each selected engine's `detail_checks`. Pass `--strict-details` to verification and replay. Missing declarations block strict runs. Keep lasting checks in the contract. For independent review, repeat `--require-detail` with the actual engine and path, for example `'proof:/distinct/graph.safe>=1'`. CLI conditions add to the contract.
- Where the affected command is available, `--strict` checks coverage without execution. If the declaration, matrix and CSV are unchanged, include a separate `Conformance-Reuse: ID reason` line per affected ID in the head commit message. On a clean final checkout, `--verify` runs the gate and all selected contracts. Choose either `--strict` or `--verify`. Combining them is an error. Review the entire selection before authorizing that run.
- Run uncovered TLC, Lean, negative controls and behavior checks directly. Record the revision, commands, results and limits. Sample agreement alone cannot prove implementation correctness.

## Check the evidence

For a saved `affected --verify` report, run `python3 -B "$SKILL/scripts/validate_evidence.py" FILE --base BASE --head HEAD_SHA` from a clean checkout of the reviewed head. Repeat the reviewed exclusions exactly. For plain `verify` output, use the original selector instead. A plain report carries input hashes without a Git revision. Confirm the originating CI job and commit independently. A matching unsigned report cannot establish that execution occurred. Supply mandatory review flags independently. Compare detailed observations to raw outputs, including the expected counterexample for each fault. Fields outside the declared and requested checks remain unverified.

When a helper is unavailable, compare the full selection, inputs, revisions, actions and required results manually. Keep known missing or stale verification blocked. Use Unknown when required evidence cannot be inspected and no blocker is confirmed.
