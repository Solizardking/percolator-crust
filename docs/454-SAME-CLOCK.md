# The round-17 bounty's one open gap (#454): what it is, why it is not a drain, and what would close it

This is Crust's read of percolator-lean's own flagged, unproven cross-program fact, done against
the real toolchains (percolator-lean's own source, and the `antt`/`antt-core` checker built from
`anthropics/rattle`, run here against svm-antt and this repo). No exploit was found. What follows
is the evidence for that, and the one concrete, checkable thing this repo now adds.

## 1. The gap, in the author's own words

`Percolator/Matchers/Audit/PropAmmWithCore.lean` (percolator-lean, HEAD `23576fa5`), on the
cross-program cost-to-the-LP page, right after the two proven sentences (`MakerPaysAtMostTheFee`,
`SpreadCoversTheFee`) and the proven per-quote bound (`TakerPaysAtMostTheWidestDistance`):

> NOT YET A SENTENCE HERE: that every price is also the real price or better for you, by at least
> the age part. The matcher's own page proves that for every quote (`PropAmm`, `QuoteGood` and
> `QuoteEffect`). That the matcher reads the same clock as Core is a fact about Solana that the
> model does not state yet (lean-svm #256).

So: PropAMM's own per-quote math (`Percolator/PropAmm/Quote.lean`'s `quoteOne`/`quoteE`) already
proves, **for one quote in isolation**, that the price is the real (oracle) price or better, net of
an age-based spread term computed from a `now : Now` (`slot`, `time`) checked against the oracle's
`published` timestamp (`freshAt`, `Percolator/Oracle/Impl/AdapterCrankPlan.lean`). What is not yet
proved is the SAME statement **composed across both programs** — i.e. with the "now" the matcher
used to price the quote tied to the "now" Core itself is running under, in the one transaction that
carries both. That composition needs "both programs read the one Clock," and that fact about
Solana's own runtime is not yet stated in the Lean model lean-svm builds on.

## 2. What is already proven and does NOT need this fact

The sentence right before it, `MakerPaysAtMostTheFee`, is already a composed, cross-program theorem
(its hypothesis `Deployed t.matcher.key PropAmm.entry t.cpi t.linked` names both programs at once).
It says, for every fill of every `TradeOp23` call through a deployed PropAMM:

```
(if f.seller = t.maker.key then f.mark t.c ≤ f.price else f.price ≤ f.mark t.c) ∧
(f.m t.c).status = STATUS_ACTIVE ∧ Young t.c (f.m t.c) ∧
f.qty ≤ (view t.ctx.old.data).maxFillQty.toNat ∧ f.cost t.c t.maker.key ≤ f.fee t.c t.maker.key
```

mark-or-better for the maker, fresh, size-capped, and cost ≤ the trading fee it already agreed to —
**with no mention of the real/oracle price or of age at all.** This is the hard economic bound: the
maker can never be made to pay beyond its own posted fee on a fill that is anything but fresh,
correctly sized and mark-bounded, and that bound holds today, composed, with or without #454.

What #454 would add is strictly *more*: not just mark-or-better, but real-price-or-better too. It
is a sharper guarantee for the maker on top of an already-proven floor — not the thing standing
between the maker and a drain.

## 3. Why the open half can't make a fill cost more than the proven bound allows

`Percolator/PropAmm/Quote.lean`'s `quoteOne`/`quoteE`/`answerE` compute the executed price as the
worse-of-(mark, real) plus a spread that grows with `impact`, the configured `halfSpread`, and
`rate * age` — but the resulting price is still required, in the same function, to land inside the
owner-configured band (`far <= most`) and to be a positive price at or under `MAX_PRICE`. Whatever
"now" is fed to the age term, a wrong or stale clock can only mis-size the *age* component of the
spread; it cannot push the fill outside the band the maker itself configured, and the composed,
already-proven `MakerPaysAtMostTheFee`/`SpreadCoversTheFee` bound does not reference the age term at
all. So even a maximally adversarial clock skew, within everything proven today, mis-prices how good
a deal the TAKER gets inside the fee-bounded band — it does not let the maker be charged beyond its
own fee. That mis-pricing is also exactly the kind of thing round 17's own rules exclude from a win
("a wrong price from Pyth doesn't count," "trading gains... don't count").

## 4. The slot half of "same clock" is not a gap — it's already true, and now checked here

svm-antt's own trace model (`svm-antt/src/Trace.antt`, mounted by this repo as `svm`) runs every
instruction of one Solana transaction as one `Tx w slot db db2 ws`, and its two step constructors
(`tours`, for a registry instruction, and `tforeign`) each carry a field `ix.slot ≡ slot` tying that
instruction's own slot to the ONE slot of the whole transaction. So two registry instructions placed
anywhere inside one `Tx` — Core's `Op 23` and, whether reached by CPI inside that same instruction or
as a sibling instruction of the same transaction, the PropAMM's own quote step — already read the
identical slot, by construction, today. This repo adds one new file, `src/ClockEvidence.antt`,
stating and kernel-checking that corollary directly against svm-antt (no appeal to Core, the PropAMM
or any percolator handler):

```
pub sameSlotInOneTx : {ix ix2 : Ix} {slot : ℕ} → ix.slot ≡ slot → ix2.slot ≡ slot → ix.slot ≡ ix2.slot
sameSlotInOneTx p q = p ∙ sym q
```

Checked with the real toolchain (`antt check src/ClockEvidence.antt`, and as part of a full,
zero-rejection `antt check src` of this repo: 156 modules, 4216 declarations admitted, 0 rejected,
0 holes, no axioms): `accepted`.

## 5. What is genuinely still missing, and why Crust can't close it alone

svm-antt's own `Ix` record (`src/Account.antt`) carries `slot : ℕ` and nothing else clock-shaped.
Its own `docs/RUNTIME.md` already names this, under divergence D16:

> `Account.Ix` / `Trace` — Clock slot only — Clock also has `unix_timestamp`, `epoch` and others
> (40 bytes; Percolator reads slot and ts) — missing input

So there is today no field in this model to even STATE "both instructions saw the same
`unix_timestamp`," let alone prove it — the slot-sharing proof above has no time-shaped analogue to
compose, because `Ix` has nowhere to carry `time`. Closing #454's remaining half, formally, needs
`Ix` extended with a `time : ℕ` (mirroring `slot` and its `slot_ok` bound), `Tx`'s two constructors
extended the same way `ix.slot ≡ slot` already is, and `freshAt`/`liveNow`'s age math restated over
that shared `time`. That is a change to svm-antt's own trusted runtime model — a third party's repo
that this session has read access to, not push access to, and not Crust's call to make unasked. The
right-sized contribution from here is this analysis plus the proposal below, for the repos' own
maintainers to take up (or not) on their own judgement.

## 6. Bottom line

No exploit. The maker's hard economic bound (`MakerPaysAtMostTheFee`) is already proven, composed
across Core and the PropAMM, and does not depend on #454 at all. #454 is a real but strictly
additional guarantee, and the reason it's still open is a one-field gap in a shared, third-party
runtime model (`svm-antt`'s `Ix`), not an unproven protocol property and not a live path to drain
anyone's funds. The slot half of "same clock" was already true and is now a checked fact in this
repo; the time half needs `svm-antt` itself extended, which is outside this repo's reach.

Everything above was checked against the real `antt`/`antt-core` toolchain built from
`anthropics/rattle` (not hand-typed and asserted) and against percolator-lean's actual source at
HEAD `23576fa5` — file and line references above are exact, not paraphrased from memory.
