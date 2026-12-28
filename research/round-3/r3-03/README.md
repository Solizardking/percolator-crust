# R3-03 — Compiler artifact reproducibility (`Crust` × Percolator Round 3)

Activated Round 3 Slot 3 (`R3-03`) for [Solizardking/Crust#321](https://github.com/Solizardking/Crust/issues/321).

Upstream context reference: [aeyakovenko/lean-svm#228](https://github.com/aeyakovenko/lean-svm/issues/228) (opened 2026-12-23; read-only background context at `be8dce200f467c4267d6bc453035247412f4b6c9`). This directory is an independent offline reproducibility measurement of synthetic `Crust` example builds. It makes zero changes to upstream compiler semantics, does not attempt or claim to fix `lean-svm#228`, and implies no upstream endorsement.

## Benign Synthetic Corpus (`examples/`)

All three fixtures are offline checked-`u64` counter and arithmetic programs holding no tokens, SOL, keys, or external addresses:

| Slug | Program | Source (`LF` SHA-256) | Rules Proved | Default ELF (`SHA-256` / Size) | `--optimize` ELF (`SHA-256` / Size) |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `checked_counter` | `r3_checked_counter` | `1ac23447184eb6c53d51f161135afbed6b71c5c5e6e6db775155933510599f8e` | **9/9** | `1fe75e725455af90885a6dab3c33d9d4f0dc170de35bba9f8a58363b422c4718` (`1,488 B`) | `f3ac564e485381bf7d15e7967061cb75f0e2471c7d082dcf1cd03984e0501aef` (`1,400 B`) |
| `split_balance` | `r3_split_balance` | `d5e7f375c4f408b5875e552b3859c1bcbec954db93139c30400bf8012f803d7a` | **10/10** | `27bbda6dfe50ea0d4abf3c7894285c296b883780f4fbf770e927041edc517ac7` (`1,336 B`) | `5927a76ead0293fef3921b15d6b1183148a91166bd7b411d34924c9d9584602d` (`1,248 B`) |
| `checked_accumulator` | `r3_checked_accumulator` | `e851c1b5291d0fe7357b3e3039d7c76295ea563c18047a33d3c05cbc2cb3cf9c` | **7/7** | `9e7b691fea6b044380e25570c97dd4e3c0b69c5341cec59508c5d5efb8ee42e9` (`1,272 B`) | `a8229d5a9e0f2cbba29e8ded17a70bc1a5f9c1a0b0caefa79820464fbf0f0ce0` (`1,224 B`) |

## Pinned Provenance

- **`Solizardking/percolator-crust` (`crust` baseline):** `661d3f23311dca4cea9a55fc648db2b30b1997d4`
- **`Solizardking/Crust` compiler:** `c8009ac2f029bca4f25b2b2aa874b8e5f329ecc9` (`LF` tree `compiler_sha256`: `fe1402f6213718b159a84e43993a0288183d14e4a5f1fe1d6eb8734e9c5ddfe0`)
- **Solver dependency lock:** `z3-solver==5.5.0`
- **Target architecture:** Solana `sBPF` (`ELF64` little-endian `.so` emitted by `python3 -m crustcli program`)
- **Tested host environments (24 fresh builds per environment, 96 program builds total):**
  1. `linux-x86_64`: Linux `x86_64` (`7.0.0-1020-azure`, CPython `3.12.16`, `z3-solver 5.5.0`, `LF` checkout)
  2. `linux-arm64`: Linux `aarch64` (`7.0.0-1020-azure`, CPython `3.12.16`, `z3-solver 5.5.0`, `LF` checkout)
  3. `windows-x86_64-lf`: Windows Server `2025` `AMD64` (CPython `3.12.10`, `z3-solver 5.5.0`, `git -c core.autocrlf=false` `LF` checkout)
  4. `windows-x86_64-crlf`: Windows Server `2025` `AMD64` (CPython `3.12.10`, `z3-solver 5.5.0`, `git -c core.autocrlf=true` `CRLF` checkout)

## Reproducible Command Block (Clean Checkout)

```sh
git -c core.autocrlf=false clone https://github.com/Solizardking/Crust.git /tmp/crust-c8009ac2
git -C /tmp/crust-c8009ac2 checkout c8009ac2f029bca4f25b2b2aa874b8e5f329ecc9
python3 -m pip install z3-solver==5.5.0

# 1. Dual fresh builds + versioned reproducibility manifests + 4 negative tamper controls:
python3 research/round-3/r3-03/build_twice.py --crust-home /tmp/crust-c8009ac2 --out /tmp/r3-03-a
python3 research/round-3/r3-03/build_twice.py --crust-home /tmp/crust-c8009ac2 --out /tmp/r3-03-b
python3 research/round-3/r3-03/compare.py /tmp/r3-03-a /tmp/r3-03-b --self-test --out /tmp/r3-03-compare.json

# 2. Single-command deterministic receipt replay (byte-identical to recorded receipt):
python3 research/round-3/r3-03/run_r3_03.py --crust-home /tmp/crust-c8009ac2 > /tmp/r3-03-receipt.json
diff -u research/round-3/r3-03/receipts/r3-03-receipt.json /tmp/r3-03-receipt.json
```

## Artifact & Receipt SHA-256 Digests (`LF`)

| File | Bytes | SHA-256 (`LF`) |
| :--- | ---: | :--- |
| `examples/checked_counter.crust` | `1,060` | `1ac23447184eb6c53d51f161135afbed6b71c5c5e6e6db775155933510599f8e` |
| `examples/split_balance.crust` | `1,110` | `d5e7f375c4f408b5875e552b3859c1bcbec954db93139c30400bf8012f803d7a` |
| `examples/checked_accumulator.crust` | `827` | `e851c1b5291d0fe7357b3e3039d7c76295ea563c18047a33d3c05cbc2cb3cf9c` |
| `build_twice.py` | `15,346` | `09dce5b7761b8e28cf6839484143c25e96b5c6606154aa35fb32e133c984fc23` |
| `compare.py` | `10,975` | `22c3cf756066a49f1536089db376e54c617080ebfe66eb336d53026d1b29723d` |
| `run_r3_03.py` | `8,031` | `9bb4f1a899c810a7319d01b7a21a86b04eea6321ccc2d4d300a22b45eedaa44e` |
| `receipts/r3-03-cross-platform-matrix.json` | `22,123` | `0258b8a8cdf9cc49471b9df19dcf6fb8955bd0960c4f602c3e72e631a1d08503` |
| `receipts/r3-03-receipt.json` | `17,465` | `d25d94acdde2ca6e362c8815427f36ae6d3f8b37db7ef100e74622469d1451c8` |

## Same-Host Repeatability vs. Cross-Platform Findings (Kept Separate)

1. **Same-host repeatability (`same_host_section`):**
   - Across two fresh isolated builds (`run_1` vs `run_2`) in every tested environment, all emitted `.so` sBPF ELFs, `.idl.json` specifications, and timing-stripped `.proof.json` receipts (`proof_notiming_lf_sha256`) were **100% byte-identical**, and every receipt passed `crustcli program --receipt`.
   - **Finding A (wall-clock `seconds` in raw `.proof.json`):** `verify/program.py:prove_program()` writes `"seconds": round(time.time() - start, 1)` into `crust/program-proof/v1`. Raw `.proof.json` file hashes (`proof_raw_sha256`) can drift across `0.1 s` wall-clock boundaries even on the same host when emitted bytes and Z3 verdicts are identical. `build_twice.py` records `proof_raw_sha256`, `proof_notiming_lf_sha256`, and `proof_verdict_core_sha256` separately so timing jitter is never conflated with artifact drift.
2. **Cross-platform comparison (`cross_platform_section`):**
   - Across `linux-x86_64`, `linux-arm64`, `windows-x86_64-lf`, and `windows-x86_64-crlf`, **100% of `.so` sBPF ELF binaries, `.idl.json` files, and `proof_verdict_core_sha256` digests matched bit-for-bit** (both default and `--optimize`).
   - With an `LF` Crust checkout (`core.autocrlf=false`), `proof_notiming_lf_sha256` also matched 100% across `linux-x86_64`, `linux-arm64`, and `windows-x86_64-lf`.
   - **Finding B (Windows `core.autocrlf=true` alters `toolchain.compiler_sha256`):** `compiler/version.py:compiler_sha256()` hashes `path.read_bytes()` across `compiler/*.py` without normalizing `\r\n` to `\n`. On Windows with `core.autocrlf=true` (`windows-x86_64-crlf`), `toolchain.compiler_sha256` changes from `fe1402f6213718b159a84e43993a0288183d14e4a5f1fe1d6eb8734e9c5ddfe0` (`LF`) to `de70b74cd01e3da74210678ae72b8f7e86d084c04c032baaa19757a8dbbb1a0f` (`CRLF`), shifting `proof_notiming_lf_sha256` while leaving the compiled `.so` ELF bytes and Z3 rule verdicts completely unchanged.

## Negative Tamper Controls (`compare.py --self-test`)

Four deterministic negative fault injections are verified on every `run_r3_03.py` and `compare.py --self-test` run:
1. `tamper_elf_sha256`: 1-nibble mutation of `checked_counter` default `.so` digest → detected (`1` divergence).
2. `tamper_proof_verdict_core_sha256`: 1-nibble mutation of `split_balance` `--optimize` verdict-core digest → detected (`1` divergence).
3. `downgrade_rules_proved`: decrementing `rules_proved` from `7/7` to `6/7` on `checked_accumulator` → detected (`1` divergence).
4. `inject_intra_host_run2_divergence`: mutating `run_2` ELF digest relative to `run_1` within one host manifest → detected (`1` divergence).

## Evidence Boundaries & Limitations

- **Exhaustive finite checks:** 24 fresh builds per `run_r3_03.py` replay (96 builds across the 4-environment recorded matrix), exact SHA-256 and byte-size comparisons, `crustcli --receipt` re-verification, and 4 negative tamper controls.
- **Sampled tests:** None.
- **Formal theorems:** Single-program Z3 sBPF bytecode proofs cover only the `always` and `ensure` rules written in each synthetic `.crust` program under `crustcli`'s sBPF semantics model. No theorem is proved about compiler determinism across unpinned hosts, arbitrary programs, or upstream Lean-SVM (`#228`).
- **Offline synthetic scope:** No mainnet/devnet RPC calls, no deployed contracts, no signing keys, and not a security audit.

## AI Contribution Disclosure

Prepared with AI coding assistance (Google Antigravity) to write the synthetic `.crust` corpus, `build_twice.py`, `compare.py`, `run_r3_03.py`, and documentation, and to execute clean-checkout multi-platform verification runs.
