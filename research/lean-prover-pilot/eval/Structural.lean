import Lean
namespace Structural
def tally : List Nat → Nat
  | [] => 0
  | x :: xs => x + tally xs

def mirror : List Nat → List Nat
  | [] => []
  | x :: xs => mirror xs ++ [x]

def increment : List Nat → List Nat
  | [] => []
  | x :: xs => (x+1) :: increment xs

theorem s01 (xs ys : List Nat) : tally (xs ++ ys) = tally xs + tally ys := by
  induction xs with
  | nil => simp [tally]
  | cons x xs ih => simp [tally, ih, Nat.add_assoc]

theorem s02 (xs : List Nat) : tally (mirror xs) = tally xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [mirror, tally, s01, ih, Nat.add_comm]

theorem s03 (xs : List Nat) : (increment xs).length = xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [increment, ih]

theorem s04 (xs : List Nat) : tally (increment xs) = tally xs + xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [increment, tally, ih]; omega

theorem s05 (xs ys : List Nat) : increment (xs ++ ys) = increment xs ++ increment ys := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [increment, ih]

theorem s06 (xs : List Nat) : (mirror xs).length = xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [mirror, ih]
end Structural

#print axioms Structural.s01
#print axioms Structural.s02
#print axioms Structural.s03
#print axioms Structural.s04
#print axioms Structural.s05
#print axioms Structural.s06
