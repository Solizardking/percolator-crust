# Promise-driven development: Percolator × Crust

Independent educational research inspired by Toly's [Percolator audit guide](https://github.com/aeyakovenko/percolator-lean/blob/main/AUDIT.md) and [lean-svm VerifiedHandler DSL research](https://github.com/aeyakovenko/lean-svm/issues/128). Preserve the existing AnTT models, proof artifacts and provenance. This is not a replacement or a production readiness claim.

## Human review surface

Use three explicit layers:
- **Impl/**: readable declarative handler or pure model; all effects and dependencies visible.
- **Audit/**: public promises in plain language and machine-readable statements. Review assumptions, scope, types, allowed outcomes, and meaningful example witnesses. Distinguish statements about models, source, exact artifacts, runtime, and live deployments.
- **Proofs/**: generated/replayed evidence, retained and independently checkable. Proof text need not be read line by line to understand a promise, but reviewers must still check dependency trust, checker identity, statement correspondence, assumptions, and whether the obligation is meaningful.

No hiding executable behavior in proof files. The compiled artifact must be tied to reviewed source and statement digests; a green proof alone is not a whole-system audit.

## M0: fictional educational counter, no assets or network

Start with a pure bounded counter to establish the workflow, not a live Percolator handler. `Impl/counter.crust` is a Crust source file; no third-party implementation copied. `Audit/counter.md` records the intended behavior. A future adapter should generate lean-svm DSL obligations from a version-pinned, reviewed representation and distinguish proof equivalence from test agreement. The separately pinned Scalar DSL model proof has now built under Lean 4.36.0 (see [dsl-pin.md](dsl-pin.md)). It is not a complete VerifiedHandler DSL port; generated obligations and source-to-ELF correspondence remain outstanding.

## Roadmap

1. Pin the upstream DSL revision and license; inventory the supported declarative shapes. Use a minimal local, non-financial example to validate generated declarations and source correspondence.
2. Build a portable Promise Receipt envelope: stable ID, statement digest, exact implementation/IDL/ELF hashes when applicable, proof tool version, assumptions and scope, witness count, status and replay commands.
3. Add a review summary containing just implementation LOC, promise LOC, proof LOC separately, dependency list, and unresolved obligations. Compare before and after on identical scope; don't use LOC as a proof-quality metric.
4. Add opt-in offline independent replays and evidence export. Existing AnTT and Lean proofs are retained; only map statements that can be shown equivalent. New proof generation never silently alters a promise.
5. Once the benign workflow is reproducible, add documentation-only mappings for approved Percolator research models, keeping all existing scope limits. No live protocol vulnerability analysis or testing, deployment, transactions, custody or production assertions.

Acceptance: all reviewed mappings are explicitly scoped; implementation/promise changes invalidate stale receipts; unsupported mappings remain unproved; independent replay is published; no funded bounty or assignment created by this document.
