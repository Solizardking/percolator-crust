# DSL scalar pilot: kernel checked

Pinned upstream: https://github.com/aeyakovenko/lean-svm/tree/7fba9b8d32d7ce65402f69077d1e7e8d0da4d751. DslArith.lean Git blob 306faa51f25923a28307e25923383487d78db8ae and Query.lean Git blob 0cb200f0cce0fd7cd223b0365831d4c503163433 both independently matched the checkout. Official Lean 4.36.0 release archive SHA-256 2b7ab1ed8b92d2e6abfaf41344823b510064dbc9c0260cac73eb496ab2dea6eb matches the GitHub release asset digest. Lean commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9; Lake 5.0.0-src+611c117.

Fresh upstream build: `lake build LeanSVM.Verify.DslArith` succeeded (69 jobs). With the pilot root and upstream .lake/build/lib/lean on LEAN_PATH:

```sh
lean -o Impl/Counter.olean Impl/Counter.lean
lean -o Audit/Counter.olean Audit/Counter.lean
lean -o Proofs/Counter.olean Proofs/Counter.lean
```

All three commands succeeded twice. `#print axioms remaining_promise` reported [propext, Quot.sound]. No custom axioms or sorry in the three pilot files.

| Source | SHA-256 |
|---|---|
| Impl/Counter.lean | 2b439c6d0e22f696cf256f10f74e6110f2b35961120433db781e9b452f2ee92b |
| Audit/Counter.lean | 9aeebee5dc82f06007b76a053db0d2651b1feedf9f8fef389ea796c1a397c80b |
| Proofs/Counter.lean | 630c83379b9a3e224d6e89f0c92cfc5f9a36fe902b5a6faa13a31df185fa680b |

Scope: proves exactness and upper bound whenever the pure `Scalar` evaluation succeeds. It is not a complete handler DSL port; generated obligation adapter, separate refusal theorem and exact ELF correspondence remain next steps. No native deployment, runtime proof or claim about Percolator handlers.

Separate Crust interpreter evidence: 1,005 positive-domain fixtures incl. zero/equal/max, seed 43, zero mismatches. Crust source SHA-256 60e6742faabe5c747fcca558a8b076f389e17ecb412e5edde5bf7f2b1d68f6a9. Not a Lean refinement proof.
