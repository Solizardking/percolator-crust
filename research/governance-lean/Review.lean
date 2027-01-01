import Governance
namespace CrustGovernance

/-- Display metadata only; never interpreted as authority or a transaction. -/
inductive ReviewStatus where
  | withdrawn | pendingEndorsement | pendingReviewWindow | readyForHumanReview
  deriving DecidableEq, Repr

def status (p : Proposal) (now : Nat) : ReviewStatus :=
  if p.withdrawn then .withdrawn
  else if !endorsed p.ballot then .pendingEndorsement
  else if now < p.reviewAfter then .pendingReviewWindow
  else .readyForHumanReview

theorem ready_iff_display (p : Proposal) (now : Nat) :
    status p now = .readyForHumanReview ↔ reviewReady p now = true := by
  unfold status reviewReady
  by_cases w : p.withdrawn = true
  · simp [w]
  · have w' : p.withdrawn = false := by cases h : p.withdrawn <;> simp_all
    by_cases e : endorsed p.ballot = true
    · by_cases t : now < p.reviewAfter
      · have n : ¬ p.reviewAfter ≤ now := by omega
        simp [w', e, t, n]
      · have le : p.reviewAfter ≤ now := by omega
        simp [w', e, t, le]
    · have e' : endorsed p.ballot = false := by cases h : endorsed p.ballot <;> simp_all
      simp [w', e']

def votes : List Vote := [.abstain, .yes, .no]

/-- Independent truth-table reference, using pairwise agreement rather than a sum. -/
def oracle (p : Proposal) (now : Nat) : Bool :=
  let b := p.ballot
  let approved := (b.a == .yes && b.b == .yes) ||
    (b.a == .yes && b.c == .yes) || (b.b == .yes && b.c == .yes)
  approved && !p.withdrawn && decide (now ≥ p.reviewAfter)

def cases : List (Proposal × Nat) :=
  votes.flatMap fun a => votes.flatMap fun b => votes.flatMap fun c =>
    [false, true].flatMap fun w => [9,10,11].map fun now =>
      (⟨42, ⟨a,b,c⟩, 10, w⟩, now)

def allAgree : Bool := cases.all fun (p, n) =>
  reviewReady p n == oracle p n &&
  ((status p n == .readyForHumanReview) == oracle p n)

set_option maxRecDepth 4096 in
example : cases.length = 162 := by decide
set_option maxRecDepth 4096 in
example : allAgree = true := by decide
#eval cases.length
#eval cases.countP (fun (p,n) => reviewReady p n)
#eval allAgree
#print axioms ready_iff_display
end CrustGovernance
