------------------------------ MODULE Origin ------------------------------
CONSTANT SkipReplay
VARIABLES authenticated, expectedRun, intact, replayed, accepted
vars == <<authenticated, expectedRun, intact, replayed, accepted>>
Init == /\ authenticated \in BOOLEAN /\ expectedRun \in BOOLEAN
        /\ intact \in BOOLEAN /\ replayed \in BOOLEAN /\ accepted = FALSE
Next == /\ accepted' = (authenticated /\ expectedRun /\ intact /\ (SkipReplay \/ replayed))
        /\ UNCHANGED <<authenticated, expectedRun, intact, replayed>>
Complete == accepted => (authenticated /\ expectedRun /\ intact /\ replayed)
============================================================================
