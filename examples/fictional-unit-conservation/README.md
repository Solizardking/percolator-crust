# Fictional unit conservation (toy example)

This is a neutral teaching example for the receipt format in [`docs/receipt-schema.json`](../../docs/receipt-schema.json). The units are imaginary counters with no value. It does not model any protocol, market, token or deployed program.

## Files

- `model.json`: three fictional accounts (`alpha`, `beta`, `gamma`), a capacity, four moves, and three moves that must be refused.
- `generate_receipt.py`: applies the moves with checked integer arithmetic and writes a deterministic `receipt.json`.
- `receipt.json`: the committed receipt.

## Run

```sh
python3 examples/fictional-unit-conservation/generate_receipt.py --check
python3 scripts/verify_evidence_index.py
```

## What the receipt says

- Artifact SHA-256 of `model.json`.
- Checker name and version, and the recorded CPython version.
- Scoped claim: every applied move keeps the sum of fictional units equal to the initial total (50) and every account between 0 and the capacity; each listed refused step is refused for the stated reason.
- Result: passed, 4/4 moves conserved, 3/3 refusals observed.
- Evidence tier: (c) compiler/model conformance over fictional fixtures.
- Not run: Lean 4.36.0 kernel check, Z3 compiled-byte proof, LiteSVM/Agave runtime replay, exact-bytecode refinement, deployment.

## How to audit it independently

Recompute the balances from `model.json` yourself, or run `scripts/verify_evidence_index.py`, which recomputes the sums with separate code and checks the artifact hash. A finite execution is not a proof for all inputs, and this receipt has not been reproduced by a third party.
