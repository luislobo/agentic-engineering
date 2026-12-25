namespace Lifecycle

def mayProve (modeled checked challenged : Bool) : Bool :=
  modeled && checked && challenged

theorem proofGate (m c q : Bool) :
    mayProve m c q = true ↔ m = true ∧ c = true ∧ q = true := by
  cases m <;> cases c <;> cases q <;> decide

#print axioms proofGate

end Lifecycle
