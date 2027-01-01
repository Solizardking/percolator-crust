# Fresh exercise results

Three original list mathematics statements, not protocol tests. Reference file Fresh.lean passed 3/3 using Lean 4.36.0, warnings as errors and propext only (SHA-256 7612108bc17107dd2c6119cef362288ab4d70266b38c5976ba7661ff69c47959).

Q4 CPU, same model digest and llama.cpp b13000, six threads, seed 42, temperature 0, 64 token budget.

| case | stop condition | generated tokens | elapsed seconds | strict verdict |
|---|---|---:|---:|---|
| fresh01 | newline | 4 | 9.680 | incomplete induction header |
| fresh02 | newline | 4 | 7.775 | incomplete induction header |
| fresh03 | blank line/fence | 64 | 110.842 | truncated subsequent tactics |

Raw acceptance 0/3. A manually reviewed prefix of fresh03 closed the theorem but failed warnings-as-errors due to one unused simplification argument. Removing that argument yielded a proof that passed strict Lean exit 0 with propext only. The repair is human-assisted, not an unchanged model result. Candidate SHA-256 b02c634df15e98835ccefa2ad7ba447f1a44607294e03825b2559af5121cc7d5.

Conclusion: newline stopping cannot generalize to multiline tactics. The next experiment needs an explicit complete-candidate boundary, conservative rejection of incomplete lines, human review before kernel checking, and unchanged statement/axiom audit. No automatic execution of generated text or protocol claims.
