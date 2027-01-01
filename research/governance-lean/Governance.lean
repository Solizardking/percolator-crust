import Std

/-! Fictional, advisory governance research. No signatures, keys, chain
accounts, transaction construction, custody or authority changes. -/
namespace CrustGovernance

inductive Vote where
  | abstain | yes | no
  deriving DecidableEq, Repr

/-- Fixed synthetic committee seats, not identities or wallet addresses. -/
structure Ballot where
  a : Vote
  b : Vote
  c : Vote
  deriving DecidableEq, Repr

def yesWeight (v : Vote) : Nat := if v = .yes then 1 else 0
def yesCount (b : Ballot) : Nat := yesWeight b.a + yesWeight b.b + yesWeight b.c

/-- Advisory threshold only. This is not a Squads authorization check. -/
def endorsed (b : Ballot) : Bool := 2 ≤ yesCount b

structure Proposal where
  reference : Nat
  ballot : Ballot
  reviewAfter : Nat
  withdrawn : Bool
  deriving DecidableEq, Repr

/-- Read-only review status; no action or transaction is returned. -/
def reviewReady (p : Proposal) (now : Nat) : Bool :=
  endorsed p.ballot && decide (p.reviewAfter ≤ now) && !p.withdrawn

theorem yesCount_bounded (b : Ballot) : yesCount b ≤ 3 := by
  rcases b with ⟨a,b,c⟩
  cases a <;> cases b <;> cases c <;> decide

theorem ready_requires_endorsement (p : Proposal) (now : Nat)
    (h : reviewReady p now = true) : endorsed p.ballot = true := by
  simp [reviewReady] at h
  exact h.1.1

theorem ready_requires_review_window (p : Proposal) (now : Nat)
    (h : reviewReady p now = true) : p.reviewAfter ≤ now := by
  simp [reviewReady] at h
  exact h.1.2

theorem withdrawn_not_ready (p : Proposal) (now : Nat)
    (h : p.withdrawn = true) : reviewReady p now = false := by
  simp [reviewReady, h]

theorem single_yes_not_endorsed (b : Ballot) (h : yesCount b ≤ 1) :
    endorsed b = false := by
  unfold endorsed
  apply decide_eq_false
  omega

def sample : Proposal := ⟨42, ⟨.yes,.yes,.no⟩, 10, false⟩

example : reviewReady sample 10 = true := by decide
example : reviewReady sample 9 = false := by decide
example : reviewReady { sample with withdrawn := true } 11 = false := by decide
example : reviewReady { sample with ballot := ⟨.yes,.abstain,.no⟩ } 11 = false := by decide
example : reviewReady { sample with ballot := ⟨.yes,.yes,.yes⟩ } 11 = true := by decide
example : reviewReady { sample with ballot := ⟨.no,.no,.no⟩ } 11 = false := by decide

#print axioms yesCount_bounded
#print axioms ready_requires_endorsement
#print axioms ready_requires_review_window
#print axioms withdrawn_not_ready
#print axioms single_yes_not_endorsed
end CrustGovernance
