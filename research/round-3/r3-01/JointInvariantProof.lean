/-
  R3-01 — Machine-checked Lean 4.36.0 inductive preservation proof for the
  synthetic two-ledger joint invariant reference model (`joint_model.crust`).

  Scope & boundary:
  - Pure offline synthetic model over bounded 64-bit unsigned integers (`Nat` in `[0, 2^64 - 1]`),
    matching `joint_model.crust` arithmetic and guard semantics 1-to-1.
  - Proves inductive preservation of `JointOk` and `ValidU64` across arbitrary-length traces
    of permitted transitions (`kind ∈ {1, 2, 3, 4, 5}`), atomic state preservation on any
    rejected step (`stepError ≠ 0`), local-guard preservation on broken-joint withdraw,
    and non-implication `(PoolLocalOk ∧ MarketLocalOk) ⇏ JointOk`.
  - Makes NO claim about upstream Lean-SVM, Percolator, CPI, sBPF bytecode, or deployed programs.
-/

namespace R301JointModel

def U64_MAX : Nat := 18446744073709551615

structure State where
  pc : Nat
  pi : Nat
  mh : Nat
  ms : Nat
  deriving DecidableEq, Repr

def initial : State := { pc := 0, pi := 0, mh := 0, ms := 0 }

def ValidU64 (s : State) : Prop :=
  s.pc ≤ U64_MAX ∧ s.pi ≤ U64_MAX ∧ s.mh ≤ U64_MAX ∧ s.ms ≤ U64_MAX

def PoolLocalOk (s : State) : Prop :=
  s.pc ≤ s.pi

def MarketLocalOk (s : State) : Prop :=
  s.mh ≤ s.ms

def JointOk (s : State) : Prop :=
  s.pc ≤ s.pi ∧ s.mh = s.pi - s.pc ∧ s.ms = s.pi

def stepError (kind amount : Nat) (s : State) : Nat :=
  match kind with
  | 5 => 0
  | 1 =>
    if amount = 0 then 2
    else if s.pc > U64_MAX - amount then 6
    else if s.pi > U64_MAX - amount then 6
    else if s.ms > U64_MAX - amount then 6
    else 0
  | 2 =>
    if amount = 0 then 2
    else if amount > s.pc then 3
    else if amount > s.pi then 5
    else if s.mh > s.ms then 7
    else if amount > s.ms - s.mh then 7
    else 0
  | 3 =>
    if amount = 0 then 2
    else if amount > s.pc then 3
    else if s.mh > U64_MAX - amount then 6
    else if s.mh + amount > s.ms then 7
    else 0
  | 4 =>
    if amount = 0 then 2
    else if amount > s.mh then 4
    else if s.pc > U64_MAX - amount then 6
    else if s.pc + amount > s.pi then 7
    else 0
  | 6 =>
    if amount = 0 then 2
    else if amount > s.pc then 3
    else if s.mh > U64_MAX - amount then 6
    else 0
  | 7 =>
    if amount = 0 then 2
    else if amount > s.mh then 4
    else if s.pc > U64_MAX - amount then 6
    else 0
  | 8 =>
    if amount = 0 then 2
    else if amount > s.pc then 3
    else if amount > s.pi then 5
    else 0
  | _ => 1

def stepNext (kind amount : Nat) (s : State) : State :=
  if stepError kind amount s ≠ 0 then s
  else match kind with
  | 1 => { pc := s.pc + amount, pi := s.pi + amount, mh := s.mh, ms := s.ms + amount }
  | 2 => { pc := s.pc - amount, pi := s.pi - amount, mh := s.mh, ms := s.ms - amount }
  | 3 => { pc := s.pc - amount, pi := s.pi, mh := s.mh + amount, ms := s.ms }
  | 4 => { pc := s.pc + amount, pi := s.pi, mh := s.mh - amount, ms := s.ms }
  | 6 => { pc := s.pc - amount, pi := s.pi, mh := s.mh, ms := s.ms }
  | 7 => { pc := s.pc, pi := s.pi, mh := s.mh - amount, ms := s.ms }
  | 8 => { pc := s.pc - amount, pi := s.pi - amount, mh := s.mh, ms := s.ms }
  | _ => s

theorem initial_valid_and_joint : ValidU64 initial ∧ JointOk initial := by
  dsimp [ValidU64, JointOk, initial, U64_MAX]
  omega

theorem rejected_step_unchanged (kind amount : Nat) (s : State)
    (h_err : stepError kind amount s ≠ 0) :
    stepNext kind amount s = s := by
  simp [stepNext, h_err]

theorem joint_implies_locals (s : State) (hJ : JointOk s) :
    PoolLocalOk s ∧ MarketLocalOk s := by
  unfold JointOk at hJ
  unfold PoolLocalOk MarketLocalOk
  omega

private theorem step1_ok (amount : Nat) (s : State)
    (ha : amount ≤ U64_MAX) (hV : ValidU64 s) (hJ : JointOk s)
    (h0 : stepError 1 amount s = 0) :
    ValidU64 { pc := s.pc + amount, pi := s.pi + amount, mh := s.mh, ms := s.ms + amount } ∧
    JointOk { pc := s.pc + amount, pi := s.pi + amount, mh := s.mh, ms := s.ms + amount } := by
  dsimp [stepError] at h0
  unfold ValidU64 JointOk at *
  dsimp only at *
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  omega

private theorem step2_ok (amount : Nat) (s : State)
    (hV : ValidU64 s) (hJ : JointOk s)
    (h0 : stepError 2 amount s = 0) :
    ValidU64 { pc := s.pc - amount, pi := s.pi - amount, mh := s.mh, ms := s.ms - amount } ∧
    JointOk { pc := s.pc - amount, pi := s.pi - amount, mh := s.mh, ms := s.ms - amount } := by
  dsimp [stepError] at h0
  unfold ValidU64 JointOk at *
  dsimp only at *
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  omega

private theorem step3_ok (amount : Nat) (s : State)
    (ha : amount ≤ U64_MAX) (hV : ValidU64 s) (hJ : JointOk s)
    (h0 : stepError 3 amount s = 0) :
    ValidU64 { pc := s.pc - amount, pi := s.pi, mh := s.mh + amount, ms := s.ms } ∧
    JointOk { pc := s.pc - amount, pi := s.pi, mh := s.mh + amount, ms := s.ms } := by
  dsimp [stepError] at h0
  unfold ValidU64 JointOk at *
  dsimp only at *
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  omega

private theorem step4_ok (amount : Nat) (s : State)
    (ha : amount ≤ U64_MAX) (hV : ValidU64 s) (hJ : JointOk s)
    (h0 : stepError 4 amount s = 0) :
    ValidU64 { pc := s.pc + amount, pi := s.pi, mh := s.mh - amount, ms := s.ms } ∧
    JointOk { pc := s.pc + amount, pi := s.pi, mh := s.mh - amount, ms := s.ms } := by
  dsimp [stepError] at h0
  unfold ValidU64 JointOk at *
  dsimp only at *
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  split at h0 <;> try (exfalso; omega)
  omega

theorem permitted_step_preserves (kind amount : Nat) (s : State)
    (hk : kind ≤ 5) (ha : amount ≤ U64_MAX)
    (hV : ValidU64 s) (hJ : JointOk s) :
    ValidU64 (stepNext kind amount s) ∧ JointOk (stepNext kind amount s) := by
  by_cases herr : stepError kind amount s = 0
  · match kind with
    | 0 => simp [stepError] at herr
    | 1 => simp [stepNext, herr]; exact step1_ok amount s ha hV hJ herr
    | 2 => simp [stepNext, herr]; exact step2_ok amount s hV hJ herr
    | 3 => simp [stepNext, herr]; exact step3_ok amount s ha hV hJ herr
    | 4 => simp [stepNext, herr]; exact step4_ok amount s ha hV hJ herr
    | 5 => simp [stepNext, herr]; exact ⟨hV, hJ⟩
    | n + 6 => omega
  · rw [rejected_step_unchanged kind amount s herr]
    exact ⟨hV, hJ⟩

theorem broken_joint_withdraw_preserves_market_local (amount : Nat) (s : State)
    (hM : MarketLocalOk s) :
    MarketLocalOk (stepNext 2 amount s) := by
  by_cases herr : stepError 2 amount s = 0
  · have hstep : stepNext 2 amount s =
      { pc := s.pc - amount, pi := s.pi - amount, mh := s.mh, ms := s.ms - amount } := by
      simp [stepNext, herr]
    rw [hstep]
    unfold MarketLocalOk at *
    dsimp only at *
    by_cases h1 : amount = 0
    · simp [stepError, h1] at herr
    · by_cases h2 : amount > s.pc
      · simp [stepError, h1, h2] at herr
      · by_cases h3 : amount > s.pi
        · simp [stepError, h1, h2, h3] at herr
        · by_cases h4 : s.mh > s.ms
          · simp [stepError, h1, h2, h3, h4] at herr
          · by_cases h5 : amount > s.ms - s.mh
            · simp [stepError, h1, h2, h3, h4, h5] at herr
            · omega
  · rw [rejected_step_unchanged 2 amount s herr]
    exact hM

def PermittedTrace : List (Nat × Nat) → Prop
  | [] => True
  | (k, a) :: rest => k ≤ 5 ∧ a ≤ U64_MAX ∧ PermittedTrace rest

def runTrace : List (Nat × Nat) → State → State
  | [], s => s
  | (k, a) :: rest, s => runTrace rest (stepNext k a s)

theorem permitted_trace_preserves_joint (tr : List (Nat × Nat)) (s : State)
    (hTr : PermittedTrace tr) (hV : ValidU64 s) (hJ : JointOk s) :
    ValidU64 (runTrace tr s) ∧ JointOk (runTrace tr s) := by
  induction tr generalizing s with
  | nil =>
    simp [runTrace]
    exact ⟨hV, hJ⟩
  | cons hd tl ih =>
    obtain ⟨k, a⟩ := hd
    dsimp [PermittedTrace] at hTr
    obtain ⟨hk, ha, hRest⟩ := hTr
    have ⟨hV1, hJ1⟩ := permitted_step_preserves k a s hk ha hV hJ
    exact ih (stepNext k a s) hRest hV1 hJ1

theorem initial_trace_preserves_joint (tr : List (Nat × Nat))
    (hTr : PermittedTrace tr) :
    ValidU64 (runTrace tr initial) ∧ JointOk (runTrace tr initial) := by
  have ⟨hV0, hJ0⟩ := initial_valid_and_joint
  exact permitted_trace_preserves_joint tr initial hTr hV0 hJ0

theorem local_checks_do_not_imply_joint :
    ∃ s : State, ValidU64 s ∧ PoolLocalOk s ∧ MarketLocalOk s ∧ ¬ JointOk s := by
  refine ⟨{ pc := 50, pi := 100, mh := 40, ms := 100 }, ?_⟩
  unfold ValidU64 PoolLocalOk MarketLocalOk JointOk U64_MAX
  dsimp only
  omega

#print axioms initial_trace_preserves_joint
#print axioms broken_joint_withdraw_preserves_market_local
#print axioms local_checks_do_not_imply_joint

end R301JointModel
