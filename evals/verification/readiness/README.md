# PR readiness model

The model checks the decision boundary shared by the two PR skills. An open PR with current required evidence and no confirmed material finding may be Ready. Closed, merged, or draft states and confirmed findings block it. A stale or missing required review gives Unknown when there is no confirmed blocker. The model treats the other required gates as satisfied. It classifies provider findings after the workflow has determined whether they materially apply.

Run from this directory with TLA+ tools 1.7.4 and Lean 4.19.0.

~~~sh
ready_tmp=$(mktemp -d)
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$ready_tmp/fixed" -config Readiness.cfg Readiness.tla
lean -DwarningAsError=true Readiness.lean
~~~

TLC explored 96 distinct states. Lean checked the Ready condition with its standard _propext_ axiom.

Run the two negative controls separately.

~~~sh
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -metadir "$ready_tmp/broken" -config ReadinessBroken.cfg Readiness.tla
sed 's/|| checkFinding then/then/' Readiness.lean > "$ready_tmp/ReadinessBroken.lean"
lean "$ready_tmp/ReadinessBroken.lean"
~~~

Ignoring findings that appear only in check output produces a TLC counterexample at the report step and leaves an unsolved Lean goal. The evaluation fixtures in [cases.json](../../cases.json) cover the same distinction in the agents' verdicts.
