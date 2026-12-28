import Lean
theorem zero_padding (n : Nat) : n + 0 = n := by
  induction n with
  | zero => rfl
  | succ n ih => simp_all [Nat.add_zero]
  <;> rfl
#print axioms zero_padding
