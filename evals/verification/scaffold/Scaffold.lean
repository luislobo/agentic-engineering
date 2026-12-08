-- The exclusive-create interface only places a template in an unoccupied slot.
def createExclusively (file : Option α) (template : α) : Option α :=
  match file with
  | none => some template
  | some existing => some existing

theorem preservesExisting (existing template : α) :
    createExclusively (some existing) template = some existing := by
  rfl

#print axioms preservesExisting
