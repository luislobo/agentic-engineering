# Checking Agentic Engineering

The [contract](../../../agentic.contract.json) exercises all 27 evaluation definitions
and the scaffold command. The matrix uses synthetic action traces to test the real
scorer. This catches ordering and evidence mistakes that validating the case file
alone cannot detect. It leaves live agent behavior and rubric quality to the
[behavioral evaluation](../../../docs/EVALUATION.md).

From the repository root, put Python 3.10+, Java 11+ and Lean 4.19.0 on PATH.
Set TLA2TOOLS_JAR to the pinned TLA+ tools 1.7.4 JAR. The
[quality workflow](../../../.github/workflows/quality.yml) pins the CLI and tool downloads.
Review the plan and commands first.

~~~sh
conformance plan --rule agentic.engineering --json
conformance doctor --rule agentic.engineering
out=$(mktemp -d)
conformance verify --rule agentic.engineering --strict-details --json > "$out/verify.json"
conformance report "$out/verify.json" --rule agentic.engineering --strict-details
python3 -B evals/verification/workflow/check_receipt.py "$out/verify.json"
conformance verify --rule agentic.engineering --strict-details --compare "$out/verify.json"
~~~

## What the order test means

The crossing fixture records ten stages as thirteen successful actions. Modeling and
the TLC challenge precede the Lean proof. Mapping and the red regression precede
the edit. Repeating a stage invalidates its successors. Rework invalidates
verification, origin assessment and review. Origin
assessment may record a local reproduction with unsigned output. The lifecycle
model checks the early-proof shortcut and Lean checks its Boolean guard. The
obligation model checks that a refusal overrides recorded success. Neither proves
a prose classifier complete or establishes that a review actually happened.

## Post-merge cleanup

The post-merge-cleanup traces exercise the scorer against the independent policy.
The trace must show successful file and commit checks across task checkouts
before retirement and before claiming completion. Checks can precede the archive
step of a single cleanup invocation. A task record, file or implementation edit
invalidates both checks. Branch deletion requires successful retirement, so a
later edit in a retained checkout requires fresh checks before completion without
requiring a second retirement. The model treats the checks as part of eligibility.
It does not inspect Git contents or decide which changes belong to the task.
The state machine starts with an eligible or held task, confirms merge and checks,
copies evidence, verifies it, retires the checkout and finally deletes the local
branch. A held task can stop before retirement. TLC explores ten states. The fault
jumps from copy to retirement. Weakening Preserved to require only eligibility lets
the same fault pass. Lean checks the retirement guard for all Boolean inputs.

The model assumes truthful checks and stable eligibility. It does not prove host
identity, filesystem durability or exclusion of concurrent writers. Real Git fixtures
in tests/test_post_merge.py exercise the helper, including corrupted copies, refused
deletion, the primary checkout and a repeat after success.

## Strict engine details

Use the pinned Conformance revision or a compatible runner with `--strict-details`.
Each check name maps to one literal key under its engine's `details`.
For instance, `proof:/Readiness.tlc==96` checks the integer state count.
The policy engine records eight boolean clause matches. Proof records one completed state count and Lean audit per model. Mutation records the
failing state facts, matched Lean diagnostics, missing invariant error and
effects of changes to temporary copies. A `passed` verdict in a mutation
means the faulty scorer incorrectly accepted the designated negative case.

CI requires declarations on all three engines and replays each altered value
through `conformance report`. Each edit must fail at the named check. Missing
tools or stale input hashes cannot substitute for the expected failure.
Receipts are unsigned. Confirm the run and revision independently. Strict
mode checks the declared facts and cannot establish completeness of the
policy or model.

## What is checked

- Each matrix row specifies the case, action trace, fixture condition and expected
  verdict or file effect. A dash means empty or default. An exclamation mark
  prefixes a failed attempt. The runtime adapter uses recorded responses and
  calls the scorer with human rubric scoring disabled. The policy adapter
  evaluates these finite traces independently of the evaluator and case file.
  A passing negative row means the evaluator rejected the supplied trace.
- The scaffold runs in a temporary directory. The cases exercise creation,
  draft preservation, repeated invocation and dry runs. The unit suite injects
  a competing writer immediately before the exclusive create.
- The policy check guards selected instruction text against accidental removal.
  It cannot determine the meaning of arbitrary prose. Review wording changes
  alongside the matched clauses and behavioral cases.
- TLC explores 16 evaluator states, 96 readiness states, 4 scaffold states,
  9 obligation states, 11 lifecycle states, 10 cleanup states, 17 evidence origin states and
  12 workflow states. Lean checks the corresponding abstract properties with
  exact axiom reports. Only the evaluator and readiness proofs use propext.
  The workflow model abstracts a single repair. An approved edit invalidates
  inspection, verification and reply. Resolution requires a current reply and
  successful checks. Reuse can start with an inspection. The model omits the
  provider, Git and the actual contents of replies.
- Each model has a specific failing TLC and Lean control. A separate control removes an invariant and requires the driver to detect the missing TLC coverage. Additional controls
  change temporary copies of the scorer, action constraints, scaffold and skill.
  They must reproduce the expected wrong verdict, overwrite or missing clause.
  An exception or tool failure fails the run.

CI checks the exact head and saves its revision, plan, tools, report and verification
results. PRs include a Git impact preview. The CI gate rejects lost checks, dropped
inputs, missing reuse reasons and unmapped workflow or Agentic Engineering skill files.
Inspect other unmapped paths separately. For unchanged specifications, include
a head commit trailer of the form `Conformance-Reuse: agentic.engineering reason`.
Keep contract sources with the change. Rerun after edits. Revert the change
and its verification sources together if behavior regresses.
