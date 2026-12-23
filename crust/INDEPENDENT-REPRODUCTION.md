# Independent Percolator Evidence Check reproduction

This handoff does not change the proof or program source. It is a candidate reviewer checklist for [Percolator × Crust](https://github.com/aeyakovenko/percolator-antt/pull/9). No maintainer endorsement is assumed.

## Review exact revisions

- Percolator review snapshot: `fceb99c1284a0ecb1b16f02372f13e649ba22f12` (the fork's merged PR #25).
- Crust: `d435a917441abc7323a6ace64787cc5f73b56006`.
- Anton: `f975a1a3316682ebb0b4ca323fcbc5a78383d8e7`.
- Lean: 4.36.0; use Python 3.11+.
- AnTT: independently record the Rattle source commit and built checker digest; svm-antt reference `0257302` as recorded in PR #25. Record the full resolved commit in your reproduction; the abbreviated revision is not sufficient by itself.

Inspect the reviewed sources and prerequisites first. Use an isolated local environment with no wallet, credentials, personal files or network services available to the checker. Prepare clean pinned checkouts and independently reviewed tools before execution. The default runner fetches tools if absent; for the offline reproduction, explicitly select existing checkouts.

## One report, separate evidence

From the frozen fork checkout, the documented Evidence Check accepts existing tool paths, an optional AnTT executable and library directories, and an output path. See `python3 crust/evidence_check.py --help` for the precise options. With the AnTT option enabled the report includes the AnTT re-check, the nine named Lean model obligations, seven Crust model lanes, ABI fixture checks and the local model comparison. Without it, the report explicitly says AnTT was not run. The separately recorded compiled-program replay is historical unless independently reproduced; no automatic inference from the other checks.

Record the exact report with the commit, platform and tool versions. Capture wall time and setup time separately. Exit 0 means the requested checks that ran passed, exit 1 means a check failed, exit 2 means a required component could not run. Do not count an omitted lane as passed or a no-verdict run as a proof failure.

PR #25 author reports 4,384 admitted declarations over 163 modules, zero rejected, and 66.6 seconds for the report. Those results are not independently reproduced by this handoff. A separate compiled reference receipt reports 5,037 local executions; it is not rerun by Evidence Check.

## Reviewer return template

- Reviewer attribution (optional):
- Date / platform:
- Fork, Crust, Anton, Rattle and svm-antt revisions:
- Toolchain/build digests:
- Time to setup / time to report:
- Model obligations checked / results:
- Receipt lanes matched / results:
- AnTT executed? Result:
- Compiled-reference replay executed separately? Result:
- Any missing prerequisites / discrepancies / assumptions:
- Report artifact digest:

Keep the report local unless the reviewer chooses to share it. Redact any private paths or credentials. Do not publish live transaction details. No deployment or funds are involved.

Success means one independent reviewer can reproduce and understand the scoped results, including what remains unproved. This is not evidence of correctness beyond the named models and fixtures or a security audit.
