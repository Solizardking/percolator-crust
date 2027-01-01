import Lean
namespace Fresh
def countItems : List Nat → Nat
  | [] => 0
  | _ :: xs => 1 + countItems xs

def doubleItems : List Nat → List Nat
  | [] => []
  | x :: xs => (2*x) :: doubleItems xs

theorem fresh01 (xs : List Nat) : countItems xs = xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [countItems, ih, Nat.add_comm]

theorem fresh02 (xs : List Nat) : (doubleItems xs).length = xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [doubleItems, ih]

theorem fresh03 (xs ys : List Nat) : doubleItems (xs ++ ys) = doubleItems xs ++ doubleItems ys := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [doubleItems, ih]
end Fresh
#print axioms Fresh.fresh01
#print axioms Fresh.fresh02
#print axioms Fresh.fresh03
