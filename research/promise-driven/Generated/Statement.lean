import Impl.Counter
namespace CrustPdd
def GeneratedPromise (cap used result : UInt64) : Prop :=
  used.toNat ≤ cap.toNat ∧ result.toNat = cap.toNat - used.toNat ∧ result.toNat ≤ cap.toNat
end CrustPdd
