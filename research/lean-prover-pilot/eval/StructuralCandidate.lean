import Lean
def tally : List Nat → Nat
  | [] => 0
  | x :: xs => x + tally xs
theorem s01 (xs ys : List Nat) : tally (xs ++ ys) = tally xs + tally ys := by
  induction xs <;> simp_all [tally, Nat.add_assoc]
#print axioms s01
