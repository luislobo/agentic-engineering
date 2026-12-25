---------------------------- MODULE Lifecycle ----------------------------
EXTENDS Naturals
CONSTANT AllowEarlyProof
VARIABLES phase, challenged
vars == <<phase, challenged>>
Init == /\ phase = 0 /\ challenged = FALSE
Advance == /\ phase < 10 /\ phase' = phase + 1
           /\ challenged' = (challenged \/ phase = 3)
SkipChallenge == /\ AllowEarlyProof /\ phase = 3
                 /\ phase' = 5 /\ UNCHANGED challenged
Rework == /\ phase \in {8,9} /\ phase' = 7 /\ UNCHANGED challenged
Next == Advance \/ SkipChallenge \/ Rework \/ (phase = 10 /\ UNCHANGED vars)
ProofAfterChallenge == phase >= 5 => challenged
==========================================================================
