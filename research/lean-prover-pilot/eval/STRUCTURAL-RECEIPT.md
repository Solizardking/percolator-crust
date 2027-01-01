# Structural benchmark first receipt

Six original recursive-list mathematics statements, not protocol code. The full reference file `Structural.lean` passed Lean 4.36.0 with warnings as errors, 6/6; axioms limited to propext and Quot.sound. SHA-256 d524ee30c32d7d5fd830acebf9aec771ee03d62a8cee77d3951273fecaeeb0bd. Each standalone statement supplied with only `omega` failed (six exit-1 results). This compares a single tactic, not the full automation stack.

First Q4 trial: s01, no reference proof in prompt, core Lean imports, raw completion endpoint, temperature 0, seed 42, 64-token budget, 6 CPU threads. Generated 64 tokens in 91.429 seconds; 0.713 tokens/s. Output truncated after repeated tactics; strict acceptance 0/1.

After manually reviewing the output, its first complete line (`induction xs <;> simp_all [tally, Nat.add_assoc]`) was extracted unchanged and checked on the identical theorem; exit 0, propext only. Candidate SHA-256 0858d738fa57bdcf152f2771ee8cf3da574be6eb3b1e1497b584cee60f7e21ff. Human-extracted prefix success 1/1, not autonomous success. Remaining five Q4 tests, Q8, and independent replay are not run.

This suggests early stopping on a complete checked candidate may avoid repetitive generation; any final acceptance requires review and kernel verification. Do not change theorem statements. No financial or deployed protocol claims.
