import Lean
def doubleItems : List Nat → List Nat
  | [] => []
  | x :: xs => (2*x) :: doubleItems xs
theorem fresh03 (xs ys : List Nat) : doubleItems (xs ++ ys) = doubleItems xs ++ doubleItems ys := by
  induction xs with
  | nil => simp [doubleItems]
  | cons x xs ih =>
    simp_all [doubleItems, List.cons_append]
#print axioms fresh03
