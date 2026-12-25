# From an obligation to a regression

## Choose the observation first

Give each obligation a stable ID. Write the relevant inputs, expected effect, forbidden effect and assumptions before inspecting implementation output. Distinguish the fact the owner cares about from the value the system caches. Use an independent oracle for the expected result.

For a crossing with one slot, let the harness report physical occupancy. The controller receives delayed messages. A stale departure for vehicle 1 must preserve the record of vehicle 2. A matching departure for 2 after it leaves must clear the record and allow progress. A controller that never advances would satisfy a safety-only check.

## Model the boundary

Draw the initial state, actor, event identity, guard, update and failure path. Include delays, retries and recovery where relevant. For stateless behavior use input, decision and output. Reuse an existing model only after matching its domain, preconditions and observable effects. Compare alternatives on the same traces.

Translate the transitions to TLA+. Separate safety invariants, positive effects and eventual service. State any fairness assumption and which actor must provide it. Choose bounds that admit the fault, such as two identities and one duplicate notice. Check reachable examples and TLC completion, enabled invariants and counterexample states.

## Challenge before proving

1. Run the intended rule and preserve a valid path. Require a deliberately faulty transition to violate the named rule. Save the shortest useful trace.
2. Hold that fault fixed and weaken just the decisive clause in an isolated copy. Checking recorded instead of physical occupancy lets the unsafe green pass. The independent example must still reject the unsafe behavior. Restore the original and rerun.
3. Check whether refusing every request or staying all red passes. Add a positive effect or a progress obligation where that conflicts with intent. Stop on an impossible witness, unrelated diagnostic or unfinished search.

Use direct project tools by default. A project may use PDD Kit for planning or as a pinned runner on a supported backend. Two wrappers around TLC provide one model check. Keep Lean and runtime evidence separate.

## Prove and connect

In Lean 4 state a preservation or effect theorem over the intended domain. Check the initial case and every relevant transition for an inductive invariant. A lemma about just one handler supports only that handler. Inspect dependencies with `#print axioms`. Reject placeholders and unreviewed axioms. Break one relevant guard and require the fixed theorem to fail for the expected case.

Map model events to concrete entry points, IDs and observed fields. Identify the first illegal step separately from the later visible damage. Keep a complete good trace to catch truncation and a bad trace to check diagnosis. Link the obligation to the contract ID, expected cases, model configuration, theorem and regression. Reproduce the bug before repair. Rerun on the final revision, including the negative controls.

Evidence that two implementations agree on sampled inputs has finite scope. State what the proof assumes about adapters, external services and physical sensors. A signed receipt adds information about origin without extending a theorem.
