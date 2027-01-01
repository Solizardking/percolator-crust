import Lean

/-! Original toy arithmetic statements for a local proof-authoring experiment.
No protocol implementation or financial model. -/

namespace ToyPromises

theorem zero_padding (n : Nat) : n + 0 = n := by
  simp

theorem batches_add (a b c : Nat) : (a + b) + c = a + (b + c) := by
  exact Nat.add_assoc a b c

theorem bounded_count (a b : Nat) : a ≤ a + b := by
  omega

theorem unit_conversion (slots : Nat) : slots * 2 + slots * 3 = slots * 5 := by
  omega

end ToyPromises
