import Audit.Counter
namespace CrustPdd
open LeanSVM.Verify.DslArith
theorem remaining_promise (cap used result : UInt64)
    (h : (remaining cap used).eval = .ok result) : RemainingPromise cap used result := by
  unfold remaining at h
  obtain ⟨hbound, _, hexact⟩ := checkedSub_exact h
  exact ⟨hbound, hexact, by omega⟩
#print axioms remaining_promise
end CrustPdd
