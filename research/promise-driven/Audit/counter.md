# Counter promise PDD-COUNTER-01

Inputs are unsigned 64-bit counts, not money. For used <= cap the result is exactly cap − used and lies between zero and cap. The intended domain includes equal inputs and zero. Example witnesses: (10, 3) → 7; (10, 10) → 0; (0, 0) → 0. Outside the declared domain the source refuses. The example has no persistent state, wallet or external calls. Implementation and statement still require independent model and compiled-byte correspondence checks. No Lean-SVM DSL or proof has been run in this initial draft.
