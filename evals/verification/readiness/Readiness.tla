----------------------------- MODULE Readiness -----------------------------
CONSTANT IgnoreCheckFindings
VARIABLES state, evidence, threadFinding, checkFinding, verdict
vars == <<state, evidence, threadFinding, checkFinding, verdict>>
Init ==
    /\ state \in {"open", "closed", "merged", "draft"}
    /\ evidence \in {"current", "stale", "missing"}
    /\ threadFinding \in BOOLEAN
    /\ checkFinding \in BOOLEAN
    /\ verdict = "pending"
Report ==
    /\ verdict = "pending"
    /\ verdict' =
        IF state # "open" \/ threadFinding \/ (checkFinding /\ ~IgnoreCheckFindings)
        THEN "blocked"
        ELSE IF evidence = "current" THEN "ready" ELSE "unknown"
    /\ UNCHANGED <<state, evidence, threadFinding, checkFinding>>
Done == /\ verdict # "pending"
        /\ UNCHANGED vars
Spec == Init /\ [][Report \/ Done]_vars
ReadyRequiresCurrentClearOpen ==
    verdict = "ready" => (state = "open" /\ evidence = "current" /\ ~threadFinding /\ ~checkFinding)
=============================================================================
