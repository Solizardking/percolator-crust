# Evidence index (version 1.0.0)

Machine-readable companion: [`docs/evidence-index.json`](evidence-index.json). Verify offline with `python3 scripts/verify_evidence_index.py`.

Independent Crust research inspired by Toly's Percolator work and the original Round 1 bounty earned by [@0rdlibrary](https://x.com/0rdlibrary). Not affiliated with or endorsed by Toly, Percolator, AnTT or their maintainers. Not an audit. No production readiness is claimed.

## Evidence tiers

| Tier | Meaning |
|---|---|
| (a) | document/provenance check |
| (b) | model theorem/kernel check |
| (c) | compiler/model conformance over fictional fixtures |
| (d) | independently reproduced evidence |
| (e) | exact-bytecode refinement |

A result at one tier does not imply a result at another tier. No tier (e) result is recorded here.

## Pins

| Pin | Commit |
|---|---|
| `Solizardking/percolator-crust` `main` (base of this index) | `7da923d90b90f5f88b22db00044c1fce9f4c806b` |
| `Solizardking/percolator-crust` `crust` branch (research receipts and site source) | `802df0464d7c91a50570d89a3a3960da93547520` |
| `Solizardking/Crust` `main` canonical ledger | `6f581c7e8a914caabb8f51390d6be567597ff44c` |
| Tree recorded for the historical AnTT check | `9e83273ae057379738f760f4142654c7c2fe175d` |
| Head of historical CI run 51136815686 | `0e7d4123bff8a8319266bada4066351dd3e9dffc` |

## Historical, version-scoped evidence (not new measurements)

| ID | What is recorded | Tier | Checked for this index | Not run |
|---|---|---|---|---|
| HIST-ANTT-4384 | The `crust` branch README records that on 2026-12-22 the `src` tree of `9e83273` passed `antt check --no-cache --memory-limit 3GiB src`: 163 modules, 4,384 declarations admitted, 0 rejected, checker rattle `3237c14`, svm-antt `0257302`. | (b), author-reported | README blob `51a76409` and SHA-256 matched; 163 `.antt` files counted under `src/` at `9e83273` and on `origin/crust`. The 4,384 declaration count was not re-derived. | AnTT re-check, Lean 4.36.0, runtime replay, exact-bytecode refinement, deployment |
| HIST-CI-51136815686 | [CI run 51136815686](https://github.com/Solizardking/percolator-crust/actions/runs/51136815686), workflow "Crust compiled lifecycle replay (opt-in)", recorded success on 2026-12-22. | (a) | Run metadata read from the GitHub API. | Re-running the workflow |
| HIST-CRUST-MODEL-RECEIPTS | `crust/REVIEWER-GUIDE.md` on the `crust` branch refers to seven model receipts. | (c), recorded | SHA-256 of each committed `*-model-receipt.json`. Eight such files exist; which seven the guide counts was not resolved. | Receipt replay with pinned Crust, runtime replay, Lean 4.36.0 |

`main` at `7da923d` has a different `src` tree (156 `.antt` files), and its README says that integration has not been AnTT-checked. The historical counts above belong to the `crust` branch history only.

## Current checks and accepted Round 17 work

| ID | Scope | Tier | Checked for this index | Not run |
|---|---|---|---|---|
| MAIN-FIXTURE-DIGESTS | `tools/gen_abi.py --check`, `tools/check_op9_fixture.py --check`, `sha256sum -c tools/fixtures/SHA256SUMS` on `main` | (c) | All exited 0 locally (Python 3.13.5); SHA256SUMS 3/3 OK | AnTT, Lean 4.36.0, runtime replay, deployment |
| R17-01-DOC-ACCEPTANCE | [#737](https://github.com/Solizardking/Crust/pull/737) at `92cbaa665a8548e1527cd43d98e20a29edcf2408`, reconciled by [#749](https://github.com/Solizardking/Crust/pull/749). Documentation/provenance only. | (a) | Submitted SHA256SUMS 3/3 OK; inspected checker re-run 19/19. The five pinned upstream document hashes were not re-fetched here. | build, runtime replay, scoped proof, Lean exact-ELF proof, deployment |
| R17-04-RECEIPT-REPRO | [#720](https://github.com/Solizardking/Crust/pull/720), fictional shelf-tally fixture, 13/13 scoped rules, 2,176-byte ELF | (c); ledger note records a maintainer offline replay | Committed fixture source SHA-256 matches the recorded `source_sha256` | LiteSVM/Agave runtime replay, Lean 4.36.0 exact-ELF proof, deployment |
| TOY-FICTIONAL-UNIT-CONSERVATION | [`examples/fictional-unit-conservation/`](../examples/fictional-unit-conservation/) | (c) | Artifact hash, receipt fields, independent recomputation 4/4 conserved and 3/3 refused | Lean 4.36.0, Z3, runtime replay, exact-bytecode refinement, deployment |

## Receipt metadata

[`docs/receipt-schema.json`](receipt-schema.json) defines the common record: artifact SHA-256, source revision, checker and runtime version, scoped claim, evidence tier, result, `not_run` checks and limitations.

## Community status

[`docs/COMMUNITY-BOARD.md`](COMMUNITY-BOARD.md) and [`docs/community-cards.json`](community-cards.json) are generated offline from [`docs/ledger-public-snapshot.json`](ledger-public-snapshot.json), a dated snapshot of public ledger fields.

## Limitations

- This index is documentation. It does not re-run AnTT, Lean, Crust proofs or runtime replays of historical receipts.
- Hosted GitHub Actions on this repository currently do not start because of an account billing lock; that is not a test failure.
- Historical receipts are kept intact; nothing here edits them.

## Additive scoped Oracle M14–M27 and CV-17 receipts (verified live 2026-12-30)

All entries below refer to open draft PRs in `Solizardking/Crust` observed at `main` `fb42a3107ad24c966e8c2e6989fc271030635550`. None are merged, none are deployed to Devnet or mainnet, and **Devnet/mainnet remain strictly NO-GO**. Lean-SVM proofs do not transfer to the Rust-compiled sBPF v3 wrapper ELFs.

| ID | PR & Head | Tier | Scope & recorded counts | Key limits / not run |
|---|---|---|---|---|
| ORACLE-M14-LOCAL-MARKET | [#1144](https://github.com/Solizardking/Crust/pull/1144) `28456e01` | (a) | Local Agave 4.5.2 RPC simulation crank (50,827 CU, synthetic fixture) | No persistence, no live auth, open draft |
| ORACLE-M17-LOCALNET-RESTART | [#1205](https://github.com/Solizardking/Crust/pull/1205) `894400d5` | (a) | Localnet persistence and restart canary (timestamp-rebased fixture) | Rebased fixture, not fresh live auth, open draft |
| ORACLE-M21-PYTH-RECEIVER-CLOCK | [#1219](https://github.com/Solizardking/Crust/pull/1219) `d8ce8d99` | (c) | Native receiver layout + runtime Clock Z3 check (2,400 B ELF, 33/33 local fixtures) | Unsigned historical capture, open draft |
| ORACLE-M22-PRICE-GATE | [#1226](https://github.com/Solizardking/Crust/pull/1226) `0d6da627` | (c) | Compiled SOL/USD gate (134 B Full Pyth PriceUpdateV2, runtime-only Clock/owner) | Local fixture gate only, open draft |
| ORACLE-M26-PRIVATE-DEVNET-REHEARSAL | [#1246](https://github.com/Solizardking/Crust/pull/1246) `bbebbc1d` | (c) | Private Devnet-feature rehearsal, sBPF v3 wrapper `ac0907b0…` (1,354,568 B), 36,000 model cases | Devnet/mainnet NO-GO; source 13–50 min stale; 10 gates open |
| ORACLE-M27-STRICT-STALE-PAUSE | [#1255](https://github.com/Solizardking/Crust/pull/1255) `9f5e5134` | (c) | Strict 30s pause, wrapper v3 `0b123066…`, 2,825 local calls, 84/148 upstream regressions | **64/148 regressions fail**, stateful fuzz incomplete, CU suite not run, NO-GO |
| CRUST-AMM-MARKET-VALIDATOR-1260 | [#1260](https://github.com/Solizardking/Crust/pull/1260) `c2275ee1` | (c) | 500 three-runtime AMM calls + 12 recorded private market cases, read-only preview | Recorded fixtures only, not live auth or consensus |
| CV17-REPLAY-167-OF-168 | [#1268](https://github.com/Solizardking/Crust/pull/1268) `dbbe58ab` | (d) | 167/168 local Agave 4.5.2 transactions matched on Linux x86_64, 0 diff, 1 Memo v0 unsupported | Devnet sample remains 1/521; not consensus/voting |
| CV17-VOTESTATEV4-INVENTORY | [#1272](https://github.com/Solizardking/Crust/pull/1272) `caf84ca2` | (c) | 2/2 VoteStateV4 accounts decoded from private snapshots (slots 4 & 72) | No Rust diff, no authenticated stake, no voting |
