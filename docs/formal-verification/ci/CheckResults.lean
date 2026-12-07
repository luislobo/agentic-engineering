namespace CheckResults

inductive Outcome where
  | passed
  | expectedRejection
  | unexpectedFailure
  deriving DecidableEq

def outcomeAccepted (expected observed : Outcome) : Bool :=
  decide (observed = expected)

theorem match_requires_expected (check : outcomeAccepted expected observed = true) :
    observed = expected := by
  cases expected <;> cases observed <;> simp_all [outcomeAccepted]

inductive Completed : List Outcome → List Outcome → Prop where
  | done : Completed [] []
  | next (check : outcomeAccepted expected observed = true) (rest : Completed plan results) :
      Completed (expected :: plan) (observed :: results)

theorem completed_has_expected_outcomes (trace : Completed plan results) : results = plan := by
  induction trace with
  | done => rfl
  | next check _ prior => simp [match_requires_expected check, prior]

#print axioms completed_has_expected_outcomes

end CheckResults
