# Crust Evidence Passport (neutral unit-conservation fixture)

Offline, local research tooling for the independent Percolator × Crust research
fellowship. It shows how a research claim can be recorded, re-checked and
compared without trusting a headline. It is experimental and unaudited, makes no
claim of affiliation with or endorsement by Toly, Percolator, AnTT or their
maintainers, and is not an audit or production-ready software.

## What is here

| Path | Purpose |
| --- | --- |
| `schema.v1.json` | Versioned JSON schema for a passport: source revision + dirty flag, toolchains, artifact SHA-256s, evidence tiers (a)-(e), per-check `passed`/`failed`/`not_run`, limitations, reviewer result, disclosures. Companion to `docs/receipt-schema.json`. |
| `passport.py` | Canonical serializer (`canonical`), bundle builder (`build`), offline verifier (`verify`, optionally re-proves the saved Z3 receipt) and Reviewer Pack generator (`pack`). Stdlib only. |
| `diff_passports.py` | Proof Receipt Diff: compares two passports and reports byte-identical canonical reproduction or every exact claim, hash, status, revision or toolchain delta. |
| `make_capsule.py` | Benchmark Capsule: ELF bytes, sBPF instruction count, Z3 proof wall-clock time, LiteSVM CU distribution. |
| `fixtures/unit_conservation/unit_conservation.crust` | Original neutral fixture: two bounded buckets of fictional units, `a + b == total`, `total <= cap`. |
| `fixtures/unit_conservation/replay_litesvm.py` | Local LiteSVM replay: 17 positive steps and 14 negative controls. |
| `tests/test_passport.py` | Unit tests for canonical form, schema rejection, diff deltas, tamper detection and the Reviewer Pack. |
| `verify_all.sh` | One-command reproduction (target: under five minutes). |
| `ROADMAP.md` | Roadmap and `percolator.crust.trade` refresh plan. |

## The fixture

`unit_conservation.crust` is invented for teaching. One account holds two buckets
`a` and `b` of fictional credits. `open` records `total = a + b` and refuses
inputs where `a > cap` or `b > cap - a`. `move_a_to_b` and `move_b_to_a` move a
positive amount that the source bucket holds. The account rules are
`always a + b == total` and `always total <= cap`. Nothing here holds, moves or
prices a real asset, and nothing maps to a deployed protocol.

## Reproduce (one command)

Needs a local checkout of https://github.com/Solizardking/Crust and a Python with
`z3-solver` and `solders` (LiteSVM). Nothing is installed or downloaded.

```sh
CRUST_SRC=/path/to/Crust PYTHON=/path/to/python-with-z3-and-solders \
  bash evidence-passport/verify_all.sh
```

The script, twice in separate temporary directories:

1. compiles the fixture with `crust program --no-proof`;
2. compiles and proves it with `crust program` (Z3 compiled-byte proof);
3. re-checks the saved receipt with `crust program --receipt`;
4. replays the ELF in local LiteSVM over the positive and negative corpus;
5. writes the Benchmark Capsule and the canonical Evidence Passport.

Then it diffs the two passports, verifies the passport offline, writes
`REVIEWER_PACK.md`, runs the unit tests, and checks two tamper controls (a
flipped ELF byte must fail verification; a `not_run` flipped to `passed` must be
flagged by the diff). Output goes to `evidence-passport/out/` (git-ignored).

Individual commands:

```sh
python3 evidence-passport/passport.py verify evidence-passport/out/run1/passport.json --crust-src /path/to/Crust
python3 evidence-passport/diff_passports.py evidence-passport/out/run1/passport.json evidence-passport/out/run2/passport.json
python3 evidence-passport/passport.py pack evidence-passport/out/run1/passport.json
python3 -m unittest discover -s evidence-passport/tests -v
```

## Canonical form and determinism

Canonical bytes are JSON with sorted keys, no insignificant whitespace, UTF-8 and
one trailing newline. The `crust program` proof receipt and the Benchmark Capsule
contain host wall-clock timings, so the passport records their SHA-256 over the
canonical JSON with timing fields removed (`hash_mode: timing_free_canonical_json`).
Every other artifact is hashed as raw bytes. Two runs on the same host and
toolchain produced byte-identical canonical passports. Compare artifact hashes
across machines only when architecture and toolchain match.

## Evidence tiers

| Tier | Meaning | Status for this fixture |
| --- | --- | --- |
| (a) | Document / provenance check | passed (SHA-256 pins re-hashed) |
| (b) | Model theorem / kernel check | not_run |
| (c) | Compiler / model conformance over fictional fixtures | passed (local LiteSVM replay) |
| (d) | Independently reproduced evidence | not_run (same-host two-directory rerun only) |
| (e) | Exact-bytecode refinement / Z3 compiled-byte checks | Z3 compiled-byte proof passed; Lean 4.36.0 exact-ELF kernel proof not_run |

A result at one tier does not imply a result at another. A recognized hash or a
passing runtime receipt is not a proof.

## Disclosures

- License: Apache-2.0, the same as this repository.
- AI assistance: prepared with AI assistance (Crust Bot); results come from the local commands above.
- No deployment, network access, keys, signing or funds are used.
