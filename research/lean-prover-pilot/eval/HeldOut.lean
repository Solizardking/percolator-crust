import Lean
namespace HeldOut
theorem e01 (a b : Nat) : a + b = b + a := by omega
theorem e02 (a b c : Nat) : a + (b + c) = b + (a + c) := by omega
theorem e03 (a b : Nat) (h : b ≤ a) : a - b + b = a := by omega
theorem e04 (a b : Nat) (h : b ≤ a) : a - b ≤ a := by omega
theorem e05 (a b c : Nat) (h : a ≤ b) : a + c ≤ b + c := by omega
theorem e06 (a b : Nat) : a ≤ b ∨ b ≤ a := by omega
theorem e07 (a b : Nat) : min a b ≤ a := by omega
theorem e08 (a b : Nat) : a ≤ max a b := by omega
theorem e09 (a b : Nat) : min a b + max a b = a + b := by omega
theorem e10 (a b : Nat) : a + b - a = b := by omega
theorem e11 (a b c : Nat) : a - b - c = a - (b + c) := by omega
theorem e12 (a b : Nat) : (a + b) * 2 = a * 2 + b * 2 := by omega
theorem e13 (a : Nat) : a / 2 * 2 + a % 2 = a := by omega
theorem e14 (a : Nat) : a % 4 < 4 := by omega
theorem e15 (a b : Nat) (h : a ≤ b) : a / 2 ≤ b / 2 := by omega
theorem e16 (a b : Int) : a + b - b = a := by omega
theorem e17 (a b c : Int) : a - b + (b - c) = a - c := by omega
theorem e18 (a b : Int) (h : a ≤ b) : 0 ≤ b - a := by omega
theorem e19 (a b : Nat) (h : a ≤ b) : a + (b - a) = b := by omega
theorem e20 (a b c : Nat) : (a + b) + c = a + (c + b) := by omega
end HeldOut
#print axioms HeldOut.e01
#print axioms HeldOut.e02
#print axioms HeldOut.e03
#print axioms HeldOut.e04
#print axioms HeldOut.e05
#print axioms HeldOut.e06
#print axioms HeldOut.e07
#print axioms HeldOut.e08
#print axioms HeldOut.e09
#print axioms HeldOut.e10
#print axioms HeldOut.e11
#print axioms HeldOut.e12
#print axioms HeldOut.e13
#print axioms HeldOut.e14
#print axioms HeldOut.e15
#print axioms HeldOut.e16
#print axioms HeldOut.e17
#print axioms HeldOut.e18
#print axioms HeldOut.e19
#print axioms HeldOut.e20
