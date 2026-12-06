------------------------------- MODULE Retry -------------------------------
EXTENDS Naturals

CONSTANT BlindRetry
VARIABLES phase, receipt, effects

vars == <<phase, receipt, effects>>

Init ==
    /\ phase = "ready"
    /\ receipt = FALSE
    /\ effects = 0

FirstAttempt ==
    /\ phase = "ready"
    /\ ~receipt
    /\ phase' = "replyPending"
    /\ receipt' = TRUE
    /\ effects' = effects + 1

Retry ==
    /\ phase = "ready"
    /\ receipt
    /\ (BlindRetry => effects < 2)
    /\ phase' = "replyPending"
    /\ UNCHANGED receipt
    /\ effects' = IF BlindRetry THEN effects + 1 ELSE effects

LoseReply ==
    /\ phase = "replyPending"
    /\ phase' = "ready"
    /\ UNCHANGED <<receipt, effects>>

ReceiveReply ==
    /\ phase = "replyPending"
    /\ phase' = "done"
    /\ UNCHANGED <<receipt, effects>>

StayDone ==
    /\ phase = "done"
    /\ UNCHANGED vars

Next == FirstAttempt \/ Retry \/ LoseReply \/ ReceiveReply \/ StayDone
Spec == Init /\ [][Next]_vars

AtMostOnce == effects <= 1
=============================================================================
