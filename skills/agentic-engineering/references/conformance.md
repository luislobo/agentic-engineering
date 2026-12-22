# Conformance checks

## Keep the rule and its verification together

For changes to behavior, invariants, transitions or how a model maps to code, include the applicable Conformance contracts, matrices, expected cases, adapters, checker sources, regression tests, TLA+ specifications and Lean 4 proofs in the same PR as the implementation. Keep generated logs and results in CI artifacts.

1. Inspect the base-to-head diff. Map each affected rule to its contract ID, inputs, assumptions and distinguishing cases. Check shared dependencies and removals. Derive expectations independently of the implementation. For a fix, reproduce the failure before editing the code.
2. When coverage is missing, add the project-owned contract, matrix and adapters during authorized implementation. In a read-only assessment, report the gap and suggest the missing cases without editing files. Never substitute a sample contract.
3. Reuse unchanged sources only when they still cover the affected domain. Explain why in the PR with the ID and relevant cases. After the last implementation or verification edit, inspect the complete diff again and rerun the checks on the final head. Repeat after review fixes. Missing or stale required coverage blocks completion. A deferral needs explicit owner approval recording scope, rationale, risk and follow-up. It cannot bypass a required check.

## Select and run checks

Look for the `$conformance` skill and `conformance` CLI separately. Use the skill when available. Recommend installing any missing component once from a trusted source. Leave installation to an authorized task. If the CLI is unavailable, run the required checks directly when authorized and report any remaining gaps.

- From the project root, run `conformance discover --json`. When supported, preview `conformance affected --base BASE --json` with the PR base SHA and full history. Review unmapped paths, excluded files and removed coverage. With an older CLI, map the diff to contracts manually.
- Inspect `conformance plan --rule ID --json` and the command sources for each affected ID. Isolate untrusted code. Only with authorization and safe execution, run `conformance doctor --rule ID`, then `conformance verify --rule ID` if prerequisites pass.
- Where the affected command is available, `--strict` checks coverage without execution. If the declaration, matrix and CSV are unchanged, include a separate `Conformance-Reuse: ID reason` line per affected ID in the head commit message. On a clean final checkout, `--verify` runs the gate and all selected contracts. Choose either `--strict` or `--verify`. Combining them is an error. Review the entire selection before authorizing that run.
- Run uncovered TLC, Lean, negative controls and behavior checks directly. Record the revision, commands, results and limits. Sample agreement alone cannot prove implementation correctness.
