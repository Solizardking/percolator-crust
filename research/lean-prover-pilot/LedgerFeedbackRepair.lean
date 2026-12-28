import Lean
def move (a b amount : Nat) : Nat × Nat :=
  if amount ≤ a then (a - amount, b + amount) else (a, b)
theorem total_preserved (a b amount : Nat) :
    (move a b amount).1 + (move a b amount).2 = a + b := by
  simp [move]
  split <;> simp_all <;> omega
#print axioms total_preserved
