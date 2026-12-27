---------------------------- MODULE Cleanup ----------------------------
EXTENDS Naturals
CONSTANT SkipVerification
VARIABLES phase, verified, eligible
vars == <<phase, verified, eligible>>
Init == /\ phase = 0 /\ verified = FALSE /\ eligible \in BOOLEAN
Confirm == /\ phase = 0 /\ phase' = 1 /\ UNCHANGED <<verified, eligible>>
Copy == /\ phase = 1 /\ phase' = 2 /\ UNCHANGED <<verified, eligible>>
Verify == /\ phase = 2 /\ phase' = 3 /\ verified' = TRUE /\ UNCHANGED eligible
Retire == /\ eligible /\ (phase = 3 \/ (SkipVerification /\ phase = 2))
          /\ phase' = 4 /\ UNCHANGED <<verified, eligible>>
DeleteBranch == /\ phase = 4 /\ phase' = 5 /\ UNCHANGED <<verified, eligible>>
Next == Confirm \/ Copy \/ Verify \/ Retire \/ DeleteBranch \/ UNCHANGED vars
Preserved == phase >= 4 => verified /\ eligible
========================================================================
