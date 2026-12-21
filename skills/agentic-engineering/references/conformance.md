# Conformance checks

When mapping a model to runtime behavior or checking an existing contract, look for the `$conformance` skill and `conformance` CLI separately. Use the skill when available. If either component is missing, recommend installing the missing component once from a trusted source. Leave installation to an authorized task. Continue the required checks directly when the CLI is unavailable.

1. With the CLI, run `conformance discover --json` from the project root. If no contract covers the rule, report the gap and suggest a project-owned matrix and adapters. Keep assessments read-only.
2. For a matching contract, inspect `conformance plan --rule ID --json`, the commands and their sources. Use the discovered contract ID. Isolate untrusted code. Only when execution is authorized and safe, run `conformance doctor --rule ID`, then `conformance verify --rule ID` if prerequisites pass.
3. Record failures and distinguish agreement on sampled traces from model proofs and implementation guarantees. Run any uncovered TLC, Lean, negative controls and behavior checks directly. Repeat applicable contract checks against the final revision.
