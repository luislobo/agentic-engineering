namespace Obligation

def accept (planned denied deployed : Bool) : Bool :=
  planned && !denied && !deployed

theorem consistent (p n d : Bool) :
    accept p n d = true ↔ p = true ∧ n = false ∧ d = false := by
  cases p <;> cases n <;> cases d <;> decide

#print axioms consistent

end Obligation
