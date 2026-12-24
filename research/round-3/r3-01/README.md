# R3-01 — Joint invariant reference model (Crust × Percolator Round 3)

Upstream context (read-only): [aeyakovenko/lean-svm#248 "One invariant over two programs"](https://github.com/aeyakovenko/lean-svm/issues/248),
opened by `aeyakovenko` on 2026-12-24. This directory is an independent, offline synthetic Crust
reference model and evidence bundle for Round 3 slot `R3-01` ([`Solizardking/Crust#321`](https://github.com/Solizardking/Crust/issues/321)).
It is not a solution to `lean-svm#248`, not a contribution to Lean-SVM or upstream Percolator, and
not endorsed by upstream authors.

## 1. Clean-room baseline reproduction (`661d3f23` + Crust `c8009ac2`)

Before extending the model or corpus, the untouched baseline at `Solizardking/percolator-crust`
commit `661d3f23311dca4cea9a55fc648db2b30b1997d4` was rerun from a fresh checkout against a clean
`Solizardking/Crust` checkout pinned at `c8009ac2f029bca4f25b2b2aa874b8e5f329ecc9` with `z3-solver 5.5.0`:

- **Two back-to-back baseline reruns** on the clean machine were byte-identical (`SHA-256 b07a253b87c4d820e109c120349c8ce1b799f2ec26a7cbe374eaa745d63c492f`).
- **Field-by-field diff against recorded baseline receipt** (`c93a04beee5daa1e5d9fb903d4af00c1dcea82fdc9dbf626ea71180c5a5413d4`):
  **every** source hash, `generated_python_sha256`, `compiler_sha256`, sBPF ELF binary hash
  (`pool_ledger.so` `c375cee846df7ed1232a6f0d1e0c7ef7cec1e5dffa5563ae313e4e2ec066818d` `10/10` rules proved;
  `market_ledger.so` `b98afcb67ecf5850b1128551cd51d5b2350a62cb731d750fbae1403d705c312a` `9/9` rules proved),
  all `20/20` fixture steps, `28` reachable `(6, 3)` states, `212` permitted transitions, `226` rejected steps,
  and `138` faulty steps matched identically. The **sole** differing JSON value was the host Python
  interpreter string (`"python": "3.14.1"` vs `"3.12.15"`). In `v2` of `run_r3_01.py`, `"python"` is
  replaced by `"python_minimum": "3.10"` (and LF normalization is enforced on source hashes and stdout)
  so reruns across different Python `3.10+` versions and operating systems produce byte-identical receipts.

### Two broken-joint local-guard gaps found and closed in `joint_model.crust`

Evaluating `joint_model.crust` on desynchronized / broken-joint pre-states (`¬ J(S)`, as exercised by
the baseline's own `receiving-ledger-guard-on-broken-joint-state` trace) exposed two guard parity
gaps between `joint_model.crust` and `market_ledger.crust`:

1. **Gap G1 (`kind == 1` deposit `market_seen_issued` overflow on desynchronized state)**:
   - Baseline `step_error` checked `pool_cash > U64_MAX - amount` and `pool_issued > U64_MAX - amount`,
     omitting `market_seen_issued > U64_MAX - amount` (which `market_ledger.crust` `note_deposit`
     enforces via checked `u64` addition).
   - **Minimal reproducer**: from `[U64_MAX - 10, U64_MAX - 10, 0, U64_MAX]` (reachable in 2 steps from
     `[0, 0, 0, 0]` via deposit `U64_MAX` followed by faulty withdraw `kind 8` of `10`, with both local
     invariants true), `step [1, 1]` returned `error = 0` and evaluated `U64_MAX + 1` in
     `next_market_seen_issued` (trapping in Crust `u64` and overflowing to `2^64` in the Python oracle).
   - **Fix**: `else if market_seen_issued > U64_MAX - amount { 6 }`.
2. **Gap G2 (`kind == 2` withdraw missing `market_ledger.crust` `note_withdraw` local guard)**:
   - `market_ledger.crust` `note_withdraw` requires `amount <= market.seen_issued - market.held` so
     `always held <= seen_issued` cannot be broken. Baseline `joint_model.crust` checked only
     `amount > pool_cash` (`3`) and `amount > pool_issued` (`5`).
   - **Minimal reproducers**: on `[60, 100, 40, 80]` (`pool_local_ok = true`, `market_local_ok = true`),
     `step [2, 50]` was permitted (`error = 0`) and transitioned to `[10, 50, 40, 30]`, violating
     `market_local_ok`; on `[60, 100, 0, 20]`, `step [2, 50]` underflowed `market_seen_issued - amount`.
   - **Fix**: `else if market_held > market_seen_issued { 7 } else if amount > market_seen_issued - market_held { 7 }`.

Both fixes are conservative on all states satisfying `J(S)` (`market_seen_issued == pool_issued` and
`pool_cash == pool_issued - market_held`), preserving the exact `(6, 3)` reachable state graph (`28` states,
`212` permitted transitions, `226` rejected steps, `138` faulty steps).

## 2. Model overview & extensions

Two fictional ledgers track abstract `u64` units across `S = (pool_cash, pool_issued, market_held, market_seen_issued)`:

- **Joint invariant `J(S)`**: `pool_cash <= pool_issued && market_held == pool_issued - pool_cash && market_seen_issued == pool_issued`
  (written in subtraction form so evaluating `J(S)` never overflows `u64`).
- **Single-ledger checks**: `pool_local_ok: pool_cash <= pool_issued`; `market_local_ok: market_held <= market_seen_issued`.
- **Primary transitions (`step_error` / `next_*`, kinds `1..8`; `0` and `>= 9` return `error = 1`)**:
  - `1` pool deposit + market `note_deposit` (`a > 0`, no `u64` overflow on `pool_cash`, `pool_issued`, or `market_seen_issued`).
  - `2` pool withdraw + market `note_withdraw` (`a > 0`, `a <= pool_cash`, `a <= pool_issued`, `market_held <= market_seen_issued`, `a <= market_seen_issued - market_held`).
  - `3` coordinated `pool -> market` (`a > 0`, `a <= pool_cash`, `market_held <= U64_MAX - a`, `market_held + a <= market_seen_issued`).
  - `4` coordinated `market -> pool` (`a > 0`, `a <= market_held`, `pool_cash <= U64_MAX - a`, `pool_cash + a <= pool_issued`).
  - `5` third/stranger program (no ledger changes).
  - `6, 7, 8` negative-evidence single-sided / uncoordinated faults (debit pool only, debit market only, withdraw without updating `market_seen_issued`).
- **Extended negative-evidence faults (`ext_fault_*`, `fkind 1..3`)**:
  - `fkind 1`: uncoordinated pool deposit (`market_seen_issued` left stale).
  - `fkind 2`: unbacked market credit (`market_held += a` within `market_seen_issued` without debiting `pool_cash`).
  - `fkind 3`: missing caller rollback (`pool_cash -= a` persists when market's receive guard refuses).
- **Staged caller-callee + signer + re-entry functions (`staged_step_*`)**:
  - Separates `caller_only_error` from `callee_only_error` for `kinds 1..5`, enforcing atomic caller rollback whenever the callee refuses (`error 6` or `7`), signer authorization (`error 8` when `kind != 5 && signer_ok == 0`), and re-entry refusal (`error 9` when `reentry_depth > 0`).
- **Machine-checked Lean `4.36.0` inductive proof (`JointInvariantProof.lean`)**:
  - Standalone, dependency-free Lean `4.36.0` formalization of the synthetic 4-field `u64` transition model proving arbitrary-length trace preservation (`R301JointModel.initial_trace_preserves_joint`), broken-joint local-guard preservation (`broken_joint_withdraw_preserves_market_local`), and local-vs-joint non-implication (`local_checks_do_not_imply_joint`) using only Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`).

## 3. Files

| File | Purpose |
| --- | --- |
| `joint_model.crust` | Primary `1..8` transitions (with G1/G2 fixes), `ext_fault_*` (`1..3`), and `staged_step_*` (signer, no-reentry, callee rollback) |
| `pool_ledger.crust` | Standalone program A with `always cash <= issued` (unchanged from `661d3f2`) |
| `market_ledger.crust` | Standalone program B with `always held <= seen_issued` (unchanged from `661d3f2`) |
| `JointInvariantProof.lean` | Core Lean `4.36.0` inductive trace preservation proof over the synthetic model |
| `fixtures.json` | `15` primary traces (`66` hand-written steps), `7` staged call cases, `4` extended fault cases, and `(6,3)` + `(12,5)` bounds |
| `run_r3_01.py` | Offline 3-way replay, bounded enumerations, reordering/duplication sweep, 6-fault mutation self-test, and deterministic receipt generator |
| `receipts/r3-01-receipt.json` | Deterministic UTF-8 LF receipt (`SHA-256 3982f1b24fd8fc8cb1970cdcfbbe03cda2f5d7afda7c776e98b1aefd863e3855`) |
| `COMPARISON.md` | Guarantee matrix, evidence tier separation, and remaining capability gaps vs `lean-svm#248` |

## 4. Rerun from a clean checkout

```sh
git clone -b crust https://github.com/Solizardking/percolator-crust.git
cd percolator-crust
git clone https://github.com/Solizardking/Crust.git /tmp/crust-r3
git -C /tmp/crust-r3 checkout c8009ac2f029bca4f25b2b2aa874b8e5f329ecc9

# 1. Joint fixtures, bounded enumerations, reordering/duplication, and fault-injection only (Python 3.10+ stdlib):
python3 research/round-3/r3-01/run_r3_01.py --crust-home /tmp/crust-r3 --skip-programs > /tmp/r3-01-no-prover.json

# 2. Full deterministic run including Z3 sBPF proofs of both standalone ledgers (z3-solver 5.5.0):
python3 -m pip install z3-solver==5.5.0
python3 research/round-3/r3-01/run_r3_01.py --crust-home /tmp/crust-r3 > /tmp/r3-01-receipt.json
diff -u research/round-3/r3-01/receipts/r3-01-receipt.json /tmp/r3-01-receipt.json

# 3. Optional: typecheck the Lean 4.36.0 inductive proof over the synthetic transcription:
lean research/round-3/r3-01/JointInvariantProof.lean
```

## 5. Summary of verified evidence (kept strictly separate)

1. **Finite adversarial fixtures & staged call replay**: `15` primary traces (`66` steps: `29` accepted, `37` rejected across `u64` `U64_MAX` edges, broken-joint G1/G2 guards, unknown kinds `{0, 9, 10, 11, 12, 42, 255, U64_MAX}`, zero amounts, reordered steps, and duplicated replays), `7` staged signer/re-entry/callee-rollback cases, and `4` extended fault cases. Crust interpreter, Crust generated Python, and the independent Python oracle agreed on all **`34,426`** Crust function calls.
2. **Bounded exhaustive enumerations (exhaustive only within bounds)**:
   - `(max_value=6, max_amount=3)`: `28` reachable states, `212` permitted transitions, `226` rejected steps (`J` and both local invariants held everywhere); `138/138` `kinds 6..8` and `130/130` `fkind 1..2` permitted faulty steps broke `J` while keeping **both** single-ledger checks true.
   - `(max_value=12, max_amount=5)`: `91` reachable states, `1,211` permitted transitions, `889` rejected steps; `840/840` `kinds 6..8` permitted faulty steps broke `J` while keeping both local checks true.
   - **Reordering & duplication sweep** over all `28` reachable `(6, 3)` states: `336` back-to-back duplicate pairs (`72` second-duplicate refusals verified atomic) and `588` reordered step pairs (`197` order-sensitive guard pairs verified; `J` preserved in `100%`).
   - **Fault-injection self-test**: `6/6` planted model mutations (`F1`–`F6`) caught automatically.
3. **Single-program Z3 bytecode proofs**: `crust program` compiled `pool_ledger.crust` (`10/10` rules proved) and `market_ledger.crust` (`9/9` rules proved) to sBPF and verified their standalone rules with Z3.
4. **Synthetic model Lean `4.36.0` theorem**: `JointInvariantProof.lean` machine-checks arbitrary-length trace preservation for the Lean transcription of `step_error` / `next_*` (`kinds 1..5`).

## 6. Evidence boundaries and limitations

- **No CPI in Crust `program` syntax**: Crust `program` files cannot invoke another program (`docs/write-a-program.md`, "Not supported yet"), declare at most one `program` per file, and restrict `always` rules to that program's own accounts. Consequently, cross-program coordination, signer checks, re-entry refusal, and callee-failure rollback are modeled in the Crust **function** layer (`joint_model.crust`), not proved over multi-program sBPF CPI execution.
- **Separate domains of proof**: The Z3 proofs cover each standalone ledger's compiled sBPF bytes against its own local rule (`cash <= issued` or `held <= seen_issued`), saying nothing about the paired ledger. The Lean `4.36.0` proof covers the abstract 4-field `u64` transition model over arbitrary trace lengths, saying nothing about compiled sBPF bytes, Solana account serialization, or runtime CPI semantics.
- **No upstream or production claim**: All ledgers, balances, and fault kinds are offline synthetic devices. Nothing here applies to deployed programs, live networks, or upstream Percolator / Lean-SVM theorems.

## 7. AI contribution disclosure

Baseline drafted with Grok Bot on 2026-12-24; clean-room reproduction, G1/G2 guard fixes, adversarial `u64`/reordering/duplication/staged-rollback extensions, deterministic v2 receipt, and `JointInvariantProof.lean` prepared by `@devtino2605` with AI coding assistance (Gemini) for Round 3 slot `R3-01`.
