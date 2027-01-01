# Lean fork evidence cross-reference

Our [Lean fork](https://github.com/Solizardking/percolator-lean/tree/94ea245b6ca28b074512984b4f02ab97d70f58c2) is not the current upstream. The [upstream snapshot](https://github.com/aeyakovenko/percolator-lean/tree/26b0e06d26e6dd5a732229a7dab22d486603645c) uses a different lean-svm pin. Both specify Lean 4.36.0.

Useful existing assets to retain:
- [Proof catalog](https://github.com/Solizardking/percolator-lean/blob/94ea245b6ca28b074512984b4f02ab97d70f58c2/PROOFS.md): adopt the evidence-level vocabulary in new receipts. Distinguish model, forward/backward statements, conditional bridge and witness.
- [README](https://github.com/Solizardking/percolator-lean/blob/94ea245b6ca28b074512984b4f02ab97d70f58c2/README.md): historical report of 8,205 audited theorems and 905/905 build jobs; this is a source-reported historical result, not rerun here.
- [Invariant catalog](https://github.com/Solizardking/percolator-lean/blob/94ea245b6ca28b074512984b4f02ab97d70f58c2/INVARIANTS.md): retain explicit proof scope and assumptions rather than count alone.
- [Existing fixture reconciliation](https://github.com/Solizardking/percolator-lean/commit/94ea245b6ca28b074512984b4f02ab97d70f58c2): preserve previously committed provenance; its record says the old VM could not complete the Lean module build. Do not count that replay as passing.

Next: compare documentary catalogs at pinned revisions and record evidence status without automatically porting implementation or proof claims. Use the independent toy corpus for model evaluation first; review all proposals manually and preserve exact theorem statements. No production protocol test, deployed-code analysis or new reward commitment.
