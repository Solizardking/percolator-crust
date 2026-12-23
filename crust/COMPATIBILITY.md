# Percolator × Crust — compatibility and adoption report

**Review snapshot:** [upstream PR #9](https://github.com/aeyakovenko/percolator-antt/pull/9) at `5ae9c67bde36d4a1f3bb06a83fc2b1a90a51a90b`. This branch is separate; do not merge it into the upstream review branch without maintainer coordination.

## What a reviewer gets

A second executable reference model, not a replacement for AnTT. The seven checked-in model receipts compare Crust interpreter and generated Python with recorded fixtures and independently transcribed reference expectations. This is not direct execution of AnTT in every lane. The separate compiled-reference replay is local LiteSVM evidence, not a proof of the compiler or a deployment.

| Area | Model evidence | Compiled-reference evidence |
|---|---|---|
| Vault request/cancel/settlement | Four named model receipts (request/cancel, pre-NAV, settlement, mocked payout) | Local withdrawal lifecycle receipt |
| Insurance lifecycle | Two named model receipts (receipt lifecycle; deposit/withdraw) | Not established by the withdrawal lifecycle receipt |
| Linked Core/token boundary | One named linked model receipt | Vault lifecycle executes reference Core and token calls within the declared test scope |
| Initialization/open-position lifecycle and Token-2022 | Not established in this review | Not established |

See [reviewer guide](REVIEWER-GUIDE.md) for all file names. The compiled receipt reports 5,037 local executions, 8,483 account comparisons after successful operations, and 2,102,312 compared data bytes. Two refusal-code differences are already documented in the existing review; exact error-code parity is not established. No human independent reproduction recorded.

## Fast and full review paths

- Fast model lane: use the existing pinned `crust-model-parity.yml` and its seven-receipt check. The workflow already runs on relevant PR source paths and can be dispatched when on the default branch.
- Full compiled reference lane: use the existing opt-in `crust-lifecycle-replay.yml` on the fork. It checks the pinned build digests and compares the recorded receipt. Keep the first build separate from fast feedback.
- [Standalone demo](https://github.com/Solizardking/percolator-crust/tree/demo): a separate reviewer-friendly entry point. No wallet, no RPC, no deployment.
- [Research page](https://percolator.crust.trade): evidence index, not a live financial application.

Pinned upstream model: `1c1f9414541822e4005f729cf5f044ca0394d94e`; Crust: `d435a917441abc7323a6ace64787cc5f73b56006`; compiled reference: `94ea245b6ca28b074512984b4f02ab97d70f58c2`; test VM: solders 0.29.0. Existing CI runs [initial](https://github.com/Solizardking/percolator-crust/actions/runs/51136815686) and [repinned](https://github.com/Solizardking/percolator-crust/actions/runs/51258115823) are cited by PR #9. This report reads those committed records; it does not claim a fresh execution.

## Adoption acceptance

Track a fresh reviewer checkout, time to first receipt, time to full replay (cold/warm separately), number of scoped lanes completed, and independent reproduction. Record failures honestly. Never equate a model result with executable verification. Expand ordinary synthetic accounting and initialization fixtures only on separate review branches after scope agreement; retain existing model/compiled distinction. No live funds, signing, or deployments.

A useful first milestone: one independent reviewer reproduces all seven model receipts from the frozen revision and can read the scope without learning Crust first. Then ask which maintenance check would save the most time. Do not change upstream PR #9 or imply upstream endorsement.
