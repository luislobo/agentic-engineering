namespace Cleanup

def retire (merged verified eligible : Bool) : Bool :=
  merged && verified && eligible

theorem evidenceFirst (m v e : Bool) :
    retire m v e = true ↔ m = true ∧ v = true ∧ e = true := by
  cases m <;> cases v <;> cases e <;> decide

#print axioms evidenceFirst

end Cleanup
