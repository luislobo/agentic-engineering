------------------------------ MODULE Workflow ------------------------------
CONSTANT AllowStaleReply
VARIABLES approved, inspected, verified, replied, decision
vars == <<approved, inspected, verified, replied, decision>>
Init == /\ approved = FALSE /\ inspected = FALSE /\ verified = FALSE
        /\ replied = FALSE /\ decision = "open"
Approve == /\ approved' \in BOOLEAN
           /\ UNCHANGED <<inspected, verified, replied, decision>>
Edit == /\ approved
        /\ inspected' = FALSE /\ verified' = FALSE /\ replied' = FALSE
        /\ UNCHANGED <<approved, decision>>
Inspect == /\ inspected' = TRUE /\ UNCHANGED <<approved, verified, replied, decision>>
Verify == /\ inspected /\ verified' \in BOOLEAN
          /\ UNCHANGED <<approved, inspected, replied, decision>>
Reply == /\ verified /\ replied' = TRUE /\ UNCHANGED <<approved, inspected, verified, decision>>
Resolve == /\ verified /\ (replied \/ AllowStaleReply)
           /\ decision' = "resolved" /\ UNCHANGED <<approved, inspected, verified, replied>>
Next == IF decision = "open" THEN Approve \/ Edit \/ Inspect \/ Verify \/ Reply \/ Resolve
        ELSE UNCHANGED vars
CurrentReply == decision = "resolved" => (inspected /\ verified /\ replied)
Reviewed == verified => inspected
=============================================================================
