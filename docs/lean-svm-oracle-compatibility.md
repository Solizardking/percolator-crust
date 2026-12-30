# Lean-SVM oracle compatibility lane

Independent research, separate from the Rust v16 M14 wrapper. As of 2026-12-29, upstream wrapper main remains 121d73ae4320e5539832b96e4b8eb1d0f6c7965d. Keep it pinned. New upstream Percolator Lean revision a6c7e9d12f5b183a3a4e83139a90475af8ca1416 locks Lean 4.36.0 and lean-svm 8393f43f591e5caf7a0b4e68725d0d231bc7bc44. Latest lean-svm tip observed f44dbd8a8e504c02f3ce4fb5372f93040ea354f3 improves proof joins; it is NOT the Percolator Lean lock. Do not float dependency during baseline qualification.

## Pinned upstream artifact manifest

| Entry | Artifact | Expected bytes | SHA-256 |
|---|---|---:|---|
| Percolator.Oracle.Adapter.dispatch | oracle_adapter.so | 64976 | 045b7e752a45d9603f54d25feb020be74d6ebf9ca6a2c79051946a1ae5d2bc91 |
| Percolator.EwmaOracle.dispatch | ewma_oracle.so | 51408 | d8ef5918266b1dd23fcf4354bf3a56ac2790734668faff38a64bed4443029ecd |

Source: [programs.json](https://github.com/aeyakovenko/percolator-lean/blob/a6c7e9d12f5b183a3a4e83139a90475af8ca1416/programs.json) and [lake-manifest.json](https://github.com/aeyakovenko/percolator-lean/blob/a6c7e9d12f5b183a3a4e83139a90475af8ca1416/lake-manifest.json). Both published hashes have now been reproduced on the owner's Linux ARM64 lab; the uploaded ELF bytes were independently hashed against this manifest.

## Scope and next work

1. Reproduce exactly the two oracle artifact builds using upstream pinned Lean-SVM, then compare hashes and byte sizes. Record toolchain and commands; no production deployment.
2. Review upstream [AUDIT.md](https://github.com/aeyakovenko/percolator-lean/blob/a6c7e9d12f5b183a3a4e83139a90475af8ca1416/AUDIT.md), especially oracle source assumptions, compiled certificate limits and what is excluded. Kernel checking model invariants and kernel checking exact ELF correspondence are different. No claim about real market price correctness.
3. Use upstream `scripts/certify-programs.sh` for these two named entries on a suitable host, preserve its memory guard (default 150 GiB); our 34 GiB ARM64 host is not qualified for that proof job. Certificate run is pending, not claimed. Compare current tip only in a separate candidate experiment after locked baseline.
4. Build an original compatibility crosswalk from Crust observation semantic model and local receipt fields to upstream adapter/ewma documented types. No assumption that Rust v16 and Lean programs share ABI or deployed bytes. Validate ordinary fixture-only data; track exact model vs code proof scope.
5. If the pinned rebuild yields a genuine reproducibility improvement or documentation clarification, propose a focused upstream issue/PR with source pin, minimal scope, reproduction and limits. No unsolicited external contact without approval; obey upstream contribution policy and licensing.

This lane is documentation-only in this repository; the owner has now rebuilt both exact upstream entrypoints. Independent archive-byte verification passed; separate kernel proof replay remains pending. No changes to existing AnTT proof code, no copying binaries, no production or financial action. Canonical Crust localnet evidence: #1195, #1196, M17 prototype #1205. New community research wave #1197.

## Owner ARM64 rebuild receipt (2026-12-29)

Pinned Percolator Lean and Lean-SVM revisions above were checked out; Lean 4.36.0 / Lake 5.0.0-src+611c117. Owner's build completed all 1,387 jobs. The compiler's recorded SHA-256 is `ef7259d8f1f0d1ab057a06b606f3ee272c0c7f9825ec351d372f67ed02d0a2cc` (compiler binary not included in archive). The owner ran the upstream `build ... --certify` command on each of the two named entries sequentially.

| Evidence | OracleAdapter | EWMA |
|---|---:|---:|
| ELF bytes | 64,976 | 51,408 |
| sBPF instructions | 8,080 | 6,384 |
| Native optimization certificate steps | 181 | 116 |
| ELF verification | passed | passed |
| Lowering / optimization / refinement native certificate checks | certified | certified |
| Unverified peephole rewrites reported | 0 | 0 |
| Read-bounds certificate | not certified | not certified |
| Separate kernel-proof certificate replay | not run | not run |

Independent checks of the actual supplied archive: exact outer SHA-256, six members with expected names, both ELF byte lengths, both SHA-256 digests against upstream's manifest, ELF magic and machine identifier 247. Both artifacts match byte-for-byte by SHA-256. Build logs corroborate the owner-reported native certificate checks; no independent compiler rerun or proof execution is claimed. Owner archive SHA-256 `0479ac7aa66eab2e9eb7db12487fe7eaf6b242ac0bbbc0e7177c84d3d9e08eb2`.

| Receipt member | SHA-256 |
|---|---|
| adapter-build.log | aeab7285d4e715dd0731340b2a1a565a15b71663b42431227a582f365bafb100 |
| ewma-build.log | 479cb8b37553325bf87484ad35a049e4fc32fabe257f02ac0f5ec1a0acdfda34 |
| lean-build.log | 355ca11ea9f54b0ec4f22aaf49bec249db378d7282ecb3b0d90ae9e9e114fa58 |
| reference-identity.txt | b3180186f2c4d6a8168078bc8a3760e0b85e0fbef8c5e887e1c4cffb13196334 |

The raw archive is retained privately. No upstream affiliation, runtime equivalence to the Rust v16 wrapper, authenticated live price delivery, or deployment readiness is claimed. The kernel certificate job remains gated by the upstream memory guard; no guard override.

## Independent Linux x86_64 A/B reproduction (2026-12-30)

Machine-readable receipt: [`docs/lean-svm-oracle-ab-receipt.json`](lean-svm-oracle-ab-receipt.json). Reproducible script: [`scripts/reproduce_lean_svm_oracle_ab.sh`](../scripts/reproduce_lean_svm_oracle_ab.sh).

Both runs used unchanged `aeyakovenko/percolator-lean@a6c7e9d12f5b183a3a4e83139a90475af8ca1416` on Linux x86_64 (8 vCPU, 15 GiB RAM, 11 GiB available) with Lean 4.36.0 (`611c117`) / Lake 5.0.0. Candidate A2 applied a disposable Lake dependency override only (`lakefile.toml` and `lake-manifest.json`) to `aeyakovenko/lean-svm@25f0dc1e6e7f8f059c9b9ca5dca19f829c95ef0a` (141 commits ahead of `8393f43f`).

| Check | A1 Baseline (`8393f43f`) | A2 Candidate (`25f0dc1e`) | Match / Result |
|---|---:|---:|---|
| `oracle_adapter.so` size & SHA-256 | 64,976 B `045b7e75…2bc91` | 64,976 B `045b7e75…2bc91` | **BYTE-IDENTICAL** (matches `programs.json` & ARM64) |
| `oracle_adapter.so` `--certify` wall / RSS | 9.02 s / 1,740.7 MiB | 8.85 s / 1,734.8 MiB | Certified (181 opt steps, 0 unverified peephole) |
| `ewma_oracle.so` size & SHA-256 | 51,408 B `d8ef5918…29ecd` | 51,408 B `d8ef5918…29ecd` | **BYTE-IDENTICAL** (matches `programs.json` & ARM64) |
| `ewma_oracle.so` `--certify` wall / RSS | 11.72 s / 1,747.7 MiB | 11.82 s / 1,741.8 MiB | Certified (116 opt steps, 0 unverified peephole) |
| Read-bounds (`OracleAdapter` & `EwmaOracle`) | NOT CERTIFIED | NOT CERTIFIED | `--require-read-bounds` REFUSED (exit 1) on both |
| `--dump-cert` theorems (Adapter / EWMA) | 4,521 / 4,066 | 4,527 / 4,072 | +6 finer-grained sub-proofs in `25f0dc1e` |
| Full `scripts/certify-programs.sh` | **NOT RUN** | **NOT RUN** | Host 11 GiB < `MIN_GB=150` guard (guard respected) |
| Bounded `--kernel-proof` (`helperCertFixtureEntry`, 480 B) | PASS (33 mods, 25.80 s, 2.59 GiB) | PASS (54 mods, 35.19 s, 2.62 GiB) | Both `CertifiedElf`; axioms `[Quot.sound, Classical.choice, propext]`; read-bounds PASS |
| Bounded 1-bit-flip negative control (`5384950b…`) | REFUSED (exit 1) | REFUSED (exit 1) | Both refuse tampered ELF |

### Reviewer scope summary

- **Established here:** Independent cross-architecture (x86_64 Linux) byte-for-byte reproduction of both pinned Percolator oracle ELFs on `8393f43f` and `25f0dc1e` with zero Percolator source changes; native lowering/optimization/refinement acceptance; `--require-read-bounds` refusal; and full end-to-end Lean kernel proof verification (with standard axioms only and 1-bit-flip refusal) on the bounded 480-byte `helperCertFixtureEntry` fixture.
- **Not established here:** Full separate Lean kernel proof execution for `OracleAdapter` or `EwmaOracle` (gated by `MIN_GB=150`), read-bounds certification for either oracle, equivalence to the Rust sBPF v3 wrapper, live price authentication, or deployment readiness.
