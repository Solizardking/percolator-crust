# Percolator × Crust — Lean Core performance research

## Public reference

Pinned comparison: [SrMessiSOL/percolator-rootbit, 16bd9ce6a71fe35dffa620a9dc89e2e1394b1f0c](https://github.com/SrMessiSOL/percolator-rootbit/blob/16bd9ce6a71fe35dffa620a9dc89e2e1394b1f0c/lean_core/README.md). This is the Lean Core research port, not its separate Rust V16 benchmark.

| Published category | Cases | Rootbit CU | Lean CU | Derived savings |
|---|---:|---:|---:|---:|
| Matched successful | 386 | 1,143,744 | 1,691,898 | 32.40% |
| Matched rejected | 444 | 419,165 | 641,341 | 34.64% |

The reference reports 830 strict matches out of 869 signed local transactions. It explicitly reports 39 nonmatches. It reports 17 fully covered selectors and one partial selector out of 23; no compiled-Crust equivalence is established. The published Rootbit ELF is 174,648 bytes. Do not compare binary size without matching coverage.

The requested 35.5% / 38.2% reductions have not been verified at this pin. Treat them as aspirational thresholds rather than attributed measurements.

## Proposed research targets

For the published Lean totals and identical cohorts:

| Target | Success aggregate maximum CU | Rejection aggregate maximum CU |
|---|---:|---:|
| Strictly exceed 35.5% / 38.2% | 1,091,274 | 396,348 |
| At least 40% savings both | 1,015,138 | 384,804 |

These are integer arithmetic targets, not measured Crust performance.

## Research acceptance gates

1. Freeze the comparator source revision, compiler and runtime versions, workload identity, case definitions and measurement policy. Confirm license and permissions before any reuse.
2. Prioritize benign, synthetic operation workloads with clear reference semantics. Maintain complete denominators and distinguish success, standard refusal, unsupported case, divergence and not-run results. Retain safety rules and compare successful outputs and normal rejection behavior. Do not use live challenge transactions or deployed-target testing.
3. First establish a comparable safe subset with compiler-produced artifacts. Report subset totals only, not the full 830-case target. Independently validate the measurement method and artifact provenance; do not remove checks or cherry-pick cases to obtain lower CU.
4. Record exact artifact hashes, compiler versions, runtime, instrumentation and deterministic replay evidence. Track size separately and never call a finite test a formal proof.
5. Expand only after independent review of equivalence scope and qualification. Compare same workload and runtime before publishing a performance win. No mainnet, real accounts, funds, signing, network testing, or vulnerability reproduction.

Existing evidence: [R3-04](https://github.com/Solizardking/percolator-crust/pull/32) compares a 74-case fictional checked counter. It is a useful measurement-method reference, not a result against the Rootbit Lean Core corpus.

Status: benchmark target documentation only; full matched Crust candidate and measured CU remain unavailable.

## First neutral compiler experiment

[Source](neutral-fixture/units.crust) / [replay](neutral-fixture/replay.py) / [receipt](neutral-fixture/receipt.json). Fictional inventory allocation and release, not a port of Lean Core. Default ELF 1,008 B; optimized ELF 920 B (8.73% smaller). Static longest-path estimate 54 → 49 (9.26% lower), shortest path 6 unchanged. Two local runs reproduced identical JSON. Compiler SHA is pinned in the receipt. Run `python3 research/rootbit-lean-core-benchmark/neutral-fixture/replay.py /path/to/Crust`. LiteSVM and Z3 were unavailable, so actual CU, runtime parity and formal proof were not measured. No claim of a Rootbit head-to-head win.

## Independent review update (Dec 27)

At head `0611d7013d755a952b0c61f9e16afe4d0a45bec5`, an independent reviewer freshly rebuilt both exact ELFs and checked all receipt fields. Concrete modeled sBPF replay: 5,052 ordinary fictional inventory cases per build (10,104 total), zero mismatches versus a separate integer oracle. Z3 5.5.0 with the pinned Crust compiler verified scoped byte equivalence and 6/6 written rules per build, 84 total symbolic paths / 970 queries. Trust boundary: Crust's sBPF model, Z3, modeled input layout and runtime rollback. No actual LiteSVM or loader execution, runtime CU, or Rootbit comparison. This review summary does not replace the original compile-only receipt; a separate independently generated runtime receipt remains required.
