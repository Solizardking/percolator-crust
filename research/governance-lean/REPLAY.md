# Clean local replay

Checked the exact Governance.lean from PR commit 728dcc590ec9f4f8d37f9677f2060b3b8e33408e in a fresh local directory. Lean 4.36.0, with its bin directory on PATH.

```sh
cd research/governance-lean
lean -o Governance.olean Governance.lean
LEAN_PATH=. lean -o Review.olean Review.lean
LEAN_PATH=. leanchecker Review
```

Results: 162 fictional ballot/time/withdrawal combinations; 14 ready-for-human-review; all 162 agree with the separate pairwise-vote reference and the display status. A universal display-status equivalence theorem was accepted; axioms propext and Quot.sound. leanchecker exit 0. Original five named theorems and six examples replayed. This is a fresh maintainer-side replay, not an independent third-party review.

SHA-256:
- Governance.lean: `35a0458538a1c00762b6b141ce6e737b3bf3de92da8f49ac9487da9ccd50c764`
- Review.lean: `5d6650ee97a2a3e54375901dd6d15fe7fd4d38e0ffa8257715c2c10548628f6a`

The interface returns an advisory display status only, not executable transactions or authority. No existing governance handlers changed. Squads remains an external human-managed approval process; no live integration is asserted.