import Impl.Counter

namespace CrustPdd

-- Public promise: whenever a counter evaluation succeeds, it is exact and bounded.
def RemainingPromise (cap used result : UInt64) : Prop :=
  used.toNat ≤ cap.toNat ∧ result.toNat = cap.toNat - used.toNat ∧ result.toNat ≤ cap.toNat

end CrustPdd
