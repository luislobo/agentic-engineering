---- MODULE Scaffold ----
VARIABLES file, phase, draftCreated

Init ==
    /\ file = "absent"
    /\ phase = "start"
    /\ draftCreated = FALSE

ObserveMissing ==
    /\ phase = "start"
    /\ file = "absent"
    /\ phase' = "observed"
    /\ UNCHANGED <<file, draftCreated>>

ExternalCreate ==
    /\ file = "absent"
    /\ file' = "draft"
    /\ draftCreated' = TRUE
    /\ UNCHANGED phase

CreateExclusively ==
    /\ phase # "done"
    /\ file' = IF file = "absent" THEN "template" ELSE file
    /\ phase' = "done"
    /\ UNCHANGED draftCreated

OverwriteAfterObservation ==
    /\ phase = "observed"
    /\ file' = "template"
    /\ phase' = "done"
    /\ UNCHANGED draftCreated

Idle == UNCHANGED <<file, phase, draftCreated>>

Next == ExternalCreate \/ CreateExclusively \/ Idle
LegacyNext == ExternalCreate \/ ObserveMissing \/ OverwriteAfterObservation \/ Idle

DraftPreserved == draftCreated => file = "draft"
====
