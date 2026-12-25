--------------------------- MODULE Obligation ---------------------------
CONSTANT TrustLabels
VARIABLES planned, denied, deployed, accepted
vars == <<planned, denied, deployed, accepted>>
Init == /\ planned \in BOOLEAN /\ denied \in BOOLEAN
        /\ deployed \in BOOLEAN /\ accepted = FALSE
Next == /\ accepted' = (planned /\ ~deployed /\ (TrustLabels \/ ~denied))
        /\ UNCHANGED <<planned, denied, deployed>>
Consistent == accepted => (planned /\ ~denied /\ ~deployed)
=========================================================================
