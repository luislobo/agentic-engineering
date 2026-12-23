# Checking Agentic Engineering

The [contract](../../../agentic.contract.json) exercises all 25 evaluation definitions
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
conformance verify --rule agentic.engineering --json > "$out/verify.json"
conformance report "$out/verify.json" --rule agentic.engineering
conformance verify --rule agentic.engineering --compare "$out/verify.json"
~~~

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
- TLC explores 16 evaluator states, 96 readiness states, 4 scaffold states and
  12 workflow states. Lean checks the corresponding abstract properties with
  exact axiom reports. Only the evaluator and readiness proofs use propext.
  The workflow model abstracts a single repair. An approved edit invalidates
  inspection, verification and reply. Resolution requires a current reply and
  successful checks. Reuse can start with an inspection. The model omits the
  provider, Git and the actual contents of replies.
- Each model has a specific failing TLC and Lean control. A separate control removes an invariant and requires the driver to detect the missing TLC coverage. Five more controls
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
