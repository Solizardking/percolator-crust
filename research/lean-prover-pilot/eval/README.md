# Frozen educational evaluation baseline

`HeldOut.lean` contains 20 elementary Nat/Int arithmetic statements, independent of the earlier fictional ledger examples. These exercises are not protocol implementation tests. Lean 4.36.0 with warnings as errors accepted all 20 reference statements using the deterministic `omega` tactic; axiom output contains only propext and Quot.sound. SHA-256: 44db3becef667de2c7407b32d0659b18263823d9c13a086bf8e371b1d0b274d3.

Run: lean -DwarningAsError=true HeldOut.lean.

Baseline 20/20 leaves no headroom for measuring an improvement over omega on this elementary corpus. It is a regression floor, not an AI supremacy benchmark. Evaluate any model on isolated, fixed statements with no reference proof supplied, count invalid/truncated outputs, and preserve theorem statements. A finite selection of reviewed tactics may be evaluated without executing model-generated code. Keep these examples out of future tuning data; once public they are not guaranteed unseen to future models. Reserve fresh independently authored exercises for prospective evaluation.

Q4/Q8 full evaluation and training are not yet run. No protocol proof or deployment claim.
