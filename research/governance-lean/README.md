# Crust Governance — Lean research v0

This is an original, fictional advisory model alongside the existing AnTT research. It is not a voting escrow replacement yet, a Squads integration, a financial authorization primitive, or deployed software.

## Scope and separation

- Community proposals are non-binding recommendations. Three fictional seats vote yes, no or abstain. A two-seat endorsement and a review window are required before a proposal is labeled ready for human review.
- No transfer, token custody, signing, CPI, executable transaction, live account reading or change to any authority is implemented.
- Squads remains the proposed independently operated human-controlled multisig layer. The official Squads documentation describes approval thresholds, delayed execution, and separate approval/execution stages: https://docs.squads.so/main/additional-resources/advanced-security-best-practices
- The illustrative 2-of-3 threshold applies only to this toy model. Actual membership, threshold and permissions are not established or changed by the model. A community vote is never sufficient authority for a real treasury operation.

## Local evidence

Run from repository root with Lean 4.36.0:

```sh
lean research/governance-lean/Governance.lean
```

Local Lean 4.36.0 (commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9) accepted five named theorems and six examples, exit 0. SHA-256 of the checked source: `35a0458538a1c00762b6b141ce6e737b3bf3de92da8f49ac9487da9ccd50c764`.

- Vote count bounded by three: axiom-free.
- Ready requires endorsement; ready requires review window; withdrawn cannot be ready: propext.
- At most one yes cannot endorse: propext, Quot.sound.

These are abstract model theorems, not evidence about real wallets or deployed programs.

## Next review gates

1. Agree the intended governance scope and proposal categories; preserve existing voting-escrow contracts and their documented rights.
2. Independently replay the model and audit its statements, then establish an interface specification and synthetic conformance fixtures before considering a test-module replacement.
3. Document the manual Squads approval/review workflow and its separate trust assumptions. Any future actual integration must be explicitly reviewed, independently audited and approved by the responsible human signers.
4. Keep the existing Lean and AnTT targets unchanged until the replacement specification and evidence are approved. No mainnet or Devnet write is authorized by this research.
