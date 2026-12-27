import Audit.Counter
namespace CrustPdd
open LeanSVM.Verify.DslArith
open LeanSVM

theorem remaining_promise (cap used result : UInt64)
    (h : (remaining cap used).eval = .ok result) : RemainingPromise cap used result := by
  unfold remaining at h
  obtain ⟨hbound, _, hexact⟩ := checkedSub_exact h
  exact ⟨hbound, hexact, by omega⟩

theorem remaining_succeeds (cap used : UInt64) (h : used.toNat ≤ cap.toNat) :
    (remaining cap used).eval = .ok (cap - used) := by
  unfold remaining
  apply (checkedSub_eval_ok_iff cap used Err.arithmeticOverflow (cap - used)).mpr
  exact ⟨h, rfl, LeanSVM.Verify.MathAuto.toNat_sub_eq h⟩

#print axioms remaining_promise
#print axioms remaining_succeeds
end CrustPdd
