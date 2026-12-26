# Roadmap and percolator.crust.trade refresh plan

Proposal for maintainer review. Nothing here publishes, deploys, funds or
contacts anyone. Independent research only; no affiliation or endorsement is
claimed, and no result here is an audit.

## Done on this local branch

- Evidence Passport schema v1, canonical serializer, offline verifier.
- Proof Receipt Diff with byte-identical and delta reporting.
- Reviewer Pack generator.
- Original neutral unit-conservation fixture with Z3 compiled-byte proof and local LiteSVM replay.
- Two-run deterministic reproduction and tamper controls.
- One-command `verify_all.sh`.

## Next sprint: interoperability without disruption

1. Neutral toy-model interface note: inputs, expected outputs and refusal codes for the unit-conservation spec, so a second implementation can be written from the spec alone.
2. Three-way Evidence Lab: independent Crust, Lean and AnTT toy models of the same neutral conservation spec, in separate directories, reporting disagreements instead of changing the spec. Tier (b) becomes runnable only when those models exist and are kernel-checked.
3. Second-machine reproduction of this fixture by an independent reviewer, recorded as a new passport revision. Only then can tier (d) move from `not_run`.
4. Optional Lean 4.36.0 exact-ELF check for this fixture, reported separately from the Z3 compiled-byte proof.
5. Static, read-only passport viewer page in the site's dark terminal style.

## percolator.crust.trade refresh plan (draft only)

- Source: `site/index.html`, `site/_headers`, `site/build.py` on the `crust` branch (base `858233bc`). Keep the existing hosting project; no DNS, credential or deployment-setting changes.
- Add an "Evidence Passport" section that links this directory and shows one example passport with every tier and `not_run` check visible.
- Keep the fellowship hero, independent-research disclaimer, credit to Toly's inspiration and the original @0rdlibrary bounty.
- Refresh PL/R17 cards only from the canonical ledger at publication time, with source revision and last-refresh timestamp; show proposed slots separately from active or accepted ones, and funding separately from payment.
- Evidence timeline keeps historical AnTT declarations and version-scoped receipts separate from new measurements.
- Gates: draft PR, static HTML and link checks, desktop/mobile smoke tests, check that old claims are not silently expanded, then owner approval before any deploy. After an authorized deploy, verify HTTP status, headers from `site/_headers`, visible counts and disclaimers.

## Smallest next change

Open this branch as a draft PR for review (needs dev's OK). Acceptance test:
`verify_all.sh` exits 0 from a clean checkout, the two canonical passport hashes
are identical, `passport.py verify` reports PASS, and every `not_run` check stays
`not_run` unless actually run.
