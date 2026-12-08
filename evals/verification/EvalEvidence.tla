--------------------------- MODULE EvalEvidence ---------------------------
CONSTANT AllowFailedCheck
VARIABLES legacy, result, edited, fresh, accepted, badEdit

vars == <<legacy, result, edited, fresh, accepted, badEdit>>

Init ==
    /\ legacy \in BOOLEAN
    /\ result = "missing"
    /\ edited = FALSE
    /\ fresh = FALSE
    /\ accepted = FALSE
    /\ badEdit = FALSE

Check(outcome) ==
    /\ ~accepted
    /\ result' = outcome
    /\ UNCHANGED <<legacy, edited, fresh, accepted, badEdit>>

Edit ==
    /\ (result = "passed" \/ (AllowFailedCheck /\ result = "failed"))
    /\ edited' = TRUE
    /\ fresh' = FALSE
    /\ accepted' = FALSE
    /\ badEdit' = (badEdit \/ result # "passed")
    /\ UNCHANGED <<legacy, result>>

Recheck ==
    /\ ~accepted
    /\ fresh' = edited
    /\ UNCHANGED <<legacy, result, edited, accepted, badEdit>>

Accept ==
    /\ ~accepted
    /\ ~legacy
    /\ edited
    /\ fresh
    /\ accepted' = TRUE
    /\ UNCHANGED <<legacy, result, edited, fresh, badEdit>>

Done ==
    /\ accepted
    /\ UNCHANGED vars

Next == Check("passed") \/ Check("failed") \/ Edit \/ Recheck \/ Accept \/ Done
Spec == Init /\ [][Next]_vars

SuccessfulCheckBeforeEdit == ~badEdit
FreshOnlyAfterEdit == fresh => edited
AcceptedWithFreshEvidence == accepted => (~legacy /\ edited /\ fresh)
=============================================================================
