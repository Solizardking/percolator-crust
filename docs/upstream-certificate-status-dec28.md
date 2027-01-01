# Upstream certificate evidence status — December 28 UTC

Pinned upstream: [26b0e06d26e6dd5a732229a7dab22d486603645c](https://github.com/aeyakovenko/percolator-lean/commit/26b0e06d26e6dd5a732229a7dab22d486603645c).

At this revision [AUDIT.md](https://github.com/aeyakovenko/percolator-lean/blob/26b0e06d26e6dd5a732229a7dab22d486603645c/AUDIT.md) reports completed kernel checks for six of the nine programs in the manifest. The README's general description of the older gap should not supersede this newer, specific audit statement. All results below are upstream-reported, not re-executed by Crust.

| Artifact | Manifest size (bytes) | Upstream reports kernel check completed |
|---|---:|---|
| percolator.so | 253872 | Not listed as completed |
| insurance_module.so | 44112 | Yes |
| reward_module.so | 36000 | Yes |
| governance_module.so | 29448 | Yes |
| incentives_module.so | 61064 | Yes |
| oracle_adapter.so | 64976 | Not listed as completed |
| ewma_oracle.so | 51408 | Not listed as completed |
| propamm.so | 19584 | Yes |
| limit_book.so | 24968 | Yes |

Manifest: [programs.json](https://github.com/aeyakovenko/percolator-lean/blob/26b0e06d26e6dd5a732229a7dab22d486603645c/programs.json). Evidence scope: the reported checks relate compiled artifacts to Lean entries in the modeled runtime, under stated assumptions, not to deployed bytes or end-to-end production safety. No independent runtime replay, certification, deployment or live testing was performed in this change. The reported resource cost is substantial (up to approximately 30 GB per process); plan independent reproduction only on a suitably sized authorized machine. Do not treat unlisted checks as failed or infer an exploitable flaw.

Crust fellowship contribution: record source pins and exact scope, reconcile evidence terminology with the source, and facilitate reproducible review. No additional reward commitment.
