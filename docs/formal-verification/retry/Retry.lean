inductive Phase where
  | ready
  | replyPending
  | done

structure State where
  phase : Phase
  receipt : Bool
  effects : Nat

def initial : State := ⟨.ready, false, 0⟩

inductive Step : State → State → Prop where
  | firstAttempt (n : Nat) : Step ⟨.ready, false, n⟩ ⟨.replyPending, true, n + 1⟩
  | retry (n : Nat) : Step ⟨.ready, true, n⟩ ⟨.replyPending, true, n⟩
  | loseReply (r : Bool) (n : Nat) : Step ⟨.replyPending, r, n⟩ ⟨.ready, r, n⟩
  | receiveReply (r : Bool) (n : Nat) : Step ⟨.replyPending, r, n⟩ ⟨.done, r, n⟩
  | wait (s : State) : Step s s

inductive Reachable : State → Prop where
  | start : Reachable initial
  | next {s t : State} : Reachable s → Step s t → Reachable t

def ReceiptMatchesEffects (s : State) : Prop :=
  s.effects = if s.receipt then 1 else 0

theorem step_preserves_receipt {s t : State}
    (step : Step s t) (prior : ReceiptMatchesEffects s) :
    ReceiptMatchesEffects t := by
  cases step <;> simp_all [ReceiptMatchesEffects]

theorem reachable_receipt {s : State} (path : Reachable s) :
    ReceiptMatchesEffects s := by
  induction path with
  | start => rfl
  | next _ step prior => exact step_preserves_receipt step prior

theorem at_most_once {s : State} (path : Reachable s) : s.effects ≤ 1 := by
  have receipt := reachable_receipt path
  unfold ReceiptMatchesEffects at receipt
  split at receipt <;> omega

#print axioms at_most_once
