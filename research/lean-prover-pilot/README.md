# Lean Prover × Percolator Fellowship pilot

Status: offline research preview, not a protocol audit or deployment. Keep the upstream Lean promises and AnTT models intact. Start with a tiny invented arithmetic corpus, not deployed programs, security-sensitive protocol paths or live assets.

## Immutable references

- [Percolator Lean upstream](https://github.com/aeyakovenko/percolator-lean/tree/26b0e06d26e6dd5a732229a7dab22d486603645c) pins Lean 4.36.0 and lean-svm dea58dfc7b09bc3f39b1624c7b47a2e7fb626cc5.
- [lean-prover](https://github.com/Solizardking/lean-prover/tree/71a6dc8fae9a7966f52bc0c6def54769266d8aa9)
- [SolanaOS Lean Prover 7B GGUF model card](https://huggingface.co/SolanaOS/lean-prover-7b-GGUF), community quantization of DeepSeek-Prover-V2-7B, MIT, original weights revision a8d9e14432b2e8dd9df2a4d4e70f1ba9bc8d9b7b. Credit DeepSeek and preserve license.
- Q4_K_M: prover-q4_k_m.gguf, 4,223,361,792 bytes, SHA-256 99f71158acc10aa5ada8b6fd66773a93703c901d9fdda92436ec9e20c3bda7ba.
- Q8_0: prover-q8_0.gguf, 7,346,987,776 bytes, SHA-256 e7b531ed3bd4819feafaec728211a1608f14b5c45b654e3eff1e6eeb6793c8c6.
- Model card reports llama.cpp b13000 conversion. Pin the actual inference runtime and check downloaded bytes locally; no model bytes have been fetched for this PR.

## Experiment

Use the adjacent `ToyPromises.lean` as a reference, and create a scratch copy with only the proof bodies removed. Keep theorem names, types, definitions and imports immutable. Run three comparisons on the same toy statements: deterministic Lean automation, single model draft, and up to three human-reviewed model revisions using sanitized Lean errors. Use the same token/time budget across Q4 and Q8 separately. Record generation budget, accepted count, invalid draft count (imports/syntax/strategy/timeout), elapsed time and hardware. No unsupervised code edits or network use; generated tactics are untrusted and must be manually reviewed before checking in a restricted local environment.

Use the pinned lean-prover verifier on the reviewed candidate with `--original` set to the unmodified reference. Require no holes, no new axioms, no native trust, and unchanged theorem statements. Independently replay the final file under Lean 4.36.0. Do not add a candidate to the original upstream repository automatically.

## Evidence fields

Record exact source, original and candidate hashes, model file digest, runtime pin, toolchain, budgets, individual theorem verdicts, diagnostics category, wall-clock elapsed, checker exit status, and limitations. Missing checks are explicitly not-run. A kernel-checked toy theorem says nothing about a deployed program. A model's draft is never a proof receipt.

## Fellowship integration

The pilot complements Crust PL-14 (#933) without an additional financial commitment. Contributors can submit independent toy-corpus results for review, then propose further benign documentation or mathematical exercises. Preserve human review of promises and separate machine proof checking from implementation and deployment assurance.
