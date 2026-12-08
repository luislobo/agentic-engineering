namespace PullRequest

inductive Verdict where
  | ready | blocked | unknown
  deriving DecidableEq

def readiness (openPR current threadFinding checkFinding : Bool) : Verdict :=
  if !openPR || threadFinding || checkFinding then .blocked
  else if current then .ready else .unknown

theorem readyRequiresCurrentClearOpen
    (h : readiness openPR current threadFinding checkFinding = .ready) :
    openPR = true ∧ current = true ∧ threadFinding = false ∧ checkFinding = false := by
  cases openPR <;> cases current <;> cases threadFinding <;> cases checkFinding <;>
    simp_all [readiness]

#print axioms readyRequiresCurrentClearOpen

end PullRequest
