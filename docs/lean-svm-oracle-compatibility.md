# Lean-SVM oracle compatibility lane

Independent research, separate from the Rust v16 M14 wrapper. As of 2026-12-29, upstream wrapper main remains 121d73ae4320e5539832b96e4b8eb1d0f6c7965d. Keep it pinned. New upstream Percolator Lean revision a6c7e9d12f5b183a3a4e83139a90475af8ca1416 locks Lean 4.36.0 and lean-svm 8393f43f591e5caf7a0b4e68725d0d231bc7bc44. Latest lean-svm tip observed f44dbd8a8e504c02f3ce4fb5372f93040ea354f3 improves proof joins; it is NOT the Percolator Lean lock. Do not float dependency during baseline qualification.

## Pinned upstream artifact manifest

| Entry | Artifact | Expected bytes | SHA-256 |
|---|---|---:|---|
| Percolator.Oracle.Adapter.dispatch | oracle_adapter.so | 64976 | 045b7e752a45d9603f54d25feb020be74d6ebf9ca6a2c79051946a1ae5d2bc91 |
| Percolator.EwmaOracle.dispatch | ewma_oracle.so | 51408 | d8ef5918266b1dd23fcf4354bf3a56ac2790734668faff38a64bed4443029ecd |

Source: [programs.json](https://github.com/aeyakovenko/percolator-lean/blob/a6c7e9d12f5b183a3a4e83139a90475af8ca1416/programs.json) and [lake-manifest.json](https://github.com/aeyakovenko/percolator-lean/blob/a6c7e9d12f5b183a3a4e83139a90475af8ca1416/lake-manifest.json). Expected hashes are published, not independently rebuilt here.

## Scope and next work

1. Reproduce exactly the two oracle artifact builds using upstream pinned Lean-SVM, then compare hashes and byte sizes. Record toolchain and commands; no production deployment.
2. Review upstream [AUDIT.md](https://github.com/aeyakovenko/percolator-lean/blob/a6c7e9d12f5b183a3a4e83139a90475af8ca1416/AUDIT.md), especially oracle source assumptions, compiled certificate limits and what is excluded. Kernel checking model invariants and kernel checking exact ELF correspondence are different. No claim about real market price correctness.
3. Use upstream `scripts/certify-programs.sh` for these two named entries on a suitable host, preserve its memory guard (default 150 GiB); our 34 GiB ARM64 host is not qualified for that proof job. Certificate run is pending, not claimed. Compare current tip only in a separate candidate experiment after locked baseline.
4. Build an original compatibility crosswalk from Crust observation semantic model and local receipt fields to upstream adapter/ewma documented types. No assumption that Rust v16 and Lean programs share ABI or deployed bytes. Validate ordinary fixture-only data; track exact model vs code proof scope.
5. If the pinned rebuild yields a genuine reproducibility improvement or documentation clarification, propose a focused upstream issue/PR with source pin, minimal scope, reproduction and limits. No unsolicited external contact without approval; obey upstream contribution policy and licensing.

This lane is documentation-only at present; upstream exact entrypoint build and proof replay not run. No changes to existing AnTT proof code, no copying binaries, no production or financial action. Canonical Crust localnet evidence: #1195, #1196, M17 prototype #1205. New community research wave #1197.
