# DSL adapter candidate (not yet kernel checked)

Pinned upstream: https://github.com/aeyakovenko/lean-svm/tree/7fba9b8d32d7ce65402f69077d1e7e8d0da4d751 (public HEAD at review). Lean 4.36.0; DslArith.lean Git blob 306faa51f25923a28307e25923383487d78db8ae; Query.lean Git blob 0cb200f0cce0fd7cd223b0365831d4c503163433. API definitions inspected at the exact pin. The host lacks Lean/Lake; no successful kernel build is claimed.

The candidate adapter uses the upstream `Scalar` checked subtraction API, not the full VerifiedHandler account DSL. Separate statement and proof modules. Build a pinned dependency checkout with `lake build LeanSVM.Verify.DslArith`, then load these files in order with the pinned Lake environment and the pilot root on LEAN_PATH; capture the exact commands, tool version, exit statuses and theorem axiom inventory. No compiler ELF or source refinement proof is implied.

Crust source-side independent interpreter check: 1,005 positive-domain cases including zero/equal/max bounds, no mismatches, seed 43. Source SHA-256 60e6742faabe5c747fcca558a8b076f389e17ecb412e5edde5bf7f2b1d68f6a9. This is a distinct check, not Lean evidence. No real assets, network or deployment.