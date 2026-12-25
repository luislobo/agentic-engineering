namespace Origin

def accept (auth context intact replay : Bool) : Bool :=
  auth && context && intact && replay

theorem complete (a c i r : Bool) :
    accept a c i r = true ↔ a = true ∧ c = true ∧ i = true ∧ r = true := by
  cases a <;> cases c <;> cases i <;> cases r <;> decide

#print axioms complete

end Origin
