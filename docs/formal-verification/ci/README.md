# Retry verification in CI

The retry verification job runs the fixed and deliberately broken versions of the TLA+ model and Lean proof.

| Outcome | What the job requires |
| --- | --- |
| Fixed TLA+ model | TLC completes successfully and reports that it checked `AtMostOnce` |
| Broken TLA+ model | TLC reports the `AtMostOnce` violation and a retry state with two effects |
| Fixed Lean proof | Lean checks `at_most_once` without warnings or unexpected axioms |
| Broken Lean proof | Lean reports an unsolved goal in the `retry` case |

The job advances after each matching result and fails at the first mismatch. Its finite TLA+ model tracks the four results in order. The Lean theorem proves that a completed sequence contains the expected results. The abstract outcomes stand for the exit codes and diagnostics matched by [the runner](../../../scripts/check_retry_verification.py). Runner tests and the live CI job check that boundary.

## Reproduce the gate checks

From this directory, use the TLA+ tools 1.7.4 JAR and Lean 4.19.0.

~~~sh
verification_tmp=$(mktemp -d)
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$verification_tmp/tlc" -config CheckResults.cfg CheckResults.tla
lean CheckResults.lean
~~~

TLC 2.19 explored nine distinct states. Lean checked `CheckResults.completed_has_expected_outcomes` with the standard `propext` axiom.

Run each negative control separately. Both commands should exit with an error.

~~~sh
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$verification_tmp/tlc-broken" -config CheckResultsBroken.cfg CheckResults.tla
~~~

~~~sh
sed 's/decide (observed = expected)/decide (observed = expected ∨ (expected = .expectedRejection ∧ observed = .unexpectedFailure))/' CheckResults.lean > "$verification_tmp/CheckResultsBroken.lean"
lean "$verification_tmp/CheckResultsBroken.lean"
~~~

TLC reports that `OnlyExpectedResults` is violated at state three. The trace first accepts a passing result, then wrongly accepts an unrelated error during a negative control. Lean rejects the same change in the `expectedRejection.unexpectedFailure` case.
