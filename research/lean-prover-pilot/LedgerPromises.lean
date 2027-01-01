import Lean

/-! Fictional two-account bookkeeping. Not Percolator's implementation. -/
namespace LedgerPromises

def move (a b amount : Nat) : Nat × Nat :=
  if amount ≤ a then (a - amount, b + amount) else (a, b)

theorem total_preserved (a b amount : Nat) :
    (move a b amount).1 + (move a b amount).2 = a + b := by
  unfold move
  split <;> simp_all <;> omega

theorem zero_move (a b : Nat) : move a b 0 = (a, b) := by
  simp [move]

theorem repeated_total (a b x y : Nat) :
    (move (move a b x).1 (move a b x).2 y).1 +
      (move (move a b x).1 (move a b x).2 y).2 = a + b := by
  rw [total_preserved, total_preserved]

end LedgerPromises

#print axioms LedgerPromises.total_preserved
#print axioms LedgerPromises.zero_move
#print axioms LedgerPromises.repeated_total
