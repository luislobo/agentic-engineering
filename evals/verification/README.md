# Evaluator evidence gate

A results record captures actions in order. The evaluator checks the most recent result for each action. A failed check cannot justify an edit. A later edit invalidates final verification until a new recheck. A legacy record cannot receive a verified acceptance.

| Event | Guard | Effect |
| --- | --- | --- |
| Check | Record is open | Set the latest pre-edit result to passed or failed |
| Edit | The latest pre-edit result passed | Mark the implementation edited and invalidate final evidence |
| Recheck | The record is open | Mark final evidence fresh if an edit has occurred |
| Accept | The record uses the current format and has a verified edit and fresh evidence | Accept the recorded outcome |

The model uses one abstract pre-edit check and a Boolean format flag. It treats each recheck as a successful test event. Only a recheck after an edit makes evidence fresh. For legacy records, the same check-to-edit order represents the observed prerequisite and edit, while acceptance still requires the current format. The Python tests verify multiple named checks, failed and unavailable results, rubric values, and malformed input.

## Reproduce

From this directory, use the TLA+ tools 1.7.4 JAR and Lean 4.19.0.

~~~sh
verification_tmp=$(mktemp -d)
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$verification_tmp/tlc" -config EvalEvidence.cfg EvalEvidence.tla
lean EvalEvidence.lean
~~~

TLC 2.19 explored 16 distinct states. Lean accepted `EvalEvidence.evidence_gate_safe` with the standard `propext` axiom.

Run each negative control separately. Each verifier should exit with an error.

~~~sh
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$verification_tmp/tlc-broken" -config EvalEvidenceBroken.cfg EvalEvidence.tla
~~~

~~~sh
sed 's/(verified : s.checkPassed = true)/(verified : s.checkPassed = false)/' EvalEvidence.lean > "$verification_tmp/EvalEvidenceBroken.lean"
lean "$verification_tmp/EvalEvidenceBroken.lean"
~~~

TLC reports `SuccessfulCheckBeforeEdit` at the third state. The trace starts with missing evidence, records a failed check, then admits the edit. With the corresponding change in Lean, the `edit` proof case has an unsolved goal.

Changing Recheck to mark evidence fresh before an edit gives a second negative control. TLC reports `FreshOnlyAfterEdit` after the baseline test. Lean rejects the corresponding change in the `recheck` proof case.
