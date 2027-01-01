# First local model canary receipt

December 28, 2026 UTC. Scope: an original elementary arithmetic theorem only; no Percolator implementation, protocol proof or deployed program was evaluated.

- Source baseline: 37e2a89dc03a7a54530d33902c5c0d5a0f63b281 (import ordering corrected after initial failure).
- CPU-only Linux x86_64, six inference threads, 2048 context, no GPU layers.
- Lean 4.36.0 (611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9). llama.cpp b13000 (8b8de44c2).
- Q4_K_M file 4,223,361,792 bytes, SHA-256 99f71158acc10aa5ada8b6fd66773a93703c901d9fdda92436ec9e20c3bda7ba, matched model card.
- Four reference theorems passed direct Lean with warnings as errors; observed axioms only propext and Quot.sound.
- First model server loaded but was killed (exit 137); a subsequent single isolated local run reached healthy state and generated a response.
- One model request for zero_padding, temperature 0, seed 42, max 128 tokens. Prompt 48 tokens; completion 70 tokens; 94.765 seconds wall time; generation 0.748 tokens/s. One run, not a general benchmark.
- Raw response returned a Markdown-fenced complete theorem rather than tactic-only output. Manually reviewed and extracted the exact theorem body into ModelCandidate.lean; no tactic changes. The theorem type matches the reference exactly. Direct Lean with warnings as errors returned exit 0 and the axiom audit reported propext.
- Baseline 4/4; manually extracted model canary 1/1, strict raw tactic-only format 0/1. Remaining three model cases, retry experiment, Q8 and independent replay not run.

Prompt:

    Complete this elementary Lean 4 theorem. Return only the Lean tactic body, no markdown or explanation.
    import Lean
    theorem zero_padding (n : Nat) : n + 0 = n := by
      sorry

The saved candidate is not the raw response; the raw response contained the same theorem and body in a fenced block. Candidate SHA-256: 2af6b23e17d74b6913fb476091d2f7660f97618518af7bca18579d051efb3e2e.

Review with the pinned local Lean toolchain:

    lean -DwarningAsError=true ModelCandidate.lean

No Smol Cloud job, paid compute provisioning, deployment or external protocol action was used. This receipt is deliberately narrow.
