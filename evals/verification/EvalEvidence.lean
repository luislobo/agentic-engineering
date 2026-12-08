namespace EvalEvidence

structure State where
  legacy : Bool
  checkPassed : Bool := false
  edited : Bool := false
  fresh : Bool := false
  accepted : Bool := false
  badEdit : Bool := false

def Safe (s : State) : Prop :=
  s.badEdit = false ∧
    (s.fresh = true → s.edited = true) ∧
    (s.accepted = true → s.legacy = false ∧ s.edited = true ∧ s.fresh = true)

inductive Step : State → State → Prop where
  | check (s : State) (openRecord : s.accepted = false) (result : Bool) :
      Step s { s with checkPassed := result }
  | edit (s : State) (verified : s.checkPassed = true) :
      Step s { s with edited := true, fresh := false, accepted := false, badEdit := s.badEdit || !s.checkPassed }
  | recheck (s : State) (openRecord : s.accepted = false) :
      Step s { s with fresh := s.edited }
  | accept (s : State) (current : s.legacy = false) (edited : s.edited = true)
      (fresh : s.fresh = true) :
      Step s { s with accepted := true }

theorem step_preserves {s t : State} (prior : Safe s) (step : Step s t) : Safe t := by
  cases step with
  | check _ result => simpa [Safe] using prior
  | edit verified => simp [Safe, verified, prior.1]
  | recheck openRecord => simp [Safe, openRecord, prior.1]
  | accept current edited fresh => simp [Safe, current, edited, fresh, prior.1]

inductive Reachable : State → Prop where
  | start (legacy : Bool) : Reachable { legacy := legacy }
  | next {s t : State} : Reachable s → Step s t → Reachable t

theorem evidence_gate_safe {s : State} (path : Reachable s) : Safe s := by
  induction path with
  | start => simp [Safe]
  | next _ step prior => exact step_preserves prior step

#print axioms evidence_gate_safe

end EvalEvidence
