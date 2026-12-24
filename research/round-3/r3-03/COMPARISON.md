# Comparison Procedure & Provenance Boundaries (`R3-03`)

## 1. Documented Comparison Procedure

1. **Pin and verify the compiler checkout (`LF` line endings recommended on Windows):**
   - Clone `Solizardking/Crust` with `git -c core.autocrlf=false clone` and check out `c8009ac2f029bca4f25b2b2aa874b8e5f329ecc9`.
   - `build_twice.py` verifies `git rev-parse HEAD == c8009ac2...` and an empty `git status --porcelain` before running (refusing dirty/unpinned trees unless `--allow-unpinned-local-tree` is explicitly passed, in which case `"crust_checkout_pin_verified": false` is recorded).
2. **Execute two fresh builds per invocation (`build_twice.py`):**
   - Each invocation runs `run_1` and `run_2` in fresh directories across both `default` and `--optimize` modes (`2 × 2 × 3 = 12` `crustcli program` builds), re-verifying every emitted `.proof.json` through `crustcli program <src> --receipt <proof.json> --json`.
3. **Compare two manifests (`compare.py <dir_a> <dir_b> --self-test`):**
   - `compare.py` computes a host fingerprint `(os_system, os_release, machine, python_version, z3_version, crust_compiler_tree_eol)`.
   - When fingerprints match, results are reported under `same_host_section` (`comparison_kind: "same_host_repeatability"`), while `cross_platform_section` is marked `"not_applicable"`.
   - When fingerprints differ, results are reported under `cross_platform_section` (`comparison_kind: "cross_platform_comparison"`), separating bytecode/verdict checks (`elf_sha256`, `elf_bytes`, `idl_lf_sha256`, `proof_verdict_core_sha256`, rule counts) from toolchain/timing metadata (`compiler_sha256`, `z3_in_receipt`, `seconds`).

## 2. Digest Layers for `crust/program-proof/v1`

| Digest Field | Included Keys | Purpose |
| :--- | :--- | :--- |
| `proof_raw_sha256` | Exact `.proof.json` bytes emitted by `crustcli` | Exposes wall-clock `seconds` rounding shifts (`0.1 s` granularity) |
| `proof_notiming_lf_sha256` | All `.proof.json` keys except `seconds` | Verifies full receipt + `toolchain` parity across pinned `LF` checkouts and pinned Z3 |
| `proof_verdict_core_sha256` | `schema`, `program`, `network`, `optimize`, `source_sha256`, `elf_sha256`, `elf_bytes`, `bytes`, `rules`, `limits`, `status` | Matches `check_receipt()`'s invariant core even when host Z3 minor version or Windows `core.autocrlf` differs |

## 3. Relation to Upstream Context (`aeyakovenko/lean-svm#228`)

- Upstream `lean-svm#228` discusses how Lean 4.36.0's `extendJoinPointContext` parameter ordering can change emitted bytes across revisions when neither the user program nor compiler logic changed.
- `Crust` uses its own Python sBPF compiler (`compiler/program_sbpf.py`) and Z3 bytecode verifier (`verify/program.py`), not Lean's code generator.
- Nothing in `research/round-3/r3-03/` modifies `Crust` compiler semantics or claims to resolve `lean-svm#228`; instead, it provides an offline provenance manifest and comparison harness for `Crust` builds.
