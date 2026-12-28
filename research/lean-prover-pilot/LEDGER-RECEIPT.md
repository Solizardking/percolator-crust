# Fictional accounting proof experiment

Reference program `LedgerPromises.lean` (SHA-256 `720cee27e4daa7033c2eae12f65c44aea2dd578a6370885aa3385ff4ee686d8a`) passed Lean 4.36.0 with warnings as errors. All three statements passed: conserved total, zero movement, and conservation across two successive operations. Axioms observed: propext and Quot.sound only. This is an invented two-account Nat model, not a proof of any Percolator implementation, runtime, financial system or deployed bytes.

The first Q4 model request used the same pinned artifact and llama.cpp build as FIRST-RECEIPT.md, six CPU threads, temperature 0, seed 42, max 128 tokens. It exhausted the token budget after 187.958 seconds (0.694 generation tokens/s), producing explanatory prose and no proof. Verdict: 0/1 model proof accepted for this statement. No model output was executed. The manually authored reference remains 3/3. A code-completion retry is underway; no outcome yet.
