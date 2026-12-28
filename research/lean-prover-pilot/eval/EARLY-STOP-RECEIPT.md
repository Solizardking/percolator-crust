# Early stopping experiment

Same original structural exercise s01, Q4 weights digest and llama.cpp b13000, six CPU threads, seed 42, temperature 0, max 64 tokens, raw completion prompt (73 prompt tokens). Only request change: stop at the first newline instead of two newlines. Local run, cold server readiness excluded from request timing in both trials.

| metric | previous | one-line stop |
|---|---:|---:|
| Generated tokens | 64 | 20 |
| Request wall seconds | 91.429 | 27.422 |
| Finish reason | length | stop |
| Complete raw tactic candidate | no | yes |

Observed 68.75% fewer tokens and 3.33x lower request elapsed time (one run each, not a throughput claim). The returned line exactly matched the previously reviewed candidate file, SHA-256 0858d738fa57bdcf152f2771ee8cf3da574be6eb3b1e1497b584cee60f7e21ff. Fresh Lean 4.36.0 replay returned exit 0 and propext only. Single-line raw formatting accepted after trimming leading whitespace; manually reviewed before checking. No tactic changes. The classifier's six checks passed and it never executes candidate code.

This improvement is a generation stop condition, not proof-guided streaming termination or an autonomous proof engine. Multiline proofs and broader measurements remain open; evaluation on fresh examples, Q8 and independent reproduction still needed. No protocol implementation claim.
