import Generated.Statement
import Proofs.Counter
namespace CrustPdd
 theorem generated_promise (cap used result : UInt64)
    (h : (remaining cap used).eval = .ok result) : GeneratedPromise cap used result := by
  exact remaining_promise cap used result h
#print axioms generated_promise
#eval [(0,0),(10,3),(10,10),(18446744073709551615,0),(18446744073709551615,18446744073709551615)].map (fun (a,b) => (remaining (UInt64.ofNat a) (UInt64.ofNat b)).eval)
end CrustPdd
