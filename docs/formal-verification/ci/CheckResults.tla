--------------------------- MODULE CheckResults ----------------------------
EXTENDS Sequences, Naturals

CONSTANT AllowUnexpectedFailure
VARIABLES observed, rejected

vars == <<observed, rejected>>
Plan == <<"passed", "expectedRejection", "passed", "expectedRejection">>
Outcomes == {"passed", "expectedRejection", "unexpectedFailure"}

Init == /\ observed = <<>>
        /\ rejected = FALSE

Report(outcome) ==
    /\ ~rejected
    /\ Len(observed) < Len(Plan)
    /\ LET required == Plan[Len(observed) + 1]
       IN IF outcome = required \/
             (AllowUnexpectedFailure /\ required = "expectedRejection" /\ outcome = "unexpectedFailure")
          THEN /\ observed' = Append(observed, outcome)
               /\ UNCHANGED rejected
          ELSE /\ rejected' = TRUE
               /\ UNCHANGED observed

Done ==
    /\ (rejected \/ Len(observed) = Len(Plan))
    /\ UNCHANGED vars

Next == (\E outcome \in Outcomes : Report(outcome)) \/ Done
Spec == Init /\ [][Next]_vars

OnlyExpectedResults == observed = SubSeq(Plan, 1, Len(observed))
=============================================================================
