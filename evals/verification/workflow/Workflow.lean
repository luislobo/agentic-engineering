namespace Workflow

def resolve (inspected verified replied : Bool) : Bool :=
  inspected && verified && replied

theorem current_reply (i v r : Bool) :
    resolve i v r = true ↔ i = true ∧ v = true ∧ r = true := by
  cases i <;> cases v <;> cases r <;> decide

#print axioms current_reply

def mayWrite (readOnly approved : Bool) : Bool := !readOnly && approved

theorem write_guard (r a : Bool) :
    mayWrite r a = true ↔ r = false ∧ a = true := by
  cases r <;> cases a <;> decide

#print axioms write_guard

end Workflow
