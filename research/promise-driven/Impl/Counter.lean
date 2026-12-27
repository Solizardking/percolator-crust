import LeanSVM.Verify.DslArith

namespace CrustPdd
open LeanSVM.Verify.Query
open LeanSVM.Verify.DslArith

-- A pure fictional capacity counter, with no account or external effects.
def remaining (cap used : UInt64) : Scalar UInt64 :=
  checkedSub cap used

end CrustPdd
