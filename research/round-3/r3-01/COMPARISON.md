# R3-01 — Comparison with aeyakovenko/lean-svm#248

Source (read-only context): [aeyakovenko/lean-svm#248 "One invariant over two programs"](https://github.com/aeyakovenko/lean-svm/issues/248),
opened 2026-12-24. Summarized in our own words; the upstream issue text is the authority, and no
upstream endorsement or contribution is claimed.

## What the upstream issue asks for

- An SDK-level rule in Lean-SVM for an invariant spanning accounts of **any two deployments** (e.g., a
  pool program and a paired market program), incorporating the signer rule, the no-reentry rule
  (not entering a program twice), and a single trace induction theorem reducing preservation to three
  cases: program A with the B calls it ran, program B with the A calls it ran, and a stranger third program.

## What this R3-01 synthetic package provides (and does not provide)

| Dimension | Upstream `lean-svm#248` goal | `R3-01` synthetic reference (`v2`) |
| --- | --- | --- |
| Scope | General SDK theorem for any two Lean-SVM deployments | One fixed synthetic pair (`Pool`, `Market`) over four `u64` scalars |
| Cross-program calls (CPI) | Modeled over real Lean-SVM call trees | **Not supported in Crust `program` syntax**; modeled in Crust functions (`step_*` atomic & `staged_step_*` caller $ightarrow$ callee rollback) |
| Signer & no-reentry rules | Part of the Lean-SVM SDK step hypothesis | Modeled explicitly as function-layer guards in `staged_step_*` (`error 8` missing signer, `error 9` `reentry_depth > 0`) |
| Third / stranger program | Explicit third case in the induction rule | `kind == 5` identity transition (requires no ledger signer, leaves all four fields unchanged) |
| Broken-joint local guards | Each deployment enforces its own runtime checks | Both `pool_ledger` and `market_ledger` local guards enforced across `kinds 1..4` (closing baseline gaps G1 on `kind 1` and G2 on `kind 2`) |
| Arbitrary-trace induction | General Lean-SVM trace theorem | `JointInvariantProof.lean` (Lean `4.36.0`, standard axioms only) proves arbitrary-length trace preservation **for the synthetic 4-field `u64` transcription only** |
| Bytecode verification | N/A (Lean-SVM DSL / semantics level) | Z3 proves `10/10` (`pool_ledger.so`) and `9/9` (`market_ledger.so`) local rules on standalone compiled sBPF bytes |
| Local-vs-joint gap | Motivation for two-program invariants | Demonstrated constructively across `138` (`kinds 6..8` at `(6,3)`), `130` (`fkind 1..2` at `(6,3)`), and `840` (`kinds 6..8` at `(12,5)`) faulty transitions where both local invariants hold while `J(S)` breaks |

## Remaining capability boundaries (kept explicit)

1. **Multi-program sBPF / CPI gap**: Crust `program` syntax still compiles and proves one standalone
   program per file without CPI (`docs/write-a-program.md`). Bridging `JointInvariantProof.lean` and
   `joint_model.crust` to compiled multi-program sBPF execution would require first-class CPI call and
   rollback semantics in Crust's program prover.
2. **Synthetic model vs general SDK**: `JointInvariantProof.lean` proves induction for this concrete
   4-scalar transition system, not a parametric SDK rule quantified over arbitrary Solana programs,
   account serialization layouts, or runtime invoke stacks.
